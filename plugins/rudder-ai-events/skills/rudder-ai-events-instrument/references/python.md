# Python recipes (`rudderstack-ai`, spec v0.4)

Python 3.12+. The package has no dependencies of its own; the extra for each library the app uses (`openai`, `anthropic`, `google-genai`, `bedrock`, `langchain`, `openai-agents`, `claude-agent-sdk`, `litellm`, `mcp`, `tracing`) only declares the supported version of that library, which the app already has. `tracing` is only for exporting OpenTelemetry spans; AI events do not need it.

`<VERSION>` below is the plan's `sdks[].version`: 0.10.0 or later.

Full API reference: the package README on the `rudderstack-ai` PyPI page.

## 1. Install (exact pins)

| Manager | Command or line |
|---|---|
| uv | `uv add "rudderstack-ai[openai]==<VERSION>"` |
| poetry | `poetry add "rudderstack-ai[openai]==<VERSION>"` |
| pip + requirements file | add `rudderstack-ai[openai]==<VERSION>` to `requirements.txt`, then `pip install -r requirements.txt` |
| pyproject without a lock tool | add `"rudderstack-ai[openai]==<VERSION>"` to `[project] dependencies` |

Replace `openai` with the plan's `extras`, comma-separated (`rudderstack-ai[anthropic,langchain]==<VERSION>`). The `mcp` extra declares `mcp>=1.30.0,<3` (1.x and 2.x); an MCP server on the standalone `fastmcp` package is `blocked` in the plan, not migrated here. Only when the plan says `rudderstack.client: new`, also add `rudder-sdk-python` pinned to its latest release. If the resolver tries to move an existing library (for example LiteLLM needs `openai<3`), stop and ask.

## 2. Configure once at startup

