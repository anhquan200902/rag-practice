from storage import get_tasks, add_task, load_notes
from vector_store import index_note, search_notes, collection
from schemas import TaskCreate, AskRequest, AskResponse
from fastapi import FastAPI, UploadFile, HTTPException
from pathlib import Path
from tools import execute_tool, TOOLS
from contextlib import asynccontextmanager
import asyncio
import httpx

LLM_URL = 'http://127.0.0.1:8120/v1/chat/completions'
MAX_TOOL_ITERATIONS = 5

def sync_notes_index(folder: str = 'data') -> dict:
    notes = load_notes(folder)
    chunk_count = 0
    for note in notes:
        chunk_count += index_note(note['filename'], note['content'])
    return {'notes_synced': len(notes), 'chunks_synced': chunk_count}

@asynccontextmanager
async def lifespan(app: FastAPI):
    if collection.count() != 0:
        print('Collection already populated.')
    else:
        print('Syncing notes...')
        result = await asyncio.to_thread(sync_notes_index, folder='data')
        print(f'Synced notes: {result}')

    yield

app = FastAPI(lifespan=lifespan)
@app.get('/tasks')
def read_tasks():
    return get_tasks()

@app.post('/tasks')
def create_task(task: TaskCreate):
    return add_task(task.title, task.priority)

@app.get('/notes')
def read_notes():
    return load_notes('data')

@app.post('/notes/upload')
async def add_notes(file: UploadFile): 
    if not file.filename:
        raise HTTPException(status_code=400, detail='Please attach a file.')
    fname = Path(file.filename)
    if fname.suffix.lower() != '.txt':
        raise HTTPException(status_code=400, detail='Only .txt files allowed.')
    content = await file.read()
    try:
        text = content.decode('utf-8')
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail='Non-Unicode characters in file.')
    new_name = fname.with_suffix('.txt')
    title = new_name.name
    save_path = Path('data') / title
    Path('data').mkdir(exist_ok=True)
    save_path.write_bytes(content)
    chunks_indexed = await asyncio.to_thread(index_note, filename=title, content=text)

    return {"filename": title, "bytes_written": len(content), 'chunks_indexed': chunks_indexed}

def format_notes_context(notes: list[dict]) -> str:
    if not notes:
        return "No notes found"
    
    return '\n\n'.join(f"--- Note title: {n['filename']}\nNote content:\n{n['content']} \n---" for n in notes)

async def call_llm(client: httpx.AsyncClient, payload: dict) -> dict:
    try:
        response = await client.post(LLM_URL, json=payload, timeout=180.0)
        response.raise_for_status()
        data = response.json()
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail='Server not available or timed out.')
    except httpx.HTTPStatusError:
        raise HTTPException(status_code=502, detail='Bad gateway - server issue.')
    except ValueError:
        raise HTTPException(status_code=502, detail='Model returned non-JSON response.')
    if not isinstance(data, dict):
        raise HTTPException(status_code=502, detail='Results are of incorrect type.')
    return data
    

@app.post('/ask')
async def ask_bot(req: AskRequest) -> AskResponse:
    question = req.question
    notes = await asyncio.to_thread(search_notes, query=question, n_results=3)
    context = format_notes_context(notes)
    messages = [{
                        'role': 'system',
                        'content': f"For notes: Answer to the best of your ability according to the provided context:\n\n{context} \n If the info isn't in the notes, say you don't know. \n\n For tools: Use relevant tools whenever the user asks to check or add tasks."
                    },
            
                    {
                        'role': 'user',
                        'content': question
                    }]

    async with httpx.AsyncClient() as client:
        for step in range(MAX_TOOL_ITERATIONS):
            if step < MAX_TOOL_ITERATIONS - 1:
                payload = {'messages': messages,
            'tools': TOOLS,
            'temperature': 0.2
            }
            else:   
                payload = {'messages': messages, 'temperature': 0.2 }
            data = await call_llm(client, payload)
            try:
                message = data['choices'][0]['message']
                if not isinstance(message, dict): 
                    raise HTTPException(status_code=502, detail='Answer type error.')
                tool_calls = message.get('tool_calls')
            except (TypeError, KeyError, IndexError):
                raise HTTPException(status_code=502, detail='Error parsing content.')
            if tool_calls:
                if not isinstance(tool_calls, list):
                    raise HTTPException(status_code=502, detail='Tried to call tool but cannot retrieve tool.')
                messages.append(message)
                for call in tool_calls:
                    try:
                        call_id = call['id']
                        fn_name = call['function']['name']
                        raw_args = call['function'].get('arguments') or ''
                    except (TypeError, KeyError, AttributeError):
                        raise HTTPException(status_code=502, detail='Error parsing tool content.')
                    if not all(isinstance(x, str) for x in (call_id, fn_name, raw_args)):
                        raise HTTPException(status_code=502, detail='Invalid tool call field types.')
                    result = await asyncio.to_thread(execute_tool, fn_name, raw_args)
                    messages.append({'role': 'tool', 'tool_call_id': call_id, 'content': result})   
            else:
                answer = message.get('content')
                if not isinstance(answer, str) or not answer.strip():
                    raise HTTPException(status_code=502, detail='Empty response.')
                return AskResponse(answer=answer.strip())
        raise HTTPException(status_code=502, detail='Max tool call iterations exceeded.')