import logging
import uuid
from datetime import datetime
from typing import List

from fastapi import APIRouter, BackgroundTasks, HTTPException
from fastapi.responses import StreamingResponse

from app.api.schemas import ChatRequest, ChatResponse
from app.core.config import settings
from app.db.redis_store import RedisStore
from app.llm.client import LLMClient
from app.memory.extractor import extract_memories
from app.memory.manager import MemoryManager
from app.utils.prompt_builder import build_prompt


router = APIRouter(prefix="/chat", tags=["chat"])


async def _extract_and_store_memory(
    user_id: str,
    conversation_text: str,
    llm: LLMClient,
) -> None:
    try:
        logger = logging.getLogger("memory")
        memories = await extract_memories(llm, conversation_text)
        if not memories:
            logger.info("memory_extract_none", extra={"user_id": user_id})
            return
        manager = MemoryManager()
        embeddings = await llm.embed([m["content"] for m in memories])
        for memory, embedding in zip(memories, embeddings):
            manager.store_memory(
                memory_id=str(uuid.uuid4()),
                embedding=embedding,
                content=memory["content"],
                user_id=user_id,
                memory_type=memory["memory_type"],
            )
        manager.expire_old_memories(user_id)
        logger.info(
            "memory_store_ok",
            extra={"user_id": user_id, "count": len(memories)},
        )
    except Exception:
        logging.getLogger("memory").exception(
            "memory_store_failed", extra={"user_id": user_id}
        )
        return


@router.post("", response_model=ChatResponse)
async def chat(
    payload: ChatRequest,
    background_tasks: BackgroundTasks,
):
    user_id = payload.user_id.strip()
    if not user_id:
        raise HTTPException(status_code=400, detail="user_id is required.")

    llm = LLMClient()
    memory_manager = MemoryManager()

    store = RedisStore()
    conversation = await store.get_conversation(user_id, payload.session_id)
    if not conversation:
        conversation = await store.create_conversation(
            user_id, payload.session_id, f"Conversation {datetime.utcnow().isoformat()}"
        )

    recent_msgs = await store.get_recent_messages(
        user_id, payload.session_id, settings.short_term_limit
    )

    try:
        query_embedding = (await llm.embed([payload.message]))[0]
        memories = memory_manager.retrieve_memories(
            embedding=query_embedding, user_id=user_id, top_k=settings.memory_top_k
        )
    except Exception:
        memories = []

    messages = build_prompt(payload.message, recent_msgs, memories)
    reply = await llm.chat(messages)

    await store.add_message(user_id, payload.session_id, "user", payload.message)
    await store.add_message(user_id, payload.session_id, "assistant", reply)

    conversation_text = "\n".join(
        [f"{msg['role']}: {msg['content']}" for msg in recent_msgs]
        + [f"user: {payload.message}", f"assistant: {reply}"]
    )
    background_tasks.add_task(_extract_and_store_memory, user_id, conversation_text, llm)

    return ChatResponse(reply=reply)


@router.post("/stream")
async def chat_stream(
    payload: ChatRequest,
    background_tasks: BackgroundTasks,
):
    user_id = payload.user_id.strip()
    if not user_id:
        raise HTTPException(status_code=400, detail="user_id is required.")

    llm = LLMClient()
    memory_manager = MemoryManager()
    store = RedisStore()

    conversation = await store.get_conversation(user_id, payload.session_id)
    if not conversation:
        conversation = await store.create_conversation(
            user_id, payload.session_id, f"Conversation {datetime.utcnow().isoformat()}"
        )

    recent_msgs = await store.get_recent_messages(
        user_id, payload.session_id, settings.short_term_limit
    )
    try:
        query_embedding = (await llm.embed([payload.message]))[0]
        memories = memory_manager.retrieve_memories(
            embedding=query_embedding, user_id=user_id, top_k=settings.memory_top_k
        )
    except Exception:
        memories = []

    messages = build_prompt(payload.message, recent_msgs, memories)

    async def event_generator():
        chunks = []
        async for token in llm.stream_chat(messages):
            chunks.append(token)
            yield f"data: {token}\n\n"
        reply = "".join(chunks).strip()
        await store.add_message(user_id, payload.session_id, "user", payload.message)
        await store.add_message(user_id, payload.session_id, "assistant", reply)
        conversation_text = "\n".join(
            [f"{msg['role']}: {msg['content']}" for msg in recent_msgs]
            + [f"user: {payload.message}", f"assistant: {reply}"]
        )
        background_tasks.add_task(_extract_and_store_memory, user_id, conversation_text, llm)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
