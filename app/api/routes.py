import uuid
from collections import defaultdict, deque
from typing import Deque, Dict, List, Tuple

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel

from app.core.config import get_settings
from app.llm.openai_client import OpenAIClient
from app.memory.extractor import extract_memories
from app.memory.pinecone_manager import PineconeMemoryManager
from app.utils.prompt_builder import build_prompt


router = APIRouter()


class ChatRequest(BaseModel):
    user_id: str
    session_id: str
    message: str


class ChatResponse(BaseModel):
    reply: str


_short_term_store: Dict[Tuple[str, str], Deque[Dict[str, str]]] = defaultdict(
    lambda: deque(maxlen=20)
)


def _get_recent_messages(user_id: str, session_id: str, limit: int) -> List[Dict[str, str]]:
    messages = list(_short_term_store[(user_id, session_id)])
    return messages[-limit:]


def _add_message(user_id: str, session_id: str, role: str, content: str) -> None:
    _short_term_store[(user_id, session_id)].append({"role": role, "content": content})


def _background_memory_update(
    user_id: str,
    conversation: str,
) -> None:
    llm = OpenAIClient()
    memories = extract_memories(llm, conversation)
    if not memories:
        return
    memory_store = PineconeMemoryManager()
    embeddings = llm.embed([m["content"] for m in memories])
    for memory, embedding in zip(memories, embeddings):
        memory_store.upsert_memory(
            memory_id=str(uuid.uuid4()),
            embedding=embedding,
            content=memory["content"],
            user_id=user_id,
            memory_type=memory["memory_type"],
        )


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, background_tasks: BackgroundTasks):
    if not request.user_id or not request.session_id or not request.message:
        raise HTTPException(status_code=400, detail="user_id, session_id, and message are required.")

    settings = get_settings()
    llm = OpenAIClient()
    memory_store = PineconeMemoryManager()

    recent_messages = _get_recent_messages(
        request.user_id, request.session_id, settings.short_term_limit
    )

    query_embedding = llm.embed([request.message])[0]
    memories = memory_store.query_memories(
        embedding=query_embedding, user_id=request.user_id, top_k=settings.memory_top_k
    )

    messages = build_prompt(
        user_input=request.message,
        recent_messages=recent_messages,
        memories=memories,
    )

    reply = llm.chat(messages)

    _add_message(request.user_id, request.session_id, "user", request.message)
    _add_message(request.user_id, request.session_id, "assistant", reply)

    conversation_text = "\n".join(
        [f"{msg['role']}: {msg['content']}" for msg in recent_messages]
        + [f"user: {request.message}", f"assistant: {reply}"]
    )
    background_tasks.add_task(_background_memory_update, request.user_id, conversation_text)

    return ChatResponse(reply=reply)
