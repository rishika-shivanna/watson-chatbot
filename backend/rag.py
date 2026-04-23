import os
import re
import requests
from typing import List, Dict, Any
from sqlalchemy import text
from dotenv import load_dotenv
from backend.db import engine

load_dotenv()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_CHAT_MODEL = os.getenv("OLLAMA_CHAT_MODEL", "llama3.2:1b")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "all-minilm")


def get_embedding(text_input: str) -> List[float]:
    safe_text = text_input.strip()[:800]

    resp = requests.post(
        f"{OLLAMA_BASE_URL}/api/embed",
        json={
            "model": OLLAMA_EMBED_MODEL,
            "input": safe_text
        },
        timeout=120
    )
    resp.raise_for_status()
    data = resp.json()

    if "embeddings" in data and data["embeddings"]:
        return data["embeddings"][0]

    raise ValueError(f"Unexpected embed response: {data}")


def retrieve_chunks(question: str, top_k: int = 8, forced_filter: str | None = None) -> List[Dict[str, Any]]:
    query_embedding = get_embedding(question)

    if forced_filter:
        sql = text("""
            SELECT
                title,
                category,
                dates,
                delivery_mode,
                registration_status,
                description,
                source_url,
                chunk_text,
                1 - (embedding <=> CAST(:embedding AS vector)) AS similarity
            FROM course_chunks
            WHERE LOWER(title) LIKE :forced
               OR LOWER(category) LIKE :forced
               OR LOWER(chunk_text) LIKE :forced
            ORDER BY embedding <=> CAST(:embedding AS vector)
            LIMIT :top_k
        """)
        params = {
            "embedding": str(query_embedding),
            "top_k": top_k,
            "forced": f"%{forced_filter}%"
        }
    else:
        sql = text("""
            SELECT
                title,
                category,
                dates,
                delivery_mode,
                registration_status,
                description,
                source_url,
                chunk_text,
                1 - (embedding <=> CAST(:embedding AS vector)) AS similarity
            FROM course_chunks
            ORDER BY embedding <=> CAST(:embedding AS vector)
            LIMIT :top_k
        """)
        params = {
            "embedding": str(query_embedding),
            "top_k": top_k
        }

    with engine.connect() as conn:
        rows = conn.execute(sql, params).mappings().all()

    return [dict(r) for r in rows]


def looks_like_exact_date(text_value: str) -> bool:
    text_value = (text_value or "").lower()
    return bool(
        re.search(r"\b\d{1,2}/\d{1,2},\s*\d{4}\b", text_value) or
        re.search(r"\b(january|february|march|april|may|june|july|august|september|october|november|december)\b", text_value)
    )


