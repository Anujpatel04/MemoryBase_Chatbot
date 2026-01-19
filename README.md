# Memory-Based Chatbot

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-412991?logo=openai&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-DC382D?logo=redis&logoColor=white)
![Pinecone](https://img.shields.io/badge/Pinecone-0E6FFF?logo=pinecone&logoColor=white)
![React](https://img.shields.io/badge/React-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-06B6D4?logo=tailwindcss&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-646CFF?logo=vite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

Production-ready FastAPI chatbot with short-term context in Redis and long-term memory stored in Pinecone.

## Architecture

User Message  
→ Short-Term Context Loader (Redis, last N messages)  
→ Long-Term Memory Retrieval (Pinecone)  
→ Prompt Builder  
→ LLM Response  
→ Memory Extraction  
→ Memory Persistence (Pinecone)

## Features

- Short-term conversation memory in Redis (last N messages)
- Long-term semantic memory in Pinecone (goals, preferences, constraints)
- OpenAI chat + embeddings
- Background memory extraction for responsiveness

## Quick start

1. Create `.env` with required values (see `docker-compose.yml` for the full list).
2. Run the stack:

```bash
docker-compose up --build
```

Frontend: `http://localhost:5173`  
API docs: `http://localhost:8000/docs`

## API Usage

`POST /chat`  
`POST /chat/stream`  
`GET /conversations?user_id={user_id}`  
`GET /conversations/{id}?user_id={user_id}`

Request:
```json
{
  "user_id": "user-123",
  "session_id": "session-abc",
  "message": "I want to build a healthier routine."
}
```

Response:
```json
{
  "reply": "..."
}
```

## Memory Behavior

- **Short-term memory**: last N messages per session (Redis)
- **Long-term memory**: only stable facts, goals, preferences, constraints
- **No memory** is stored for chit-chat or one-off facts
- If no memory is relevant, the assistant responds normally

## Design Decisions

- Pinecone namespaces per user for isolation
- Redis for short-term context
- JSON-based memory extraction with strict filters
- Modular architecture for future multi-agent expansion

## Frontend

- React + TypeScript + TailwindCSS
- Chat UI with streaming responses
- Markdown rendering and code highlighting
- Auto-scroll and loading states
