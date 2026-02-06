import json
import os
from typing import Any, Dict, List, Tuple, Optional

from openai import OpenAI

from agent.tools import (
    tool_get_schema_summary,
    tool_get_table_stats,
    tool_run_sql_query,
    tool_create_github_issue,
)

SYSTEM_INSTRUCTIONS = (
    "You are a Data Insights assistant.\n"
    "Rules:\n"
    "- You MUST use tools (function calling) to answer questions about the database.\n"
    "- NEVER request the whole database. Only use schema summaries and query previews returned by tools.\n"
    "- Only read-only queries are allowed (SELECT or WITH ... SELECT).\n"
    "- If user asks for human help or explicitly asks for a ticket, create a support ticket.\n"
    "- Be concise, business-friendly, and include the SQL used when helpful.\n"
)


def _tools_spec() -> list[dict]:
    # Responses API tool schema: name/description/parameters are top-level
    return [
        {
            "type": "function",
            "name": "get_table_stats",
            "description": "Get table list and row counts for quick business overview.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
        {
            "type": "function",
            "name": "get_schema_summary",
            "description": "Get database schema (tables + columns).",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
        {
            "type": "function",
            "name": "run_sql_query",
            "description": "Run a safe read-only SQL query (SELECT-only). Returns a preview of results.",
            "parameters": {
                "type": "object",
                "properties": {"sql": {"type": "string", "description": "SQL query (SELECT-only)."}},
                "required": ["sql"],
                "additionalProperties": False,
            },
        },
        {
            "type": "function",
            "name": "create_support_ticket",
            "description": "Create a support ticket for a human to help (GitHub issue).",
            "parameters": {
                "type": "object",
                "properties": {"title": {"type": "string"}, "body": {"type": "string"}},
                "required": ["title", "body"],
                "additionalProperties": False,
            },
        },
    ]


def _call_tool(name: str, args: Dict[str, Any], db_path: str) -> Dict[str, Any]:
    if name == "get_table_stats":
        return tool_get_table_stats(db_path)
    if name == "get_schema_summary":
        return tool_get_schema_summary(db_path)
    if name == "run_sql_query":
        return tool_run_sql_query(db_path, args.get("sql", ""))
    if name == "create_support_ticket":
        return tool_create_github_issue(args.get("title", "Support request"), args.get("body", ""))
    return {"ok": False, "error": f"Unknown tool: {name}"}


# -------- SDK-shape helpers --------
def _item_type(x: Any) -> Optional[str]:
    if hasattr(x, "type"):
        return x.type
    if isinstance(x, dict):
        return x.get("type")
    return None


def _tool_name(tc: Any) -> str:
    if hasattr(tc, "name") and tc.name:
        return tc.name
    if hasattr(tc, "function") and tc.function and getattr(tc.function, "name", None):
        return tc.function.name
    if isinstance(tc, dict):
        return tc.get("name") or (tc.get("function") or {}).get("name") or ""
    return ""


def _tool_args(tc: Any) -> str:
    if hasattr(tc, "arguments") and tc.arguments is not None:
        return tc.arguments
    if hasattr(tc, "function") and tc.function and getattr(tc.function, "arguments", None) is not None:
        return tc.function.arguments
    if isinstance(tc, dict):
        return tc.get("arguments") or (tc.get("function") or {}).get("arguments") or "{}"
    return "{}"


def _tool_call_id(tc: Any) -> Optional[str]:
    # Responses API uses call_id for matching outputs
    if hasattr(tc, "call_id") and tc.call_id:
        return tc.call_id
    if hasattr(tc, "id") and tc.id:
        return tc.id
    if isinstance(tc, dict):
        return tc.get("call_id") or tc.get("id")
    return None


def agent_loop(
    user_text: str,
    db_path: str,
    conversation: List[Dict[str, Any]],
    model: Optional[str] = None,
    max_rounds: int = 6,
) -> Tuple[str, List[str], List[Dict[str, Any]]]:
    """
    Correct Responses API tool-calling loop using previous_response_id:
    1) Create a response with messages + tools
    2) If tool calls returned, execute tools
    3) Send function_call_output items with previous_response_id = prior response id
    4) Repeat until no tool calls
    """
    logs: List[str] = []
    model = model or os.getenv("OPENAI_MODEL", "gpt-4.1")
    client = OpenAI()
    tools = _tools_spec()

    # Build base chat messages (store only user/assistant messages in session)
    base_messages: List[Dict[str, Any]] = []
    for msg in conversation:
        if isinstance(msg, dict) and msg.get("role") in ("user", "assistant") and "content" in msg:
            base_messages.append({"role": msg["role"], "content": msg["content"]})

    base_messages.append({"role": "user", "content": user_text})

    previous_response_id: Optional[str] = None

    # Round 1: send full messages
    logs.append(f"[Round 1] responses.create(model={model}) messages={len(base_messages)}")
    resp = client.responses.create(
        model=model,
        instructions=SYSTEM_INSTRUCTIONS,
        tools=tools,
        input=base_messages,
    )
    previous_response_id = getattr(resp, "id", None)

    for round_idx in range(1, max_rounds + 1):
        output_items = list(resp.output or [])
        tool_calls = [it for it in output_items if _item_type(it) == "function_call"]
        logs.append(f"[Round {round_idx}] tool_calls={len(tool_calls)} resp_id={previous_response_id}")

        if not tool_calls:
            final_text = resp.output_text or "(No text output.)"
            new_conversation = base_messages + [{"role": "assistant", "content": final_text}]
            return final_text, logs, new_conversation

        # Execute tool calls and send outputs back referencing previous_response_id
        tool_outputs: List[Dict[str, Any]] = []

        for tc in tool_calls:
            name = _tool_name(tc)
            call_id = _tool_call_id(tc)
            raw_args = _tool_args(tc)

            try:
                args = json.loads(raw_args or "{}")
            except json.JSONDecodeError:
                args = {}

            logs.append(f"[Tool Call] {name} call_id={call_id} args={args}")

            result = _call_tool(name, args, db_path=db_path)
            logs.append(f"[Tool Result] {name} ok={result.get('ok', True)}")

            tool_outputs.append(
                {
                    "type": "function_call_output",
                    "call_id": call_id,
                    "output": json.dumps(result, ensure_ascii=False),
                }
            )

        # Next response: ONLY tool outputs, linked to the prior response id
        logs.append(f"[Round {round_idx+1}] responses.create(previous_response_id={previous_response_id}) outputs={len(tool_outputs)}")
        resp = client.responses.create(
            model=model,
            previous_response_id=previous_response_id,
            input=tool_outputs,
        )
        previous_response_id = getattr(resp, "id", previous_response_id)

    fallback = "I couldn’t finish within the tool-call limit. If you want, I can create a support ticket for a human."
    new_conversation = base_messages + [{"role": "assistant", "content": fallback}]
    return fallback, logs, new_conversation


def run_agent_turn(
    user_text: str,
    db_path: str,
    conversation: List[Dict[str, Any]],
) -> Tuple[str, List[str]]:
    text, logs, new_conv = agent_loop(user_text=user_text, db_path=db_path, conversation=conversation)

    # Persist ONLY user/assistant messages in session (Streamlit rerun-safe)
    cleaned: List[Dict[str, Any]] = []
    for item in new_conv:
        if isinstance(item, dict) and item.get("role") in ("user", "assistant") and "content" in item:
            cleaned.append({"role": item["role"], "content": item["content"]})

    conversation.clear()
    conversation.extend(cleaned)
    return text, logs
