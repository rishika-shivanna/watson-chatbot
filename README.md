# Watson Chatbot

A chatbot built using FastAPI and a Watson ingestion pipeline.

## How to run

```bash
cd ~/Desktop/watson-chatbot
source .venv/bin/activate
python -m ingestion.index_watson
uvicorn backend.main:app --reload

Features
Document ingestion
FastAPI backend
Chat interface

Then:
```bash
git add .
git commit -m "Added README"
git push