In the module that creates the RudderStack client, at module level right after it (runs once, on import, before any request or job); or at app startup (FastAPI lifespan, Django `AppConfig.ready()`, Flask app factory, a worker's `main()`) when that module is not imported at startup. Background-only apps: `identity_from_cookies=False`.

```python
import rudderstack.ai

from myapp.analytics import rudder_client  # the app's existing rudder-sdk-python client or module

rudderstack.ai.configure(
    analytics=rudder_client,
    capture_content=False,  # spec.config.capture_content
    # tool_breakdown=True,  # spec.config.tool_breakdown
    # server_feedback=False,  # only when client_events.opt_out lists server_feedback
)
```

No existing client (`client: new`):

```python
import os

from rudderstack.analytics.client import Client

rudder_client = Client(
    write_key=os.environ["RUDDERSTACK_WRITE_KEY"],
    host=os.environ["RUDDERSTACK_DATA_PLANE_URL"],
)
```

The module form also works: `import rudderstack.analytics as rudder_analytics; rudder_analytics.write_key = ...; rudder_analytics.dataPlaneUrl = ...; configure(analytics=rudder_analytics)`. Use the env var names from the plan; never create or edit `.env` files.

A client created on first use (or events that must carry the app's own message context, such as `context.groupId`): pass an adapter. The SDK calls `track(**kwargs)` and, on flush, `flush()`.

```python
class LazyRudder:
    def track(self, **kwargs):
        context = {**(kwargs.pop("context", None) or {}), "groupId": current_group_id()}  # same context the app's own track() calls set
        return get_rudder_client().track(context=context, **kwargs)

    def flush(self):
        return get_rudder_client().flush()


rudderstack.ai.configure(analytics=LazyRudder())
```

Only the v0.4 options the plan enables:

```python
rudderstack.ai.configure(
    emit_llm_calls=True,
    sample_rates={"ai_llm_response_received": 0.1, "mcp_tool_called": 0.05},
    credits=price_call,  # app function: CreditCall -> nonnegative credits or None
    emit_task_started=True,  # optional ai_task_started on new tasks, never resume
)
```

Unlisted events are unsampled; leave answers out for exact counts and cost. Kept sampled events carry `sample_rate`. The credits hook takes `CreditCall` after USD pricing for successful calls with known usage; `record_call(credits=...)` overrides it. `total_credits` is absent if any successful call has unknown credits.

## 3. Wrap the model client (or add the framework integration)

```python
from openai import OpenAI
from rudderstack.ai.openai import wrap_openai

client = wrap_openai(OpenAI())  # a proxy: isinstance(client, OpenAI) is False; rudderstack.ai.unwrap(client) returns the original
# AzureOpenAI / gateways: wrap_openai(OpenAI(base_url=...), provider="azure.ai.openai" | "openrouter" | "litellm")
```

When a router or fallback serves another model than the one requested, the OpenAI, Anthropic and Google Gen AI clients and LiteLLM send `requested_model` next to the served `model`, streamed or not (a dated snapshot of the requested model counts as the same model); nothing to add. `record_call(requested_model=...)` follows the same rule.

| Integration | Change |
|---|---|
| Anthropic | `wrap_anthropic(Anthropic())` from `rudderstack.ai.anthropic` (`AnthropicBedrock`: `provider="aws.bedrock"`; `AnthropicVertex`: `provider="gcp.vertex_ai"`) |
| Google Gen AI | `wrap_google_genai(genai.Client(...))` from `rudderstack.ai.google_genai` (provider `gcp.gemini`, or `gcp.vertex_ai` for a `vertexai=True` client) |
| Bedrock | `wrap_bedrock(boto3.client("bedrock-runtime", region_name=...))` from `rudderstack.ai.bedrock`: tracks `converse` / `converse_stream`; `invoke_model` is not tracked (`record_call` below) |
| LangChain / LangGraph / Deep Agents | `handler = RudderStackCallbackHandler(agent_name="support_agent")` from `rudderstack.ai.langchain`; add it to the run's `config={"callbacks": [handler]}`, never to a model constructor; tag agents with `"tags": ["agent:<name>"]` |
| Claude Agent SDK | `tracked_query(prompt=..., options=..., user_id=..., conversation_id=...)` from `rudderstack.ai.claude_agent_sdk` instead of `query()`; `ClaudeSDKClient`, an app-owned `query()` chokepoint, or tests that patch `claude_agent_sdk.query` (`tracked_query` imported its own reference): `async for m in tracked_messages(query(...), user_id=..., conversation_id=...)`. Follow `surfaces[].usage_baseline_source`: a session already seen in-process uses its cached baseline for per-turn usage and reported cost, even with `resumed=True`. Across pods/restarts, store `usage_snapshot(result_message)` per session and pass it back as `usage_baseline=`; follow the app-store snapshot lifecycle in `node.md`, section 4 (session slot before read, `try/finally` cleanup unless a fresh snapshot was durably saved, crash-recovery cleanup). Without either baseline, the resumed fallback uses per-turn main-loop usage and subagent messages, ignores cumulative SDK cost and uses only registered prices; it can undercount subagent usage. `tracked_query` detects resume/continue itself; for `tracked_messages`, pass `resumed=bool(options.resume or options.continue_conversation)`. Call `query()` inside the `ai_interaction` / `ai_task`, or in-process MCP tools and hooks are counted outside it; a loop the app starts without awaiting: section 4. A turn that ends without a `ResultMessage` (it raised, was cancelled, or the CLI exited) keeps the calls and usage its assistant messages showed |
| OpenAI Agents SDK | `await tracked_run(agent, input, tracking={"user_id": ..., "feature": ...})` from `rudderstack.ai.openai_agents` (`tracked_run_sync`, `tracked_run_streamed` for `Runner.run_sync` / `run_streamed`); keep Agents SDK tracing on (the default): agents used as tools and `tool_breakdown`'s `mcp_server` for an agent's MCP tools come from its trace spans |
| LiteLLM SDK | `instrument_litellm()` once at startup, from `rudderstack.ai.litellm` |
| Anything else | inside the interaction: `interaction.record_call(provider=..., model=..., input_tokens=..., output_tokens=..., response_id=...)` |

Code that checks `isinstance(client, OpenAI)` / `Anthropic`: pass `rudderstack.ai.unwrap(client)` there.

Bedrock `invoke_model` with an Anthropic model: report the call from the response body. `model` is the `modelId` sent (an inference-profile ID such as `us.anthropic.claude-...` prices once its prefix is stripped); leave `requested_model` unset, or every call reports a routed model.

```python
import json

res = bedrock.invoke_model(modelId=model_id, body=json.dumps(request))
body = json.loads(res["body"].read())
u = body.get("usage") or {}
cached, written = u.get("cache_read_input_tokens", 0), u.get("cache_creation_input_tokens", 0)
interaction.record_call(  # the ai_interaction / ai_task interaction, or rudderstack.ai.current_interaction()
    provider="aws.bedrock",
    model=model_id,
    input_tokens=u.get("input_tokens", 0) + cached + written,  # includes cache reads and writes
    output_tokens=u.get("output_tokens", 0),
    cached_input_tokens=cached,
    cache_write_tokens=written,
    response_id=body.get("id"),
    finish_reason=body.get("stop_reason"),
)
```

Per-call metadata: `wrap_openai(client, call_purpose="summarize", fallback_used=False, byok=True)` (other provider wrappers accept these too), or the same fields on `interaction.record_call(...)`. Wrappers measure `latency_ms` and streamed `time_to_first_token_ms`; manual calls pass `started_ns`, `ended_ns`, `first_token_ns` (wall-clock nanoseconds). Unknown boundaries stay absent.

## 4. Chat surface: one `ai_interaction` per user turn

Identity from browser cookies: `app.add_middleware(AIContextMiddleware)` (FastAPI / Starlette), `"rudderstack.ai.middleware.DjangoAIContextMiddleware"` in `MIDDLEWARE`, or `init_flask(app)` after `configure()`; all from `rudderstack.ai.middleware`. Without middleware pass `request=request` or `cookies=...` to `ai_interaction`.

```python
import uuid

from rudderstack.ai import ai_interaction


def _client_interaction_id(value: str | None) -> str | None:
    try:
        return str(uuid.UUID(value)) if value else None
    except ValueError:
        return None


@app.post("/chat")
def chat(body: ChatRequest, request: Request, user: User = Depends(current_user)):
    with ai_interaction(
        user_id=user.id,
        conversation_id=body.conversation_id,
        interaction_id=_client_interaction_id(request.headers.get("x-interaction-id")),
        feature="support_bot",
        surface="web",  # the surface's channel from the plan
        input_method="text",
        prompt_text=body.message,  # sent only when capture_content is on
    ) as interaction:
        reply = client.chat.completions.create(model=MODEL, messages=messages)
    return {"answer": reply.choices[0].message.content, "interaction_id": interaction.id}  # always the ID used
```

- `interaction_id_source: app`: mint or read the app's per-answer ID before `ai_interaction` (move it up if it is minted after the model call) and pass it as `interaction_id`.
- An agent loop the route starts without awaiting (`asyncio.create_task`, a thread, often with `query()` built in a factory): open the interaction inside the started coroutine, around the factory call and the loop, so the model calls of both land in the turn. Mint the ID in the route so it can return it at once; the task copies the request's context:

  ```python
  async def _agent_turn(interaction_id: str, params) -> None:
      async with ai_interaction(user_id=user.id, conversation_id=params.conversation_id,
                                interaction_id=interaction_id, feature="support_bot", surface="web"):
          q = build_agent_query(params)  # the factory runs inside the interaction
          await run_agent_loop(q)  # the answer ends when the loop does; an exception fails it

  interaction_id = str(uuid.uuid4())
  task = asyncio.create_task(_agent_turn(interaction_id, params))  # keep the app's existing task reference and error handling
  return JSONResponse({"interaction_id": interaction_id}, status_code=202)
  ```

  A thread pool: submit `propagate(_agent_turn_sync)` (section 6) with the same structure. Calls made after the interaction ends are reported as separate answers; a loop still open at `shutdown()`, or past `limits.interaction_ttl_ms` (1 hour by default), ends as `incomplete`.
- Exceptions propagate unchanged and fail the answer; keep the route's error handling, and have its error response carry `interaction.id` and the conversation ID once the interaction opened, so the browser can send its failure copy.
- `surface` (`web`, `mobile`, `slack`, `teams`, `email`, `chatgpt_app`, `claude_app`, `ide`, `api`, `other`) comes from the plan; `ai_context(surface=...)` sets it for a whole request.
- Attachments: `attachment_count=` and `attachment_types=[...]` (`image`, `audio`, `video`, `pdf`, `file`); never names or content.
- `trace_id` is sent only when set. Another tracing tool (`tracing.trace_id_source`): pass `trace_id=` or `interaction.set_trace_id(...)`. The SDK's OpenTelemetry span processor (`tracing` extra) takes it from the first span started inside the interaction only with `register_tracing(link_trace_id=True)` / `create_span_processor(link_trace_id=True)` from `rudderstack.ai.tracing`; it is off by default. A value the app sets always wins. Evaluate planned `surfaces[].extra_properties` on successful and failed turns and pass `interaction.end(extra_properties={...})` inside the block or stream at finalization, before the automatic end; preserve failure status and error type. SDK-owned names are ignored.
- `client_disconnected: true` comes from `AIContextMiddleware` (ASGI: FastAPI, Starlette) or a bound stream closed early. Django and Flask (WSGI) report no disconnect: only a bound streaming generator closed by the server sets it; pass `interaction.end(client_disconnected=True)` where the app detects it itself.
- Statuses need no code: the integrations report `paused` with `pause_reason` (`approval`, `human_input`, `deferred_tool`, `auth_required`, `other`), `incomplete` with `max_turns`, `max_budget_usd` or `length` (a last call cut off at the token limit, including Anthropic `stop_reason: max_tokens`), and `content_filter` as an error. A run the app pauses itself: `interaction.end(status="paused", pause_reason="approval")`.
- Async routes: `async with ai_interaction(...)` works the same.
- App-detected failures: without planned extras, an exception raised out of the block already sets the status (`asyncio.CancelledError`: `cancelled`) and the error type: the failed call's own when a wrapped call failed with it, else `app_error` for an error of the app's own code with no provider signal (no HTTP status, provider error code or provider SDK error class). When the app catches its own failure and carries on (stop button, empty stream, its own deadline, a lost lease), end the answer there, inside the block: `interaction.end(status="cancelled")`, or `interaction.end(status="error", error_type="empty_response")` (`timeout`, `incomplete` likewise). App-only error codes go in `extra_properties`. Later ends are no-ops.
- Tracing side effects: `register_tracing()` / `create_span_processor()` also export AI spans as `ai_otel_span` events and add identity, conversation and interaction ID attributes to AI spans, which every other exporter on that provider (Langfuse, ...) then receives. When another tool owns tracing, register neither: pass `trace_id=format(trace.get_current_span().get_span_context().trace_id, "032x")` (from `opentelemetry`).

Streaming responses keep the interaction open until the stream ends:

```python
from openai import AsyncOpenAI
from rudderstack.ai.openai import wrap_openai

async_client = wrap_openai(AsyncOpenAI())
with ai_interaction(user_id=user.id, conversation_id=body.chat_id) as interaction:
    async def tokens():
        stream = await async_client.chat.completions.create(model=MODEL, messages=messages, stream=True)
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    body_stream = interaction.bind(tokens())
return StreamingResponse(body_stream, headers={"x-interaction-id": interaction.id})
```

- One-shot: `ai_interaction(one_shot=True, input_method="button", feature=feature)` defaults `conversation_id` to the interaction ID when no explicit or context conversation ID exists; return that ID for copies and actions.
- Agent release / experiment: pass `agent_version` and `variant` to `ai_context`, interactions, tasks, actions or scores.
- Refusal: `interaction.end(status="blocked", block_reason="policy")` (`guardrail`, `unsupported`, `skipped`, `other` too), without `error_type`. OpenAI Agents SDK tripwire failures still report `guardrail_trip`; context overflow is `context_limit`.
- Confidence / compaction: `interaction.set_confidence("high")` (`low`, `medium`, `high`), `interaction.record_compaction()`; standard fields, not extra properties. Declared tool events carry observed `mcp_server` and `result_size_bytes`; report `error=True, error_type="denied"` on a tool result for `tool_status: denied`.

## 5. Feedback and other actions (server copy)

The server copy of each action in `surfaces[].feedback`. By default the browser sends its own copy of feedback too (`references/client-events.md`); dashboards use the client row per `interaction_id` and fall back to this one.

```python
from rudderstack.ai import track_action

track_action(
    "feedback_given",  # feedback_retracted | copied_response | shared | reported | regenerated | accepted | rejected | edited | clicked_through
    interaction_id=body.interaction_id,
    conversation_id=body.conversation_id,
    user_id=user.id,
    action_details={"feedback_type": "thumbs", "feedback_value": 1 if body.helpful else -1},
    surface="web",
)
```

When the plan opts the server copy out (`client_events.opt_out: [server_feedback]`), keep the call and set `configure(server_feedback=False)` once.

App-enforced limits: `rudderstack.ai.track_limit_reached("credits", feature="support_bot", user_id=user.id)`; provider rate limits remain answer errors. Preset feedback choices go in `action_details["feedback_reasons"]`, scope in `action_details["feedback_scope"]` (`interaction`, `conversation`, `feature`).

## 6. Background surface: one `ai_task` per run

```python
from rudderstack.ai import ai_task


def run_digest(job: Job) -> None:
    with ai_task(
        "nightly-digest",  # task_name
        trigger_source="schedule",
        account_id=job.workspace_id,  # account_id_source
        on_behalf_of=job.requested_by,  # on_behalf_of_source
        conversation_id=f"nightly-digest:{job.workspace_id}",
        feature="digest",
    ) as task:
        summary = summarise(job)  # wrapped clients and the LangChain handler report into the task
        task.set_outcome("resolved")
```

Planned `child_tasks` (a run that fans out per item, here through a thread pool):

```python
import rudderstack.ai
from rudderstack.ai import ai_task


def send_digest(workspace: Workspace) -> None:
    with ai_task(
        "workspace-digest",  # child task_name
        account_id=workspace.id,
        on_behalf_of=workspace.owner_id,
        conversation_id=f"nightly-digest:{workspace.id}",
        feature="digest",
    ):
        ...  # model calls for this item


def main() -> None:
    with ai_task("nightly-digest", trigger_source="schedule", conversation_id=f"nightly-digest:{run_date}", feature="digest"):
        with ThreadPoolExecutor() as pool:
            list(pool.map(rudderstack.ai.propagate(send_digest), workspaces))
```

- Pass identity fields as `ai_task` arguments; `ai_context(account_id=...)` around the task is equivalent and useful only when several tasks share them.
- No `user_id`: the actor is the system (`anonymousId: ai_system`). When the plan has `anonymous_id_source` (multi-tenant jobs), pass `anonymous_id=` with it.
- A child task chains to the running task: `parent_interaction_id` is set and `trigger_source` defaults to `agent`. The parent reports only calls made outside its children, often none (zero tokens, no model): per-run totals come from summing the tree by `parent_interaction_id`.
- Works as `with`, `async with` or a decorator (`@ai_task("nightly-digest")`).
- A run started by an MCP Events update: `trigger_source="mcp_event"` and `trigger_event_id=` the update's `event_id`.
- A non-chained `ai_task` flushes on exit, so a cron script or Lambda can exit; keep the app's own `flush()` call. A long-lived worker: `flush=False` and flush at shutdown, so a slow data plane never stalls the loop.
- Thread pools: `executor.submit(rudderstack.ai.propagate(fn), ...)`; `ThreadPoolExecutor` and `run_in_executor` do not copy context (`asyncio.to_thread` does).

Repeated approvals, with the app's own run store (configure each worker with the same sampling rates):

```python
with ai_task("refund-approval", trigger_source="queue", resume=db.load(job_id)) as task:
    answer = client.messages.create(**params)
    if needs_approval:
        db.save(job_id, task.pause(reason="approval"))  # JSON snapshot
```

In process: `task.pause(reason="approval")`, then `task.resume()`, repeated as needed. Each pause emits segment totals; a normal block exit leaves it paused. JSON restore keeps IDs and identity, sends no new prompt or task-started event; the final answer adds `pause_count` and `total_paused_ms`. Paused runs survive TTL and shutdown.

A paused run keeps its `limits.max_open_interactions` slot until it ends; resuming it in process, or restoring its snapshot in the process that paused it, always succeeds, while a snapshot from another process goes through normal admission. End abandoned waits (e.g. on approval timeout) rather than leaving them paused.

## 7. Flush

| Process | Do |
|---|---|
| Web app, long-lived worker | `rudderstack.ai.shutdown()` in the existing shutdown path (SIGTERM handler, FastAPI lifespan exit: `await rudderstack.ai.ashutdown()`), before the app's own client flush, which stays |
| Script, cron, Lambda | `rudderstack.ai.flush()` in a `finally` before exit (a top-level `ai_task` already does it, within 2 s: `flush={"timeout": seconds}`); inside an event loop `await rudderstack.ai.aflush()` |

`shutdown()` ends open interactions as `incomplete`, then flushes. Both share one deadline for classifications and every client (10 s, or `timeout=`), never raise, never close the client, and return `False` when time ran out (`flush_timeout`). `configure(flush_on_exit=...)` (on by default) also flushes for up to 2 s at interpreter exit; it installs no signal handler. Apps that register the tracing span processor also call `force_flush()` on it (or on the `register_tracing()` handle) at shutdown.

From 0.7.0, `flush()` and `shutdown()` drain the app's own client too, so its `flush()` afterwards has nothing left to fail on: when the client's `flush()` raises, they return `False` and pass that first error, unchanged, to `on_error` with `info["kind"] == "flush_failed"`. A timeout does not hide it (both `flush_timeout` and `flush_failed` are reported), and an error the client raises after the deadline is still reported once. If the app logs or alerts on its client's flush errors, move that into `configure(on_error=...)` for `flush_failed` (called at most once per kind per minute) instead of around its own `client.flush()`.

## 8. Declared tool events, classifier, scores, prices

```python
rudderstack.ai.configure(
    event_rules={
        "tools": {
            "create_ticket": rudderstack.ai.ToolRule(
                event="ticket_created",
                properties=lambda args, result: {"priority": (args or {}).get("priority")},
                when=lambda args, result: isinstance(result, dict) and result.get("created") is True,
            ),
        }
    },
    classifier={
        "client": anthropic.Anthropic(),  # the app's own client and key
        "model": "claude-haiku-4-5",
        "intents": ["refund_request", "order_status", "product_question"],  # without "other"
        # default outcomes: resolved, partial, unresolved, escalated, unclear
    },
    evaluator=judge,  # spec.config.scores.evaluator: fn(EvaluationTurn) -> score | [score] | None, after each successful answer, 5 s timeout
    prices={"gpt-4.1-mini": {"input_per_mtok": 0.4, "output_per_mtok": 1.6, "cached_input_per_mtok": 0.1}},
)
```

Only the keys the plan enables; `classifier` only with `labels_set_by: classifier`. With `labels_set_by: app`, call `interaction.set_intent(label)` / `interaction.set_outcome(label)` inside the interaction with the app's own category or outcome, mapped to the plan's lists. Event names starting with `ai_` or `mcp_` are reserved. Price options the plan may list, through `rudderstack.ai.register_price(model, ...)`: `tier_multipliers={"batch": 0.5, "flex": 0.5, "fast": 2}`, `long_context={"threshold_tokens": 200_000, "input_per_mtok": ..., "output_per_mtok": ...}`, `server_tool_per_call={"web_search": 0.01}`, `cache_write_per_mtok=` (cache writes; without it they are priced at `input_per_mtok`), `cache_write_1h_per_mtok=`. Service tier, 1-hour cache writes and hosted tool calls are read from responses automatically. Gemini API calls report provider `gcp.gemini`, Vertex AI calls `gcp.vertex_ai`, priced separately: register each provider the app calls with `provider=` (`google` / `google.vertex` are accepted aliases).

A score computed elsewhere (a human review, an offline judge):

```python
from rudderstack.ai import track_score

track_score(interaction_id=iid, conversation_id=cid, evaluation_name="groundedness", score_value=0.82, evaluator="model")
```

`explanation=` is content: sent only with `capture_content`.

## 9. Switches (`spec.switches`)

Read both through the app's config library when it has one; env names from the plan.

```python
class _Off:  # sends nothing
    def track(self, *args, **kwargs):
        pass


ai_events_on = os.environ.get("AI_EVENTS_ENABLED", "true").lower() != "false"  # ai_events_env, default on
if ai_events_on:
    rudderstack.ai.configure(analytics=rudder_client, capture_content=False)  # plus the plan's options
    wrap_mcp_server(server, analytics=rudder_client, identify=identify)  # also gate register_tracing()
else:
    rudderstack.ai.configure(analytics=_Off())

# legacy_events_env, default on: the old call, unchanged
if os.environ.get("AI_EVENTS_LEGACY_EVENT", "true").lower() != "false":
    rudder_client.track(user_id=user.id, event="chatTurnCompleted", properties={...})
```

`configure()` changes only the arguments passed, so a reloadable config calls it again on change (`classifier=None`, `evaluator=None` when turning off). Wrapped clients and `ai_interaction` stay in place either way. MCP wrappers and the SDK's tracing follow the switch only on restart: a wrapper keeps the client it was given, so after an on-to-off reload `mcp_*` events stop only once the process restarts; say so in the plan's switch-off and rollback text.

`configure()` does not reach the browser: expose `ai_events_on` to the page the way the app exposes its other config, and gate `trackAi` on it (`client-events.md`, "Code").

## 10. MCP server: `wrap_mcp_server`

Needs the `mcp` extra. One call per server, before serving; an app with several MCP endpoints wraps each, with a distinct server `name`, and an `identify` that reads what that endpoint's auth provides. Supported servers:

| `mcp` | Server |
|---|---|
| 2.x | `MCPServer` from `mcp.server.mcpserver`, low-level `Server` from `mcp.server.lowlevel` |
| 1.x (`>=1.30.0`) | `FastMCP` from `mcp.server.fastmcp`, the 1.x low-level `Server` |

The line is detected from the server object. The standalone `fastmcp` package is not supported, and the wrap may not reject it: such a server stays `blocked` in the plan. Protocol 2026-07-28 (stateless) is served on 2.x only; 1.x serves up to 2025-11-25.

```python
from rudderstack.ai.mcp import wrap_mcp_server


def identify(auth):  # verified AccessToken, or None over stdio / without auth
    return {"user_id": auth.subject, "account_id": workspace_of(auth)} if auth else {}


wrap_mcp_server(
    server,
    analytics=rudder_client,
    identify=identify,
    request_context=False,  # off by default when omitted
    # request_context={"intents": ["debug_delivery", "build_audience"]},  # only when the plan enables it; without other
    # event_rules={"tools": {"create_audience": "audience_created"}},
    # capability_requests={"capabilities": ["bulk_export"]},
)
server.run("stdio")
rudder_client.flush()  # after run() returns; HTTP apps flush in the lifespan shutdown
```

`request_context` is off when omitted; `request_context=True` or an options dict enables it. When off, no `request_context` is added to `tools/list`, and a client-sent `request_context` passes to the tool untouched. When enabled, it is added to every tool's input schema and stripped before the tool runs (a tool that declares its own argument keeps it), recording `intent` (from the list, plus `other`) and `user_sentiment`.

`identify` defaults to the token's `subject`, `client_id` and `scopes`; if it raises, the request goes out as `ai_system`. State (`mcp_client_seen` window, call counters, retry hashes, pending `input_required` items) is in memory per server name, per process: servers wrapped under one name share it, so give each distinct server a unique name; each replica reports its own `mcp_client_seen`. `call_reason` is sent only with request context enabled and `capture_content`; `capability_detail` needs only `capability_requests` and `capture_content`, so it can be sent with request context off. MCP Events helpers (`mcp_events=True`, `track_mcp_event_subscription`, `wrap_mcp_event_sender`) only when the plan turns them on: experimental. A delivery passed to the wrapped sender without `subscription_id` or `event_id` is dropped (the sender still runs) with one warning per process; one without `event_name` is sent as `unknown`.

- A declared tool event follows its `mcp_tool_called` with `tool_status` `success` or `error`, also when the call failed argument validation; analyses that count only completed actions filter on `tool_status: success`.
- On 2026-07-28, an elicited call's `input_required` leg sends no `mcp_tool_called`; the retry that completes it does, keeping the leg's `call_index`.

An agent on the OpenAI Agents SDK passes its `interaction_id` to MCP servers with `tool_meta_resolver=rudderstack_mcp_tool_meta()` (from `rudderstack.ai.openai_agents`) on `MCPServerStdio` / `MCPServerStreamableHttp` / `MCPServerSse`, so `mcp_tool_called` joins the answer that made it. It also sends the interaction's `trace_id` when it has one, and the W3C `traceparent` only under a `link_trace_id=True` span processor; without a `trace_id`, neither side has one.

## 11. Tests

Per surface, a server-side test that drives the entry point with the app's existing model mock and asserts the captured events through a stub client:

```python
import rudderstack.ai


class StubClient:
    def __init__(self):
        self.events = []

    def track(self, **kwargs):
        self.events.append(kwargs)


def test_chat_sends_one_answer():
    stub = StubClient()
    # App test hook: replace its factory before startup configures switches and SDK.
    client = start_test_app(analytics_factory=lambda: stub)
    client.post("/chat", json={"message": "hi", "conversation_id": "c1"})
    rudderstack.ai.flush()
    answers = [e for e in stub.events if e["event"] == "ai_response_received"]
    assert len(answers) == 1
    assert answers[0]["properties"]["conversation_id"] == "c1"
```

## Troubleshooting

Logs: `RUDDERSTACK_AI_DEBUG=1` logs everything the SDK drops or ignores (to the app's logging handlers, else stderr); or `logging.getLogger("rudderstack.ai").setLevel(logging.DEBUG)`.

| Symptom | Fix |
|---|---|
| Warning "no RudderStack client" | `configure(analytics=...)` did not run before the first event |
| Every model call is its own answer | calls outside `ai_interaction`, in a thread pool without `propagate`, a stream without `bind()`, or a LangChain handler on a model |
| Events missing in a script | `flush()` before exit |
| No `trace_id` | the app passed none and the span processor was registered without `link_trace_id=True` |
| No `mcp_server` in an OpenAI Agents `tool_breakdown` | Agents SDK tracing is off (`tracing_disabled=True`, `OPENAI_AGENTS_DISABLE_TRACING`) |
| `response_text` / breakdown entries missing on a large answer | the event was over 30,000 bytes of properties: captured text is dropped first, then `tool_breakdown` and `usage_breakdown` entries from the end; a declared tool event loses its `properties()` output |