def rank_chunks(question: str, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    question_lower = question.lower()

    def score(chunk: Dict[str, Any]) -> tuple:
        title = (chunk.get("title") or "").lower()
        text_value = ((chunk.get("chunk_text") or "") + " " + (chunk.get("description") or "")).lower()
        similarity = chunk.get("similarity", 0) or 0

        exact_date = looks_like_exact_date(chunk.get("dates", "") or text_value)

        title_bonus = 0
        if "black belt" in question_lower and "black belt" in title:
            title_bonus = 4
        elif "white belt" in question_lower and "white belt" in title:
            title_bonus = 4
        elif "yellow belt" in question_lower and "yellow belt" in title:
            title_bonus = 4
        elif "healthcare" in question_lower and "green belt" in question_lower and "healthcare" in title:
            title_bonus = 5
        elif "green belt" in question_lower and "green belt" in title and "healthcare" not in title:
            title_bonus = 4
        elif "lean six sigma" in question_lower and "lean six sigma" in title:
            title_bonus = 2

        return (title_bonus, 1 if exact_date else 0, similarity)

    ranked = sorted(chunks, key=score, reverse=True)
    return ranked[:3]


def build_context(chunks: List[Dict[str, Any]]) -> str:
    parts = []
    for i, c in enumerate(chunks, start=1):
        parts.append(
            f"""[Source {i}]
Title: {c.get('title', '')}
Category: {c.get('category', '')}
Dates: {c.get('dates', '')}
Delivery Mode: {c.get('delivery_mode', '')}
Registration Status: {c.get('registration_status', '')}
Description: {c.get('description', '')}
Source URL: {c.get('source_url', '')}
Chunk Text: {c.get('chunk_text', '')}
"""
        )
    return "\n".join(parts)


def chat_with_ollama(system_prompt: str, user_prompt: str) -> str:
    resp = requests.post(
        f"{OLLAMA_BASE_URL}/api/chat",
        json={
            "model": OLLAMA_CHAT_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "stream": False
        },
        timeout=180
    )
    resp.raise_for_status()
    data = resp.json()
    return data["message"]["content"].strip()


def answer_question(question: str) -> Dict[str, Any]:
    question_lower = question.lower()

    forced_filter = None
    if (
        "lean six sigma" in question_lower
        or "black belt" in question_lower
        or "green belt" in question_lower
        or "white belt" in question_lower
        or "yellow belt" in question_lower
    ):
        forced_filter = "lean six sigma"

    if "register" in question_lower or "enroll" in question_lower or "enrol" in question_lower:
        return {
            "answer": (
                "You can register for Watson Continuing Education courses here:\n"
                "https://watsoncontinuinged.ludus.com/index.php?sections=classes\n\n"
                "Steps:\n"
                "1. Open the link above\n"
                "2. Browse available courses\n"
                "3. Select your course\n"
                "4. Complete registration online\n\n"
                "For help, contact wtsnindy@binghamton.edu or call 607-777-6251."
            ),
            "sources": [
                {
                    "title": "Registration",
                    "url": "https://watsoncontinuinged.ludus.com/index.php?sections=classes"
                }
            ]
        }

    if "price" in question_lower or "cost" in question_lower or "fee" in question_lower or "fees" in question_lower:
        return {
            "answer": (
                "I don’t see pricing information in the Watson content I have indexed. "
                "For official pricing and registration details, visit:\n"
                "https://watsoncontinuinged.ludus.com/index.php?sections=classes\n\n"
                "You can also contact wtsnindy@binghamton.edu or call 607-777-6251."
            ),
            "sources": [
                {
                    "title": "Registration",
                    "url": "https://watsoncontinuinged.ludus.com/index.php?sections=classes"
                }
            ]
        }

    chunks = retrieve_chunks(question, top_k=8, forced_filter=forced_filter)

    if not chunks:
        return {
            "answer": (
                "I don’t see that information in the Watson Continuing Education content. "
                "For official details, contact wtsnindy@binghamton.edu or call 607-777-6251."
            ),
            "sources": []
        }

    chunks = rank_chunks(question, chunks)

    best_similarity = chunks[0].get("similarity", 0) or 0
    print("Best similarity:", best_similarity)
    print("Top chunk title:", chunks[0].get("title"))

    if best_similarity < 0.15:
        return {
            "answer": (
                "I’m not confident I found the right Watson information for that question. "
                "For official details, contact wtsnindy@binghamton.edu or call 607-777-6251."
            ),
            "sources": []
        }

    context = build_context(chunks)

    system_prompt = """
You are the Watson Continuing Education assistant for Binghamton University.

STRICT RULES:
1. Answer ONLY using the provided context.
2. NEVER guess or infer missing information.
3. ALWAYS prefer exact dates over general descriptions.
4. If exact dates exist, use them.
5. If a course is open enrollment or open year-round, say that directly and do not invent a date.
6. If asked which Lean Six Sigma courses are available, list the course names exactly as shown in the context.
7. Do NOT invent prices, deadlines, policies, or seat availability.
8. When incomplete, provide this contact info:
   wtsnindy@binghamton.edu | 607-777-6251
9. Answer in 1–2 sentences maximum.
10. Be precise and factual.
"""

    user_prompt = f"""
Question:
{question}

Context:
{context}
"""

    answer_text = chat_with_ollama(system_prompt, user_prompt)

    sources = []
    seen = set()
    for c in chunks:
        title = c.get("title") or "Watson source"
        url = c.get("source_url") or ""

        if title.lower() in {
            "all courses",
            "last updated",
            "https",
            "quality management fundamentals",
            "topics include",
            "who should attend",
            "research interests",
            "lean six sigma training",
        }:
            continue

        key = (title, url)
        if key not in seen:
            seen.add(key)
            sources.append({
                "title": title,
                "url": url
            })

    return {
        "answer": answer_text,
        "sources": sources
    }