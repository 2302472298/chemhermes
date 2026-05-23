import json
import asyncio
import os
import re
from openai import AsyncOpenAI
from fastapi.responses import StreamingResponse
from core.database import get_messages, save_messages
from skills.prompts import SYSTEM_PROMPT
from tools.schemas import TOOLS
from tools.pubchem_api import get_candidates_from_formula
from tools.rdkit_engine import fetch_and_generate_3d

DEEPSEEK_BASE = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-pro")
HEARTBEAT_INTERVAL = int(os.getenv("HEARTBEAT_INTERVAL", "15"))

# Fast pre-fetch: extract potential chemical names from user input
_NAME_PREFIX_PATTERN = re.compile(
    r'(?:展示|显示|查看|看看|画|绘制|可视化|渲染|show|display|draw|render|visualize|view)\s*'
    r'(?:一下\s*)?(?:这个\s*)?(?:分子\s*)?(?:结构\s*)?(?:的\s*)?(?:3[Dd]\s*)?'
)


def _extract_molecule_hint(user_input: str) -> str | None:
    """Quickly extract a likely molecule name or formula from user input."""
    text = user_input.strip()

    # Check for molecular formula: C3H4, C2H6O, etc.
    formula_match = re.match(r'^[A-Z][a-z]?\d*(?:[A-Z][a-z]?\d*)+$', text)
    if not formula_match:
        # Also check "show C3H4" style
        m = re.search(r'\b([A-Z][a-z]?\d*(?:[A-Z][a-z]?\d*)+)\b', text)
        if m:
            formula_match = m

    if formula_match:
        return None  # Formula needs ambiguity lookup, don't pre-fetch as single name

    # Strip name prefixes like "展示", "show", etc.
    stripped = _NAME_PREFIX_PATTERN.sub('', text, count=1).strip()

    # If the remainder looks like a name (Chinese, English letters), use it
    if stripped and len(stripped) >= 1:
        # Don't pre-fetch for pure question words without substance names
        pure_question = _re.match(
            r'^(什么|怎么|如何|为什么|是|哪些|哪一|what|how|why|which|who|谁|什么时候|在哪里)\s*$',
            stripped
        )
        if pure_question:
            return None
        return stripped

    # Fallback: try to extract any non-trivial content from the raw input
    # Remove common prefixes/suffixes and see if something remains
    fallback = _re.sub(r'展示|显示|查看|看看|画|绘制|可视化|帮我|给我|来一个|我想看|我要看', '', text)
    fallback = _re.sub(r'的化学式|的分子结构|的结构|是什么|什么叫|什么是|怎么看|如何看|看一下', '', fallback)
    fallback = fallback.strip()
    # Check if the remainder is a chemical formula
    if _re.match(r'^[A-Z][a-z]?\d*(?:[A-Z][a-z]?\d*)+$', fallback):
        return fallback
    # Check if it's a short Chinese/English term (potential molecule name)
    if len(fallback) >= 1 and len(fallback) <= 30 and not fallback.startswith(('什么', '怎么', '如何', '为什么', '哪些', 'what', 'how', 'why')):
        return fallback

    return None


# Phonetic normalization: fix common speech-to-text homophone errors
import re as _re

_CHEM_HOMOPHONES = {
    '本':'苯','完':'烷','硒':'烯','缺':'炔','全':'醛','同':'酮',
    '纯':'醇','安':'氨','分':'酚','纸':'酯','米':'醚','缩':'羧',
    '绿':'氯','锈':'溴','点':'碘','弗':'氟','圭':'硅','林':'磷',
    '刘':'硫','那':'钠','贾':'钾','盖':'钙','美':'镁','心':'锌',
}

_CHEM_CONTEXT_RE = _re.compile(
    r'化学|分子|结构|展示|显示|查看|看看|画|绘制|可视化|式|键|反应|官能团|原子|合成|制备'
    r'|[苯烷烯炔醛酮醇氨酚酯醚羧羟巯肽苷萘蒽醌咪唑吡咯呋喃]'
)


def _normalize_phonetic(text: str) -> str:
    """Apply chemistry-specific phonetic corrections, gated by chemical context."""
    if not _CHEM_CONTEXT_RE.search(text):
        # Check for bare molecule-like words: formula pattern, or single-term queries
        bare = text.strip().replace('展示', '').replace('显示', '').replace('查看', '').replace('画', '').replace('的化学式', '').replace('的分子结构', '').replace('分子', '').strip()
        is_formula = bool(_re.match(r'^[A-Z][a-z]?\d*(?:[A-Z][a-z]?\d*)+$', bare))
        is_short = len(bare) <= 10
        if not (is_formula or is_short):
            return text
    for wrong, correct in _CHEM_HOMOPHONES.items():
        text = text.replace(wrong, correct)
    return text


