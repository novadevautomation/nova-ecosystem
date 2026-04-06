"""
Central Anthropic SDK wrapper.
All three parts of the ecosystem import this — never instantiate the client directly.
Features: automatic retries, token logging, structured tool-use support.
"""
import time
from typing import Any

import anthropic
from config.settings import ANTHROPIC_API_KEY, CLAUDE_MODEL
from shared.logger import get_logger

log = get_logger("claude_client")

_client: anthropic.Anthropic | None = None


def get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    return _client


def chat(
    prompt: str,
    system: str = "",
    model: str = CLAUDE_MODEL,
    max_tokens: int = 4096,
    temperature: float = 0.7,
    retries: int = 3,
    retry_delay: float = 5.0,
) -> str:
    """
    Simple single-turn chat. Returns the text response.
    Retries on rate-limit or transient errors.
    """
    client = get_client()
    messages = [{"role": "user", "content": prompt}]
    kwargs: dict[str, Any] = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": messages,
    }
    if system:
        kwargs["system"] = system

    for attempt in range(1, retries + 1):
        try:
            response = client.messages.create(**kwargs)
            text = response.content[0].text
            log.debug(
                f"Chat OK | tokens in={response.usage.input_tokens} out={response.usage.output_tokens}"
            )
            return text
        except anthropic.RateLimitError:
            wait = retry_delay * attempt
            log.warning(f"Rate limit hit, retrying in {wait}s (attempt {attempt}/{retries})")
            time.sleep(wait)
        except anthropic.APIError as e:
            if attempt == retries:
                raise
            log.warning(f"API error: {e}. Retrying ({attempt}/{retries})")
            time.sleep(retry_delay)

    raise RuntimeError("Claude API failed after all retries")


def chat_with_tools(
    prompt: str,
    tools: list[dict],
    system: str = "",
    model: str = CLAUDE_MODEL,
    max_tokens: int = 4096,
) -> tuple[str, list[dict]]:
    """
    Tool-use turn. Returns (text_response, list_of_tool_calls).
    tool_calls: [{"name": str, "input": dict, "id": str}]
    """
    client = get_client()
    messages = [{"role": "user", "content": prompt}]
    kwargs: dict[str, Any] = {
        "model": model,
        "max_tokens": max_tokens,
        "tools": tools,
        "messages": messages,
    }
    if system:
        kwargs["system"] = system

    response = client.messages.create(**kwargs)
    text_parts = []
    tool_calls = []

    for block in response.content:
        if block.type == "text":
            text_parts.append(block.text)
        elif block.type == "tool_use":
            tool_calls.append({"name": block.name, "input": block.input, "id": block.id})

    log.debug(f"Tool-use OK | tools called: {[t['name'] for t in tool_calls]}")
    return "\n".join(text_parts), tool_calls


def agentic_loop(
    initial_prompt: str,
    tools: list[dict],
    tool_executor,  # callable(name, input) -> str
    system: str = "",
    model: str = CLAUDE_MODEL,
    max_tokens: int = 4096,
    max_iterations: int = 10,
) -> str:
    """
    Full agent loop: Claude reasons → calls tool → result fed back → repeat until no tools.
    tool_executor: function that receives (tool_name, tool_input) and returns a string result.
    Returns the final text response.
    """
    client = get_client()
    messages = [{"role": "user", "content": initial_prompt}]

    for iteration in range(max_iterations):
        kwargs: dict[str, Any] = {
            "model": model,
            "max_tokens": max_tokens,
            "tools": tools,
            "messages": messages,
        }
        if system:
            kwargs["system"] = system

        response = client.messages.create(**kwargs)
        log.debug(f"Agent loop iteration {iteration + 1} | stop_reason={response.stop_reason}")

        # Collect tool calls from this turn
        tool_calls = [b for b in response.content if b.type == "tool_use"]
        text_blocks = [b for b in response.content if b.type == "text"]

        if response.stop_reason == "end_turn" or not tool_calls:
            # Done — return final text
            return "\n".join(b.text for b in text_blocks)

        # Add assistant message to history
        messages.append({"role": "assistant", "content": response.content})

        # Execute each tool and collect results
        tool_results = []
        for tc in tool_calls:
            log.info(f"Executing tool: {tc.name}")
            try:
                result = tool_executor(tc.name, tc.input)
            except Exception as e:
                result = f"ERROR: {e}"
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": tc.id,
                "content": str(result),
            })

        messages.append({"role": "user", "content": tool_results})

    log.warning("Agent loop hit max_iterations — returning last text")
    return ""
