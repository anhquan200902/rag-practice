from fastapi.testclient import TestClient
from pathlib import Path
import main

client = TestClient(main.app)

def test_get_notes_api(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    result = client.get('/notes')
    assert result.status_code == 200
    assert result.json() == []

def test_get_tasks_api(mock_tasks_file):
    result = client.get('/tasks')
    assert result.status_code == 200
    assert result.json() == []

def test_post_tasks_valid_api(mock_tasks_file):
    result = client.post('/tasks', json={"title": "Test", "priority": "high"})
    assert result.status_code == 200
    get_result = client.get('/tasks')
    assert get_result.status_code == 200
    assert get_result.json() == [{"title": "Test", "priority": "high"}]

def test_post_task_invalid_api(mock_tasks_file):
    result = client.post('/tasks', json={"title": "Test", "priority": "abc"})
    assert result.status_code == 422
    get_result = client.get('/tasks')
    assert get_result.status_code == 200
    assert get_result.json() == []

def test_post_upload_notes_valid(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(main, 'index_note', lambda filename, content: 2)
    result = client.post('/notes/upload', files={'file': ('notes.txt', b'hello', 'text/plain')})
    assert result.status_code == 200
    assert result.json() == {"filename": "notes.txt", "bytes_written": 5, "chunks_indexed": 2}
    assert (tmp_path / 'data' / 'notes.txt').read_text(encoding='utf-8') == 'hello'

def test_post_upload_notes_path_why(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(main, 'index_note', lambda filename, content: 2)
    result = client.post('/notes/upload', files={'file': ('../evil.txt', b'hello', 'text/plain')})
    assert result.status_code == 200
    assert result.json()['filename'] == 'evil.txt'
    assert (tmp_path / 'data' / 'evil.txt').exists()
    assert not (tmp_path / 'evil.txt').exists()

def test_post_upload_notes_wrong_extension(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(main, 'index_note', lambda filename, content: 2)
    result = client.post('/notes/upload', files={'file': ('pic.png', b'hello', 'text/plain')})
    assert result.status_code == 400

def test_post_upload_notes_invalid_bytes(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(main, 'index_note', lambda filename, content: 2)
    result = client.post('/notes/upload', files={'file': ('text.txt', b'\xff\xfe', 'text/plain')})
    assert result.status_code == 400

async def test_ask_text_only(monkeypatch):
    async def fale_call_llm(client, payload=dict) -> dict:
        return {""}
    monkeypatch.setattr(main, 'call_llm')