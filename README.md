# Memory-Based Chatbot

A production-ready FastAPI chatbot with JWT auth, short-term context in Redis, and long-term memory stored in Pinecone.

> Note: This project is part of the Anuj-AI-ML-Lab repository.

## Architecture

User Message  
→ Short-Term Context Loader (Redis, last N messages)  
→ Long-Term Memory Retrieval (Pinecone)  
→ Prompt Builder  
→ LLM Response  
→ Memory Extraction  
→ Memory Persistence (Pinecone)

## Features

- JWT authentication with access and refresh tokens
- Short-term conversation memory in Redis (last N messages)
- Long-term semantic memory in Pinecone (goals, preferences, constraints)
- OpenAI chat + embeddings
- Background memory extraction for responsiveness

## Run the stack

Install backend dependencies:

```bash
pip install -r requirements.txt
```

Configure environment variables:

Copy `example.env` to `.env` and update values.

Start backend:

```bash
uvicorn app.main:app --reload
```

Start frontend:

```bash
cd frontend
npm install
npm run dev
```

Docker Compose:

```bash
docker-compose up --build
```

## API Usage

`POST /auth/register`

`POST /auth/login`

`POST /auth/register`

`POST /auth/login`

`POST /auth/refresh`

`POST /chat`

`POST /chat/stream`

`GET /conversations`

`GET /conversations/{id}`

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
- Auth-protected routes
- Chat UI with streaming responses
- Markdown rendering and code highlighting
- Auto-scroll and loading states
