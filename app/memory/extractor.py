import json
from typing import Dict, List

from app.llm.base import LLMClient


EXTRACTION_PROMPT = """Extract long-term memory from the conversation.
Only include stable facts, goals, or preferences.
If nothing important exists, return "NONE".

Return JSON array of objects with:
- content
- memory_type (preference | goal | fact)
"""


def extract_memories(llm: LLMClient, conversation: str) -> List[Dict[str, str]]:
    messages = [
        {"role": "system", "content": EXTRACTION_PROMPT},
        {"role": "user", "content": conversation},
    ]
    raw = llm.chat(messages).strip()
    if raw.upper().startswith("NONE"):
        return []
    try:
        data = json.loads(raw)
        if not isinstance(data, list):
            return []
        results = []
        for item in data:
            content = str(item.get("content", "")).strip()
            memory_type = str(item.get("memory_type", "fact")).strip()
            if content:
                results.append({"content": content, "memory_type": memory_type})
        return results
    except json.JSONDecodeError:
        return []