def _get_client():
    import httpx
    return AsyncOpenAI(
        base_url=DEEPSEEK_BASE,
        api_key=DEEPSEEK_API_KEY,
        timeout=httpx.Timeout(90.0, connect=15.0, read=60.0),
        max_retries=2,
    )


async def _iter_stream_with_heartbeat(stream):
    ait = stream.__aiter__()
    while True:
        try:
            chunk = await asyncio.wait_for(ait.__anext__(), timeout=HEARTBEAT_INTERVAL)
            yield chunk
        except asyncio.TimeoutError:
            yield ": heartbeat\n\n"
        except StopAsyncIteration:
            break


def _yield_text(payload: str) -> str:
    return f'data: {json.dumps({"event_type": "text", "payload": payload})}\n\n'


def _yield_error(payload: str) -> str:
    return f'data: {json.dumps({"event_type": "error", "payload": payload})}\n\n'


def _yield_3d_data(payload: str) -> str:
    return f'data: {json.dumps({"event_type": "3d_data", "payload": payload})}\n\n'


def _yield_candidates(payload: list) -> str:
    return f'data: {json.dumps({"event_type": "candidates", "payload": payload})}\n\n'


def _yield_done() -> str:
    return f'data: {json.dumps({"event_type": "done", "payload": ""})}\n\n'


def _yield_ui_status(payload: str) -> str:
    return f'data: {json.dumps({"event_type": "ui_status", "payload": payload})}\n\n'


def _yield_reaction_start(reactants: list, products: list) -> str:
    return f'data: {json.dumps({"event_type": "reaction_start", "payload": {"reactants": reactants, "products": products}}, ensure_ascii=False)}\n\n'


def _yield_reaction_3d(molecules: list) -> str:
    return f'data: {json.dumps({"event_type": "reaction_3d", "payload": {"molecules": molecules}}, ensure_ascii=False)}\n\n'


def _yield_atom_mapping(mapping: dict) -> str:
    return f'data: {json.dumps({"event_type": "atom_mapping", "payload": mapping}, ensure_ascii=False)}\n\n'


def _yield_reaction_done() -> str:
    return f'data: {json.dumps({"event_type": "reaction_done", "payload": {}})}\n\n'


async def _execute_tool(tool_name: str, args: dict, pre_fetched: str | None = None) -> str:
    """Execute a tool, using pre-fetched result if available."""
    if tool_name == "get_molecule_3d_data":
        if pre_fetched and not pre_fetched.startswith("{"):
            return pre_fetched
        chemical_name = args.get("chemical_name", "")
        return await fetch_and_generate_3d(chemical_name)

    if tool_name == "lookup_molecular_formula":
        formula = args.get("formula", "")
        if not formula:
            return json.dumps({"status": "error", "message": "缺少分子式参数"})
        candidates = await get_candidates_from_formula(formula)
        return json.dumps({"status": "ok", "candidates": candidates}, ensure_ascii=False)

    if tool_name == "visualize_reaction_equation":
        result = await _execute_reaction(
            args.get("reactants", []),
            args.get("products", [])
        )
        return json.dumps(result, ensure_ascii=False)

    return json.dumps({"status": "error", "message": f"未知工具: {tool_name}"})


