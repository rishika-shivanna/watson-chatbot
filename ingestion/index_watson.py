import os
import uuid
import requests
from sqlalchemy import text
from dotenv import load_dotenv
from backend.db import engine
from ingestion.scrape_watson import scrape_all, is_valid_chunk

load_dotenv()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "all-minilm")


def get_embedding(text_input: str):
    # Keep embedding input short for all-minilm
    safe_text = text_input.strip()[:800]

    resp = requests.post(
        f"{OLLAMA_BASE_URL}/api/embed",
        json={
            "model": OLLAMA_EMBED_MODEL,
            "input": safe_text
        },
        timeout=120
    )

    if not resp.ok:
        print("Embed failed for text:")
        print(safe_text[:300])
        print("Status:", resp.status_code)
        print("Response:", resp.text)

    resp.raise_for_status()
    data = resp.json()

    if "embeddings" in data and data["embeddings"]:
        return data["embeddings"][0]

    raise ValueError(f"Unexpected embed response: {data}")


def reset_table():
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM course_chunks"))


def insert_chunk(chunk):
    embedding = get_embedding(chunk["chunk_text"])

    sql = text("""
        INSERT INTO course_chunks (
            id, title, category, dates, delivery_mode, registration_status,
            description, source_url, chunk_text, embedding
        )
        VALUES (
            :id, :title, :category, :dates, :delivery_mode, :registration_status,
            :description, :source_url, :chunk_text, :embedding
        )
    """)

    with engine.begin() as conn:
        conn.execute(sql, {
            "id": str(uuid.uuid4()),
            "title": chunk.get("title", ""),
            "category": chunk.get("category", ""),
            "dates": chunk.get("dates", ""),
            "delivery_mode": chunk.get("delivery_mode", ""),
            "registration_status": chunk.get("registration_status", ""),
            "description": chunk.get("description", ""),
            "source_url": chunk.get("source_url", ""),
            "chunk_text": chunk.get("chunk_text", ""),
            "embedding": str(embedding),
        })


def main():
    chunks = scrape_all()
    print(f"Found {len(chunks)} chunks")

    valid_chunks = []
    for chunk in chunks:
        if is_valid_chunk(chunk["chunk_text"]):
            valid_chunks.append(chunk)

    print(f"Filtered {len(valid_chunks)} valid chunks out of {len(chunks)}")

    reset_table()

    for idx, chunk in enumerate(valid_chunks, start=1):
        insert_chunk(chunk)
        print(f"Indexed {idx}/{len(valid_chunks)}: {chunk.get('title')}")

    print("Done indexing Watson content")


if __name__ == "__main__":
    main()