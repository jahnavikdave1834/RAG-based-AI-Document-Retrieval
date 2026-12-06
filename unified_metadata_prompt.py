"""
Builds the single "unified" metadata-extraction prompt used by rag_utils.extract_metadata_with_llm.

The LLM's JSON answer is consumed by rag.parse_metadata, which expects these keys:
    product_name, product_type, attributes (dict), history_context (dict with
    last_product, inferred_category, conversation_type).
"""

from typing import Any, Dict, List, Union

MAX_INPUT_CHARS = 6000
MAX_HISTORY_TURNS = 6

_SCHEMA_EXAMPLE = """{
  "product_name": "string or null",
  "product_type": "string or null",
  "attributes": {
    "wattage": "number or null",
    "voltage": "string or null",
    "dimensions": "string or null",
    "material": "string or null",
    "model_number": "string or null",
    "section_type": "string or null"
  },
  "history_context": {
    "last_product": "string or null",
    "inferred_category": "string or null",
    "conversation_type": "new_query | follow_up | comparison | general"
  }
}"""


def _format_history(chat_history: Union[str, List[Dict[str, Any]], None]) -> str:
    if not chat_history:
        return "(none)"
    if isinstance(chat_history, str):
        return chat_history.strip() or "(none)"
    lines = []
    for msg in chat_history[-MAX_HISTORY_TURNS:]:
        if isinstance(msg, dict):
            role = msg.get("role", "user")
            content = str(msg.get("content", "")).strip()
            if content:
                lines.append(f"{role}: {content}")
    return "\n".join(lines) or "(none)"


def build_unified_metadata_prompt(query: str, chat_history: Union[str, List[Dict[str, Any]], None] = "") -> str:
    """Return a prompt asking the LLM to extract structured metadata as JSON."""
    text = (query or "").strip()
    if len(text) > MAX_INPUT_CHARS:
        text = text[:MAX_INPUT_CHARS] + " ..."

    return f"""You extract structured metadata from text (a document excerpt or a user question).

Rules:
- Use only information present in the text or conversation history. Never invent values.
- Use null for anything not stated.
- Numbers (e.g. wattage) must be plain numbers without units.
- Put any other clearly stated specifications inside "attributes" using short snake_case keys.
- "history_context" describes how the text relates to the conversation history.

Return JSON with exactly this shape:
{_SCHEMA_EXAMPLE}

Conversation history:
{_format_history(chat_history)}

Text:
\"\"\"{text}\"\"\"
"""
