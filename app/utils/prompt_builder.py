from typing import Dict, List


SYSTEM_PROMPT = (
    "You are a helpful, intelligent assistant with access to relevant past memories. "
    "Use retrieved memories ONLY when relevant. Do not mention memory retrieval explicitly."
)


def build_prompt(
    user_input: str,
    recent_messages: List[Dict[str, str]],
    memories: List[Dict[str, str]],
) -> List[Dict[str, str]]:
    memory_text = "\n".join(
        [f"- ({m['memory_type']}) {m['content']}" for m in memories]
    ).strip()

    system_content = SYSTEM_PROMPT
    if memory_text:
        system_content += f"\n\nRelevant memories:\n{memory_text}"

    messages = [{"role": "system", "content": system_content}]
    messages.extend(recent_messages)
    messages.append({"role": "user", "content": user_input})
    return messages
