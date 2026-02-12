"""
Llama 3.2 inference service via Ollama.
Provides structured prompting for JSON extraction and text generation.
"""

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage
from config import OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_TEMPERATURE
import json
import re
import asyncio
from concurrent.futures import ThreadPoolExecutor

# ── Thread pool for LLM calls (prevents blocking the async event loop) ───────
_executor = ThreadPoolExecutor(max_workers=2)

# ── Shared LLM instance ─────────────────────────────────────────────────────
_llm = ChatOllama(
    model=OLLAMA_MODEL,
    base_url=OLLAMA_BASE_URL,
    temperature=OLLAMA_TEMPERATURE,
    num_predict=1024,       # Limit max tokens for faster responses
    timeout=120,            # 2-minute timeout per call
)


def get_llm() -> ChatOllama:
    """Return the shared ChatOllama instance."""
    return _llm


def invoke_llm(system_prompt: str, user_prompt: str) -> str:
    """
    Send a system + user prompt to Llama 3.2 and return the raw text response.
    Synchronous — use invoke_llm_async for non-blocking calls.
    """
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]
    response = _llm.invoke(messages)
    return response.content


async def invoke_llm_async(system_prompt: str, user_prompt: str) -> str:
    """Non-blocking LLM call — runs in a thread pool."""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(
        _executor, invoke_llm, system_prompt, user_prompt
    )


def invoke_llm_json(system_prompt: str, user_prompt: str) -> dict:
    """
    Send a prompt to Llama 3.2 and parse the response as JSON.
    Only 1 retry (down from 3) for speed.
    """
    raw = ""
    for attempt in range(2):  # Max 2 attempts
        raw = invoke_llm(system_prompt, user_prompt)
        parsed = _extract_json(raw)
        if parsed is not None:
            return parsed

    raise ValueError(
        f"Failed to extract valid JSON from LLM after 2 attempts. "
        f"Last raw output: {raw[:500]}"
    )


def _extract_json(text: str) -> dict | None:
    """
    Attempt to extract a JSON object from LLM output.
    Handles markdown code fences and extra text around JSON.
    """
    # Try direct parse first
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass

    # Try extracting from ```json ... ``` blocks
    match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Try finding first { ... } block
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    return None