async def _execute_reaction(reactants: list, products: list) -> dict:
    """Parallel fetch all molecule structures + MCS mapping for a reaction."""
    from tools.mcs_mapper import compute_reaction_mapping
    import asyncio as asyncio_mod

    # Collect unique molecule names from reactants and products
    names = set()
    for r in reactants:
        names.add(r.get("name", r.get("formula", "")))
    for p in products:
        names.add(p.get("name", p.get("formula", "")))

    # Parallel fetch all 3D structures
    tasks = {name: asyncio_mod.create_task(fetch_and_generate_3d(name)) for name in names}
    results = {}
    for name, task in tasks.items():
        try:
            molblock = await task
            if molblock and not molblock.startswith("{"):
                results[name] = molblock
        except Exception:
            pass

    if not results:
        return {"status": "error", "message": "Failed to fetch any molecule structures"}

    # Build molecules list for reaction_3d event
    molecules = []
    for i, r in enumerate(reactants):
        name = r.get("name", r.get("formula", ""))
        if name in results:
            molecules.append({
                "role": "reactant", "index": i,
                "name": name, "formula": r.get("formula", ""),
                "coefficient": r.get("coefficient", 1),
                "mol_block": results[name],
            })
    for i, p in enumerate(products):
        name = p.get("name", p.get("formula", ""))
        if name in results:
            molecules.append({
                "role": "product", "index": i,
                "name": name, "formula": p.get("formula", ""),
                "coefficient": p.get("coefficient", 1),
                "mol_block": results[name],
            })

    # MCS atom mapping
    r_blocks = [m["mol_block"] for m in molecules if m["role"] == "reactant"]
    p_blocks = [m["mol_block"] for m in molecules if m["role"] == "product"]
    atom_mapping = compute_reaction_mapping(r_blocks, p_blocks)

    return {
        "status": "ok",
        "molecules": molecules,
        "atom_mapping": atom_mapping,
    }


