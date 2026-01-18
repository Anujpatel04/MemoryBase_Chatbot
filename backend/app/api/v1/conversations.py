from fastapi import APIRouter, HTTPException, Query

from app.api.schemas import ConversationDetail, ConversationResponse, MessageResponse
from app.db.redis_store import RedisStore


router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationResponse])
async def get_conversations(user_id: str = Query(..., min_length=1)):
    store = RedisStore()
    conversations = await store.list_conversations(user_id)
    return [
        ConversationResponse(
            id=int(conv["id"]),
            title=conv["title"],
            created_at=conv["created_at"],
        )
        for conv in conversations
    ]


@router.get("/{conversation_id}", response_model=ConversationDetail)
async def get_conversation_detail(
    conversation_id: int,
    user_id: str = Query(..., min_length=1),
):
    store = RedisStore()
    conversation = await store.get_conversation(user_id, str(conversation_id))
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    messages = await store.get_recent_messages(user_id, str(conversation_id), 500)
    return ConversationDetail(
        id=int(conversation["id"]),
        title=conversation["title"],
        created_at=conversation["created_at"],
        messages=[
            MessageResponse(
                id=index,
                role=m["role"],
                content=m["content"],
                created_at=m["timestamp"],
            )
            for index, m in enumerate(messages, start=1)
        ],
    )
