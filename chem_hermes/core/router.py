import json
import asyncio
import os
from openai import AsyncOpenAI
from fastapi.responses import StreamingResponse
from core.database import get_messages, save_messages
from skills.prompts import SYSTEM_PROMPT
from tools.schemas import TOOLS
from tools.rdkit_engine import fetch_and_generate_3d

DEEPSEEK_BASE = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-pro")
HEARTBEAT_INTERVAL = int(os.getenv("HEARTBEAT_INTERVAL", "15"))


def _get_client():
    return AsyncOpenAI(base_url=DEEPSEEK_BASE, api_key=DEEPSEEK_API_KEY)


async def _iter_stream_with_heartbeat(stream):
    """Async iterate over an OpenAI stream, yielding heartbeats during gaps."""
    ait = stream.__aiter__()
    while True:
        try:
            chunk = await asyncio.wait_for(ait.__anext__(), timeout=HEARTBEAT_INTERVAL)
            yield chunk
        except asyncio.TimeoutError:
            yield ": heartbeat\n\n"
        except StopAsyncIteration:
            break


async def chat_stream_generator(session_id: str, user_input: str):
    messages = get_messages(session_id)

    if not messages:
        messages.append({"role": "system", "content": SYSTEM_PROMPT})

    messages.append({"role": "user", "content": user_input})

    client = _get_client()

    tool_call_buffer = ""
    tool_call_args_json = ""
    assistant_content = ""
    assistant_reasoning = ""  # DeepSeek thinking mode
    has_tool_calls = False
    molblock = ""

    try:
        # ── First LLM call ──
        stream = await client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=messages,
            tools=TOOLS,
            stream=True,
        )

        async for chunk in _iter_stream_with_heartbeat(stream):
            if isinstance(chunk, str):
                yield chunk
                continue

            delta = chunk.choices[0].delta

            # DeepSeek thinking mode: capture reasoning_content
            reasoning = getattr(delta, 'reasoning_content', None)
            if reasoning:
                assistant_reasoning += reasoning

            if delta.content:
                assistant_content += delta.content
                yield f'data: {json.dumps({"event_type": "text", "payload": delta.content})}\n\n'

            if delta.tool_calls:
                has_tool_calls = True
                for tc in delta.tool_calls:
                    if tc.function and tc.function.arguments:
                        tool_call_buffer += tc.function.arguments

            if chunk.choices[0].finish_reason == "tool_calls" and tool_call_buffer:
                yield f'data: {json.dumps({"event_type": "ui_status", "payload": "thinking"})}\n\n'

                try:
                    args = json.loads(tool_call_buffer)
                except json.JSONDecodeError:
                    decoder = json.JSONDecoder()
                    args, _ = decoder.raw_decode(tool_call_buffer)

                chemical_name = args.get("chemical_name", "")
                tool_call_args_json = tool_call_buffer
                molblock = await fetch_and_generate_3d(chemical_name)

                if molblock.startswith("{"):
                    error_data = json.loads(molblock)
                    yield f'data: {json.dumps({"event_type": "error", "payload": error_data.get("message", "Unknown error")})}\n\n'
                else:
                    yield f'data: {json.dumps({"event_type": "3d_data", "payload": molblock})}\n\n'

                tool_call_buffer = ""

        # ── Save assistant reply into history ──
        if has_tool_calls:
            assistant_msg = {
                "role": "assistant",
                "content": assistant_content or None,
                "tool_calls": [{
                    "id": "call_1",
                    "type": "function",
                    "function": {
                        "name": "get_molecule_3d_data",
                        "arguments": tool_call_args_json,
                    },
                }],
            }
            if assistant_reasoning:
                assistant_msg["reasoning_content"] = assistant_reasoning
            messages.append(assistant_msg)

            # ── Second LLM call: describe the structure ──
            if molblock and not molblock.startswith("{"):
                messages.append({
                    "role": "tool",
                    "tool_call_id": "call_1",
                    "content": "3D structure generated successfully.",
                })

                stream2 = await client.chat.completions.create(
                    model=DEEPSEEK_MODEL,
                    messages=messages,
                    stream=True,
                )
                async for chunk in _iter_stream_with_heartbeat(stream2):
                    if isinstance(chunk, str):
                        yield chunk
                        continue
                    delta = chunk.choices[0].delta
                    if delta.content:
                        yield f'data: {json.dumps({"event_type": "text", "payload": delta.content})}\n\n'

    except Exception as e:
        yield f'data: {json.dumps({"event_type": "error", "payload": f"Server error: {str(e)}"})}\n\n'

    save_messages(session_id, messages)
    yield f'data: {json.dumps({"event_type": "done", "payload": ""})}\n\n'


async def sse_wrapper(session_id: str, msg: str):
    async def event_stream():
        async for data in chat_stream_generator(session_id, msg):
            yield data

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
