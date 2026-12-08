import chromadb


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    if chunk_size <= 0 or overlap < 0 or chunk_size <= overlap:
        raise ValueError("chunk size has to be > overlap >= 0")

    clean_text = text.strip()
    if not clean_text:
        return []
    if len(clean_text) <= chunk_size:
        return [clean_text]

    start = 0
    chunks = []
    while start < len(clean_text):
        pick = max(0, start - overlap)
        end = min(pick + chunk_size, len(clean_text))
        chunk = clean_text[pick:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end
    return chunks


client = chromadb.PersistentClient(path="./chroma_db")
collection = client.get_or_create_collection(name="notes")


def index_note(filename: str, content: str) -> int:
    collection.delete(where={"source": filename})

    chunks = chunk_text(content)
    if not chunks:
        return 0
    ids = [f"{filename}::{i}" for i in range(len(chunks))]
    metadatas = [{"source": filename, "chunk_index": i} for i in range(len(chunks))]
    collection.add(ids=ids, documents=chunks, metadatas=metadatas)
    return len(chunks)


def search_notes(query: str, n_results: int = 3) -> list[dict]:
    if n_results <= 0 or not query.strip():
        return []

    count = collection.count()
    if count == 0:
        return []
    n_results = min(n_results, count)

    results = collection.query(query_texts=[query], n_results=n_results)

    unpacked_results = [
        {"filename": meta.get("source", "unknown"), "content": doc, "distance": dist}
        for doc, meta, dist in zip(
            results["documents"][0], results["metadatas"][0], results["distances"][0]
        )
    ]

    return unpacked_results