async def chat_stream_generator(session_id: str, user_input: str):
    # Apply phonetic normalization for voice input tolerance
    user_input = _normalize_phonetic(user_input)

    messages = get_messages(session_id)

    if not messages:
        messages.append({"role": "system", "content": SYSTEM_PROMPT})

    messages.append({"role": "user", "content": user_input})

    # ── Pre-fetch: extract molecule hint and start fetching in parallel ──
    molecule_hint = _extract_molecule_hint(user_input)
    pre_fetch_task = None
    if molecule_hint:
        pre_fetch_task = asyncio.create_task(fetch_and_generate_3d(molecule_hint))

    client = _get_client()

    max_tool_rounds = 3
    for _ in range(max_tool_rounds):
        tool_call_buffer = ""
        tool_name = ""
        assistant_content = ""
        assistant_reasoning = ""
        has_tool_calls = False
        tool_result = None
        candidates_data = None

        # ── Retry entire stream+tool round on transient connection errors ──
        round_ok = False
        MAX_STREAM_RETRIES = 3
        for round_attempt in range(MAX_STREAM_RETRIES):
            # Reset accumulators for this attempt
            tool_call_buffer = ""
            tool_name = ""
            assistant_content = ""
            assistant_reasoning = ""
            has_tool_calls = False

            try:
                # Fresh client per attempt to avoid stale connection pools
                if round_attempt > 0:
                    client = _get_client()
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

                    reasoning = getattr(delta, 'reasoning_content', None)
                    if reasoning:
                        assistant_reasoning += reasoning

                    if delta.content:
                        assistant_content += delta.content
                        yield _yield_text(delta.content)

                    if delta.tool_calls:
                        has_tool_calls = True
                        for tc in delta.tool_calls:
                            if tc.function:
                                if tc.function.name:
                                    tool_name = tc.function.name
                                if tc.function.arguments:
                                    tool_call_buffer += tc.function.arguments

                    if chunk.choices[0].finish_reason == "tool_calls" and tool_call_buffer:
                        yield _yield_ui_status("thinking")

                        try:
                            args = json.loads(tool_call_buffer)
                        except json.JSONDecodeError:
                            decoder = json.JSONDecoder()
                            args, _ = decoder.raw_decode(tool_call_buffer)

                        # Await pre-fetch or execute fresh
                        pre_result = None
                        if pre_fetch_task and tool_name == "get_molecule_3d_data":
                            try:
                                pre_result = await pre_fetch_task
                            except Exception:
                                pre_result = None

                        tool_result = await _execute_tool(tool_name, args, pre_result)

                        # Handle candidates
                        if tool_name == "lookup_molecular_formula":
                            try:
                                result_obj = json.loads(tool_result)
                                candidates_data = result_obj.get("candidates", [])
                                if candidates_data:
                                    yield _yield_candidates(candidates_data)
                            except json.JSONDecodeError:
                                pass

                        # Handle 3D data
                        if tool_name == "get_molecule_3d_data":
                            if tool_result.startswith("{"):
                                error_data = json.loads(tool_result)
                                yield _yield_error(error_data.get("message", "Unknown error"))
                            else:
                                if not assistant_content:
                                    yield _yield_ui_status("3d_ready")
                                yield _yield_3d_data(tool_result)

                        # Handle reaction equation
                        if tool_name == "visualize_reaction_equation":
                            try:
                                result_obj = json.loads(tool_result)
                                if result_obj.get("status") == "error":
                                    yield _yield_error(result_obj.get("message", "Reaction visualization failed"))
                                else:
                                    molecules = result_obj.get("molecules", [])
                                    if molecules:
                                        yield _yield_reaction_start(
                                            args.get("reactants", []),
                                            args.get("products", [])
                                        )
                                        yield _yield_reaction_3d(molecules)
                                        mapping = result_obj.get("atom_mapping")
                                        if mapping:
                                            yield _yield_atom_mapping(mapping)
                                        yield _yield_reaction_done()
                                        if not assistant_content:
                                            assistant_content = "已展示反应方程式"
                                        break
                            except json.JSONDecodeError:
                                yield _yield_error("Failed to parse reaction result")
                        break

                round_ok = True
                break  # Success

            except Exception as e:
                err_msg = str(e).lower()
                is_transient = any(kw in err_msg for kw in (
                    'incomplete', 'peer closed', 'connection',
                    'timeout', 'timed out', 'reset by',
                ))
                if round_attempt < MAX_STREAM_RETRIES - 1 and is_transient:
                    delay = 1.0 * (2 ** round_attempt)  # 1s, 2s, 4s
                    yield _yield_ui_status("retrying")
                    await asyncio.sleep(delay)
                    continue
                yield _yield_error(f"Server error: {str(e)}")
                save_messages(session_id, messages)
                yield _yield_done()
                return

        if not round_ok:
            yield _yield_error("Server error: failed after retry")
            save_messages(session_id, messages)
            yield _yield_done()
            return

        # ── Save assistant + tool messages ──
        if has_tool_calls and tool_name:
            assistant_msg = {
                "role": "assistant",
                "content": assistant_content or None,
                "tool_calls": [{
                    "id": "call_1",
                    "type": "function",
                    "function": {
                        "name": tool_name,
                        "arguments": tool_call_buffer,
                    },
                }],
            }
            if assistant_reasoning:
                assistant_msg["reasoning_content"] = assistant_reasoning
            messages.append(assistant_msg)

            # Build tool result content
            if tool_name == "lookup_molecular_formula":
                try:
                    result_obj = json.loads(tool_result)
                    candidates = result_obj.get("candidates", [])
                    if candidates:
                        summary = f"Found {len(candidates)} structural candidates for this formula:\n"
                        for c in candidates:
                            summary += f"- {c['name']} (CID: {c['cid']}, SMILES: {c['smiles']})\n"
                        summary += "\nAsk the user which one they want."
                        tool_content = summary
                    else:
                        tool_content = "No structural candidates found for this formula."
                except json.JSONDecodeError:
                    tool_content = tool_result
            elif tool_name == "get_molecule_3d_data":
                if tool_result.startswith("{"):
                    tool_content = tool_result
                else:
                    tool_content = "3D structure generated successfully."
            else:
                tool_content = tool_result

            messages.append({
                "role": "tool",
                "tool_call_id": "call_1",
                "content": tool_content,
            })

            # ── Second LLM call: only for formula ambiguity (needs model to explain candidates) ──
            if tool_name == "lookup_molecular_formula":
                stream2 = await client.chat.completions.create(
                    model=DEEPSEEK_MODEL,
                    messages=messages,
                    stream=True,
                )
                second_content = ""
                async for chunk in _iter_stream_with_heartbeat(stream2):
                    if isinstance(chunk, str):
                        yield chunk
                        continue
                    delta = chunk.choices[0].delta
                    if delta.content:
                        second_content += delta.content
                        yield _yield_text(delta.content)

                if second_content:
                    messages.append({"role": "assistant", "content": second_content})
            elif tool_name == "get_molecule_3d_data":
                if not assistant_content:
                    messages.append({"role": "assistant", "content": "已展示3D结构"})
                # Prevent second LLM call — structure is already rendered
                break
            elif tool_name == "visualize_reaction_equation":
                if not assistant_content:
                    messages.append({"role": "assistant", "content": "已展示反应方程式"})
                break

        if not has_tool_calls and assistant_content:
            messages.append({"role": "assistant", "content": assistant_content})
            break

        if not has_tool_calls:
            break

    # Clean up pre-fetch task if still running
    if pre_fetch_task and not pre_fetch_task.done():
        pre_fetch_task.cancel()

    save_messages(session_id, messages)
    yield _yield_done()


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
