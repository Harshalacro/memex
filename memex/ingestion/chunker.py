from memex.config import CHUNK_SIZE, CHUNK_OVERLAP

def chunk_text(text: str, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """Simple whitespace-based text chunking."""
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i:i + chunk_size])
        chunks.append(chunk)
        i += max(1, chunk_size - overlap)
    return chunks

def chunk_extracted_docs(docs: list[dict]):
    all_chunks = []
    for doc in docs:
        text_chunks = chunk_text(doc["text"])
        for j, c in enumerate(text_chunks):
            all_chunks.append({
                "text": c,
                "metadata": {"source": doc["source"], "page": doc["page"], "chunk_idx": j}
            })
    return all_chunks
