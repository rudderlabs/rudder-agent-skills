# Verification kit

Plan values below (surfaces, `capture_content`, `switches`, legacy events, event rules, MCP servers, `prices`, `unpriced_models`) come from the fenced `yaml` block under `## Config` in `ai-events.md`.

Pre-deploy checks run locally, without provider keys and without sending anything to RudderStack; sections 7 and 9 are read-only warehouse comparisons after deploy. Work in a scratch directory outside the repo (for example `$TMPDIR/ai-events-verify/`), never in the user's source tree.

The checker, the recorders and both schemas ship with the SDKs (`@rudderstack/ai` / `rudderstack-ai` 0.9.0 or later, `ai-sdk-go` v0.5.1 or later); 0.10.0 checkers accept 0.3.0 and 0.4.0 captures. For an app on an older non-.NET SDK, run the latest checker from scratch and import `Recorder` from that scratch install in tests. .NET `RudderStack.AI` 0.18.0 ships a Track-only recorder and no checker CLI (section 1). This skill ships only `scripts/mock_server.py`, the mock data plane and model server for option B (Python 3, standard library only; run in place from this loaded skill's directory, do not copy it). Run the documented commands directly (`python3`, `dotnet run`, `npm`, `uv`, `go run`, `curl`), not generated wrapper shell scripts.

## 1. Checker

Three equivalent commands: the same flags, the same output lines, the same exit codes (0 pass, 1 a check failed, 2 bad usage or an unreadable file). The released checkers accept 0.3.0 and 0.4.0 captures except .NET (below); v0.4 events must carry 0.4.0 fields only when the plan pins a v0.4 SDK. Each validates against the spec schema and the browser-event schema it ships, so no schema download is needed. Use the one matching the app's runtime, at the plan's SDK version or latest from scratch for an older SDK.

| Runtime | Check | What changes |
|---|---|---|
| Node.js 24+ | `npx -y @rudderstack/ai@<VERSION> check events.jsonl [flags]` | `npx -y @rudderstack/ai@<VERSION> what-changes before.jsonl events.jsonl` |
| Python 3.12+ | `uv run --no-project -p 3.12 --with "rudderstack-ai[check]==<VERSION>" python -m rudderstack.ai.check events.jsonl [flags]` | the same with `python -m rudderstack.ai.check what-changes before.jsonl events.jsonl` |
| Go | `go run github.com/rudderlabs/ai-sdk-go/cmd/aicheck@v0.4.0 events.jsonl [flags]` | `go run github.com/rudderlabs/ai-sdk-go/cmd/aicheck@v0.4.0 what-changes before.jsonl events.jsonl` |

Deno and browser-only repos use any available checker above at an exact published version; record it in the report and keep checker dependencies outside the browser repo. Deno recorder tests run under the repo's own `deno test`.

For .NET, no released checker accepts `context.wrapperLibrary.name: ai-sdk-dotnet` (Node.js 0.8.0 / 0.17.0 and Go aicheck included), and .NET ships none. Do not try several checker versions. Inspect captures against section 6's structural checks: counts, joins, identity, content, statuses, switches, MCP and planned fields, including wrapper `ai-sdk-dotnet`, `version: 0.18.0` and `specVersion: 0.4.0`. Report schema as `NOT VERIFIED` for the unsupported wrapper and overall verification as `INCOMPLETE` when structural checks pass; do not strip fields, rename the wrapper or claim schema PASS.

Run them from the scratch directory (inside a repo, `devEngines` can make `npx` fail with `EBADDEVENGINES`). `--help` lists every flag. The browser-event schema is `spec/ai-client-events-v0.2.schema.json` in the npm package, `rudderstack/ai/check/ai-client-events-v0.2.schema.json` in the Python wheel and `cmd/aicheck/schemas/` in the Go module; `--spec` / `--client-schema` override them only for a newer draft.

## 2. Capture events

Choose one and record it in the report:

| App has | Use |
|---|---|
| A test runner that can call its routes or job functions (supertest, `TestClient`, Django test client, pytest, `go test`, .NET `dotnet test`) | A, as a new test or a harness |
| No in-process route/job tests, using non-streaming OpenAI Chat Completions or Anthropic Messages | B |
| Responses, streaming or another provider | A with suitable provider fixtures |
| A RudderStack development source | C, after A or B passes |

Drive, per planned surface (skip what the app does not have):

- chat: one turn, a second turn in the same conversation, one feedback action, and with `interaction_id_source: client` one turn with an invalid `x-interaction-id`;
- an app-detected failure: one turn or run the app catches itself and returns normally from (empty stream, deadline, lost lease, a job runner that swallows errors). Note its interaction ID for `--failed-interaction`. Its response carries the conversation and interaction IDs, so the browser sends its failure copy; a failure whose response never reaches the browser (a dropped connection) leaves a server answer with no browser copy, so drive that one only in a capture checked without `--expect-joins`;
- Claude Agent SDK resume: drive a new session, save its usage snapshot, then resume it; with `usage_baseline_source.mode: persist`, resume in a fresh process using the stored baseline and assert per-turn cost, not session totals. With `resumed_no_cost`, or `memory` after restart, resume in a fresh process without a stored baseline and assert per-turn fallback with no cost without registered prices. Also resume in the same process: a cached baseline can supply per-turn reported cost in either mode;
- background: one full run;
- client: the planned browser events, driven with the interaction ID the server returned (below);
- event rules: one turn that calls each ruled tool; scores: one `trackScore` / `track_score` or an evaluator run;
- MCP servers: section D;
- switches: the same traffic again with `spec.switches.ai_events_env` off (`before.jsonl`), and once with `legacy_events_env` off. Set them for that command only. The AI switch is required (instrument adds it): no `ai_events_env`, or one that does not stop the AI events, is a FAIL that goes back to `rudder-ai-events-instrument`. Only to check an older instrumentation that predates the switch, take `before.jsonl` with the app's `configure()` given a no-op client (Node.js `{ track() {} }`, Python an object whose `track` does nothing, Go a client whose `Enqueue` returns `nil`) while its legacy calls still reach the recorder or mock, and note the substitute in the report.

For a chat-response switch, test unknown-state sending separately: panel/actions and both copies of a turn started while unknown are allowed, even when its response reveals `false`. Finish that turn (including rendered answer copies), confirm the browser knows `false`, and drain pending events before starting the switch-off capture (`before.jsonl`) for `--no-ai-events`. Drive new turns and panel/actions without reloading away the known switch state; none may send browser AI events.

Browser-only plans drive the backend named in `server_dependency`, combine its server capture with the browser capture, and check IDs and `client_events.switch_source`. Toggle the backend AI switch and observe the supplied value stop browser copies on subsequent turns, using the capture boundary above; toggle any local legacy switch separately. No local `ai_events_env` or server tests are required in that repo.

For a planned Claude Agent SDK upgrade, supplement the offline captures with a real-API smoke through a request-logging proxy using the app's approved development credential mechanism. If credentials or network are unavailable, report the upgrade smoke as not verified and keep the shipping check incomplete. Inspect a new session and a resumed turn for extra title calls, no-visible-output nudges, thinking defaults, new tools and system messages; reconcile actual requests, visible output, tokens and cost with captured events. Follow setup's Install preflight checklist; do not copy provider keys or raw request/response content into the report.

### A. Stub client

Make the recorder the app's own RudderStack client before the app wires it: replace the client where the app builds it (its factory, module or dependency injection; in tests, the existing mock or override for that client), so the app's `configure()`, its switches and its legacy calls all go through the recorder. Calling `configure()` with a recorder after the app starts would replace the AI switch's no-op client and miss legacy calls. Drive the surfaces, then flush. The recorders write each message as it arrives, so a crash still leaves a capture. The model still needs a stand-in: the app's existing test doubles, or the mock model in option B through the provider's base URL variable.

If the test runner's global setup requires Docker or a database, use a config that skips it for the capture run.

The recorders ship with SDKs 0.9.0 / v0.5.1 or later; for an older app SDK, install the latest SDK in scratch and import its recorder in the test harness:

- Node.js: `import { Recorder } from '@rudderstack/ai/testing'`; `new Recorder('<scratch>/events.jsonl')` where the app builds its `new Analytics(...)`; `await flush()` at the end.
- Python: `from rudderstack.ai.testing import Recorder`; `Recorder("<scratch>/events.jsonl")` where the app builds its `rudderstack.analytics` client (same method signatures and `(success, message)` results); run the harness with the app's environment (`uv --directory <repo> run python <scratch>/harness.py`); `rudderstack.ai.flush()` at the end.
- .NET: `using RudderStack.AI.Testing;` then `new Recorder("<scratch>/events.jsonl")` where the app builds its `IRudderAnalyticsClient`, before `RudderStackAI.Configure` and switches run; `await RudderStackAI.FlushAsync()` at the end. `Tracks` exposes the recorded JSON objects. It records only `Track`; `Identify`, `Group`, `Alias`, `Page` and `Screen` throw `NotSupportedException`. Use option B when the app invokes these too.
- Go: `rec, err := ruddertest.NewRecorder("<scratch>/events.jsonl")` from `github.com/rudderlabs/ai-sdk-go/ruddertest`, in place of `analytics.NewWithConfig(...)` (MCP: the wrapper's `Analytics` option); `rudderstackai.Flush(ctx)` and `rec.Close()` at the end.

Node.js, Python and Go recorders record every `track`, `identify`, `page`, `screen`, `group` and `alias` call as one JSON line, appends to an existing capture and creates it at start, so a run that sends nothing still leaves a file. The checkers read the Node.js, Python (`user_id` / `anonymous_id`) and data plane message shapes.

### B. Mock data plane and mock model (no code changes)

Supports only non-streaming OpenAI Chat Completions (`/v1/chat/completions`) and Anthropic Messages (`/v1/messages`). Responses, streams and other providers use A with suitable fixtures. Runs the app with its real RudderStack client and supported provider SDK pointed at localhost.

1. Start it in the background (Python 3, standard library only): `python3 <skill dir>/scripts/mock_server.py <port> <scratch>/events.jsonl`, resolving `<skill dir>` from this loaded skill. Use port 8787 for the URLs below.
2. Run the app from its usual working directory (static files and relative paths depend on it), with variables set for that command only, never in `.env`. Without a `cd`, use the package manager's directory flag: `env NAME=value ... npm --prefix <repo> start`, `env NAME=value ... uv --directory <repo> run python -m <module>`, `env NAME=value ... go -C <repo> run ./cmd/<app>`, `env NAME=value ... dotnet run --project <repo>/<project>.csproj --no-launch-profile` (.NET: preserve the app's working directory). Variables:
   - the plan's data plane URL variable: `http://127.0.0.1:8787`; its write key variable: `local-test`
   - OpenAI: `OPENAI_BASE_URL=http://127.0.0.1:8787/v1`, `OPENAI_API_KEY=test`; Anthropic: `ANTHROPIC_BASE_URL=http://127.0.0.1:8787`, `ANTHROPIC_API_KEY=test`
   - `RUDDERSTACK_AI_DEBUG=1` to log anything the SDK drops; Python: `PYTHONUNBUFFERED=1` so output survives a background run
   - .NET: `new RudderClient(writeKey, new RudderConfig(dataPlaneUrl))` uses the plan's URL/key variables. Point the data plane at `http://127.0.0.1:8787`. The OpenAI C# client does not automatically read `OPENAI_BASE_URL`: the app must put the mock URL in `new OpenAIClientOptions { Endpoint = new Uri("http://127.0.0.1:8787/v1") }.AddRudderStack()` (or configure the plain provider underneath `UseRudderStack`). Use `new ApiKeyCredential("test")` in the harness. If the app has no endpoint override, use a scratch test harness rather than assuming environment variables redirect it.
3. Drive it:
   - Server: send requests with a user, an interaction ID and browser cookies. The SDK reads cookies only in the JavaScript SDK's encoding (URL-encoded JSON or `RS_ENC_v3_`), for example:
     `curl -s -X POST http://localhost:<port>/api/chat -H 'content-type: application/json' -H 'x-interaction-id: 3b9e5d0a-7c2f-4e18-9a6b-2c4d6e8f0a1b' -H 'cookie: rl_anonymous_id=%22anon-123%22; rl_session=%7B%22id%22%3A1760500000000%2C%22expiresAt%22%3A4102444800000%7D' -d '{"message":"Where is my order?"}'`
   - Script or cron job: run it to completion; a top-level task flushes before exit.
   - .NET: `await RudderStackAI.FlushAsync()` before a script returns; on shutdown, `await RudderStackAI.ShutdownAsync()` after requests drain and before disposing the app's RudderAnalytics client. Require a `true` result. Do not rely on process exit or an early `ApplicationStopping` callback.
4. Stop a server gracefully so its shutdown flush runs: `kill -TERM <pid>` (find it with `lsof -ti tcp:<port> -sTCP:LISTEN`), then wait a few seconds; the RudderStack clients send in batches.

To exercise an OpenAI event rule, send a prompt containing `call:<tool name>` (for example `call:create_ticket`): the mock answers with that tool call when the request lists the tool. Streaming routes, multi-step tool loops and other providers need the app's own test doubles (option A).

### C. Live Events (end to end)

Point the app at a development source in the user's RudderStack workspace, send the same requests, and watch them arrive in that source's Live Events view. A RudderStack MCP server or workflow skill, if the user has one installed, can read the same events. Never a production source.

### D. MCP servers

Capture with A (the recorder as the wrapper's `analytics`) or B (the server's real RudderStack client pointed at the mock). Drive the server with a real MCP client, over the transport and session mode it runs in production (`mcp.servers[].transport`, `session_mode`; stateless included): an in-process test transport hides what a real client sends. Use the client SDK the repo already has, from the scratch directory:

```ts
// Node.js, @modelcontextprotocol/sdk client; stdio shown, StreamableHTTPClientTransport for HTTP servers
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js';

const client = new Client({ name: 'ai-events-verify', version: '0.0.0' });
await client.connect(new StdioClientTransport({ command: 'node', args: ['<repo>/dist/mcp/server.js'], env: { ...process.env } }));
const requestContextEnabled = false; // plan mcp.servers[].request_context.enabled
const { tools } = await client.listTools(); // injected request_context must appear only when enabled
await client.callTool({
  name: tools[0].name,
  arguments: { /* valid arguments */
    ...(requestContextEnabled ? { request_context: { intent: 'other', user_sentiment: 'neutral' } } : {}),
  },
  _meta: { 'com.rudderstack/interaction_id': '3b9e5d0a-7c2f-4e18-9a6b-2c4d6e8f0a1b' }, // joins a captured answer
});
await client.callTool({ name: tools[0].name, arguments: {} }); // invalid arguments: error, invalid_arguments names only
await client.close();
```

Check each listed schema against the plan: injected `request_context` only when enabled; a tool that declares its own argument keeps it in either mode. With request context off, also send a tool-supported `request_context` value and assert the tool receives it untouched, with no SDK-derived `intent` or `user_sentiment`.

Python servers: the same with `mcp.ClientSession` over `stdio_client` / `streamablehttp_client`, passing `meta=` on `call_tool`. .NET servers: either client against `dotnet <built server.dll>` for stdio or the mapped HTTP endpoint; capture through the configured `RudderStack.AI.Testing.Recorder` or real `RudderClient`. Enable `McpRequestContextOptions.Enabled` only when planned; when it is off, `tools/list` must not be required to expose injected `request_context`. `FeedbackRequests` uses `submit_feedback`; drive that tool when planned, while deprecated `CapabilityRequests` uses `request_capability` (never both). Go servers (go-sdk or mcp-go): either client against the built binary or the HTTP endpoint. Drive: one `tools/list`, one valid call per planned declared tool event, one invalid call, a second client name if the plan expects several, and (when planned) a `request_capability` call, a resource read, a prompt get and an elicitation. Stop the server so it flushes.

.NET: inspect the official C# SDK's actual negotiated revision and production session mode; do not infer 2026-07-28 support from the other SDKs. Requests rejected before its message filters (auth/session/metadata or malformed JSON-RPC IDs) are a documented capture limit.

Protocol: 2026-07-28 needs a client and a server that speak it (Node.js `@modelcontextprotocol/server` 2.x, Python `mcp` 2.x, go-sdk v1.8, mcp-go v1.x); with Node.js `@modelcontextprotocol/sdk` 1.x or Python `mcp` 1.x on either side, only the handshake revisions (2025-06-18, 2025-11-25) can be checked. On 2026-07-28 each request carries its client in `_meta`, `mcp_client_seen` follows the first successful request, and there is no `mcp_session_id`. On a stateless endpoint (or a server built per request) with a handshake revision, check initialize `clientInfo` available to the instance, per-call `_meta` clientInfo and the planned resolver: `client_name` and `client_version` are absent only without a usable source (known limit `mcp_stateless_no_client`, reported, not failed). Without a session, `mcp_session_id` is absent. Report the `mcp client_name:` line either way.

### Browser events

Record what the page sends by replacing the SDK with a recorder before the page script runs (a browser test, or Node.js with stubbed `window`/`document` globals importing the page script):

```js
// Like the browser SDK: anonymousId on every event, userId after identify() until reset().
// Use the anonymous ID the curl turns send in their rl_anonymous_id cookie, so both sides share it.
const captured = [];
const anonymousId = 'anon-123';
let userId;
window.rudderanalytics = {
  identify: (id) => { userId = id; },
  reset: () => { userId = undefined; },
  getAnonymousId: () => anonymousId,
  getUserId: () => userId,
  track: (event, properties) => captured.push({ type: 'track', event, properties, anonymousId, ...(userId ? { userId } : {}) }),
};
// ...click through: open the assistant, send a message, copy, give feedback, open a card, close...
// then write captured as JSON lines and append them to events.jsonl
```

With generated tracking, stub the existing analytics transport beneath the generated client so catalog types and generated calls are exercised. Drive the page against the server that answers it (including a separate backend from `server_dependency`), so the browser's actions use the interaction ID the server returned. A stubbed `fetch` that invents IDs hides join bugs; use one only for pages with no server turn. In Node.js the page's `fetch` sends no browser cookies: wrap it to add the test `cookie` header so turns pass `--expect-session`, or check sessions on the curl turns only.

When client events go through an app helper such as `trackAi` and no page can be driven, record the app's reporter or unit test to JSONL and use the server's `interaction_id` as the join key; pass `--client-surface <feature>:<surface>` with `--expect-joins`.

## 3. Validate

```text
npx -y @rudderstack/ai@<VERSION> check events.jsonl \
  --feature support_bot --surface web --user-id demo_user_1 --expect-session --expect-joins \
  --feedback-endpoint web:feedback_given --expect-legacy chatTurnCompleted \
  --failed-interaction <id of the app-detected failure> \
  --mcp-server docs-server --mcp-intent docs-server:search_docs --mcp-intent docs-server:read_page
```

The Python and Go commands (section 1) take the same flags.

Pass only the flags that apply:

| Flag | When |
|---|---|
| `--capture-content` | the plan turns capture on |
| `--feature`, `--surface` | once per planned feature and channel |
| `--user-id`, `--expect-session` | the requests carried a user and cookies: prompts and answers carry that `userId` and a session; server feedback that carries a `userId` carries that one |
| `--mcp-user-id <id>` | the MCP client was driven as a known authenticated subject: every MCP event carries it as `userId`; no session is expected |
| `--mcp-anonymous` | the MCP server runs without auth (stdio): every MCP event carries no `userId` and `anonymousId: ai_system`. Not with `--mcp-user-id` |
| `--expect-joins` | the browser was driven with the server's IDs: every client/server gap, either way (a prompt, answer or feedback `ai_user_action` on one side only), and every interaction-scoped action (conversation / feature feedback is exempt), score, classification, per-call `ai_llm_response_received` or declared tool event with no captured answer, fails instead of being a note, and a capture with no server answer fails; background runs are exempt |
| `--client-surface [<feature>:]<surface>` | once per surface with a browser client: only its turns need client copies, so a server-only surface (API, mobile backend) in the same capture is not reported for missing ones. Prefix the feature when a server-only feature shares the channel (`support_bot:web` while `reports` on `web` has no browser client); a browser event with an interaction ID the server never sent stays checked |
| `--client-opt-out <copy>` | `client_prompt`, `client_response`, `client_feedback` or `server_feedback` listed in the plan's `client_events.opt_out`: that copy is not expected, and fails if sent. Pass one per opted-out copy so only approved omissions are exempt |
| `--feedback-endpoint [[<feature>:]<surface>:]<action_type>` | per `action_type` in the plan's `surfaces[].feedback`, prefixed with that surface's `feature` and `surface` values when the capture has several: each browser copy of it on those turns needs a server copy. An action type the server sends on one feature's turns on one surface is checked the same way there; others (`clicked_through`, browser-only `copied_response`) need no server copy. With both copies expected, each turn needs as many client as server copies of each action |
| `--failed-interaction <id>` | per app-detected failure driven: its server answer must report `error`, `timeout`, `cancelled` or `incomplete` with an `error_type`; do not pass refused interactions |
| `--expect-legacy <event>` | per planned legacy event; also names a legacy event that uses an `ai_*` name |
| `--mcp-server`, `--mcp-intent <server>:<intent>` | per planned server name, and per entry of that server's `request_context.intents` (only when enabled, without `other`), prefixed with its server name so one server's intents never pass on another; a bare `<intent>` is allowed on every server |
| `--no-ai-events` | the capture with `ai_events_env` off, started after the browser knows the switch is off and earlier turns/events have finished (section 2): no AI SDK event and no browser AI event (`source: client`, names from the client schema) may appear (pair it with `--expect-legacy`) |
| `--absent <event>` | the capture with `legacy_events_env` off: per legacy event; counts only legacy sends (no `context.wrapperLibrary`, not a browser AI copy), so an AI event with the same name does not fail it |

Server events without `context.wrapperLibrary` were not sent by the AI SDK: the checker skips them, counts them as legacy, and fails one that uses an AI event name unless `--expect-legacy` names it. An SDK-sent event with a customer name is checked as a declared tool event (`tool_name` and `tool_status` required); an SDK-sent `ai_*` or `mcp_*` name outside the spec fails as misspelled. The `run:` lines list each background answer; compare them with the plan's `task_name`, `trigger_source`, `conversation_id_source`, `account_id_source`, `on_behalf_of_source` and `child_tasks`. The `mcp call:` lines list each tool call, marked `joined` when its `interaction_id` matches a captured answer.

## 4. Cost check

List every model ID constant the app can send (grep the source and config; include each Bedrock geo-prefixed form it builds) and call the SDK's estimator after `configure()` with the plan's `prices`. No prices ship with the SDKs. For each ID in `unpriced_models` (known limit `prices_missing`), register a dummy price first (`inputPerMtok: 1, outputPerMtok: 1`), so the cost path is checked without real rates; never fail it for the missing rate. Node.js, from the app's environment:

```ts
import { estimateCost, registerPrice } from '@rudderstack/ai';
registerPrice('claude-haiku-4-5', { inputPerMtok: 1, outputPerMtok: 1 }); // dummy, per unpriced_models entry
// provider as captured in usage_breakdown[].provider, e.g. aws.bedrock, anthropic, openai
const ids: [string, string][] = [['aws.bedrock', 'us.anthropic.claude-haiku-4-5-20251001-v1:0'] /* , ... */];
for (const [provider, model] of ids) console.log(provider, model, estimateCost(provider, model, 1000, 100) ?? 'UNPRICED');
```

Python: `register_price(model, input_per_mtok=1, output_per_mtok=1)`, then `estimate_cost(provider, model, 1000, 100)` returns `None` when unpriced; Go: `WithPrices` on `Configure`, then `EstimateCost(provider, model, 1000, 100, 0, 0)` returns `ok == false`. .NET: `RudderStackAI.RegisterPrice(model, new ModelPrice(1m, 1m))` for each dummy price; `RudderStackAI.EstimateCost(new CostInput { Provider = provider, Model = model, InputTokens = 1000, OutputTokens = 100 })` returns `null` when unpriced. Any `UNPRICED` ID is a FAIL unless the plan lists it as a known limit (for example an unpriced regional Bedrock ID). For `aws.bedrock` the SDKs strip the cross-region inference profile prefix (`us.`, `us-gov.`, `eu.`, `apac.`, `jp.`, `au.`, `in.`, `global.`) and then the vendor prefix before matching; 0.7.0 / v0.3.0 and later strip them all.

## 5. What changes

After the first PASS, rebuild the plan's `## What changes` from what was captured, as a block for the PR body:

```text
npx -y @rudderstack/ai@<VERSION> what-changes before.jsonl events.jsonl
```

(or the Python / Go `what-changes`, section 1).

.NET has no compatible released `what-changes`: compare switch-off and switch-on captures directly to complete the same six parts. When every applicable structural check (section 6) and app test passes, report `AI events verification: INCOMPLETE (schema NOT VERIFIED: no checker accepts ai-sdk-dotnet)`. Keep `schema NOT VERIFIED` in Checks and the reason under Not verified. A failed structural check or app test is FAIL: report FAIL and return to `rudder-ai-events-instrument` for fixes. For the INCOMPLETE result, do not propose a commit or PR: tell the user the structural checks and app tests passed, the schema check is unavailable for .NET, and they can review and commit the change themselves, putting the verification line in their PR body, until a .NET checker ships.

`before.jsonl` is the same traffic with `ai_events_env` off. It prints the events table (`new`, `changed`, `unchanged`, `removed`, with counts; browser copies, legacy events that use an `ai_*` or `mcp_*` name (`(legacy)`), and AI SDK events with a customer name (`(AI SDK)`, declared tool events) on their own rows; a span's raw `otlp` block is left out) and, per changed event, one redacted before/after JSON pair with the differing fields and their before and after values listed. A value change counts (status, model, cost); fields that differ on every run (interaction, conversation and session IDs, `anonymousId`, timestamps such as `createdAt` or `created_at`, durations and latency) count only when added, removed or retyped. Equal occurrences pair first, whatever order the captures hold them in; the rest pair in capture order, and an occurrence with no counterpart (an added or dropped turn) is compared with the other capture's first one. Timestamps are masked in the printed pairs too. IDs, user and account IDs, `on_behalf_of`, emails, `traits` and timestamps are redacted; check the remaining values before sharing. Add the "When it fires" column and the other five parts (code touched, identity, data that leaves the app, impact, switch off and roll back) from the plan, corrected by what the capture showed.

## 6. Checklist

| Check | Pass when |
|---|---|
| Schema | every AI and MCP event passes its v0.4 definition (`ai-events-v0.4.schema.json`) and, when the plan pins a v0.4 SDK, v0.4 events carry `specVersion: 0.4.0` (tracing spans, `integration: tracing` or `tracing/vercel-ai-sdk`, carry none); events carry a `context.wrapperLibrary.name` of `@rudderstack/ai`, `rudderstack-ai` or `ai-sdk-go`; client events also pass the client schema. .NET: `NOT VERIFIED` (released checkers reject `ai-sdk-dotnet`); inspect wrapper/version fields separately (section 1). |
| One final answer per turn | each completed `interaction_id` has exactly one final server `ai_response_received`, plus one `paused` response per pause; a run still waiting has only paused responses; every turn has at most one server `ai_user_prompt_created`; with a client surface, at most one client prompt copy and one client answer copy per server answer, paused or final |
| Joins | prompt, answer, actions and declared tool events of a turn share `interaction_id`, `conversation_id`, `feature` and `surface`; the browser, driven with the server's returned ID, uses it for its copies and actions (`--expect-joins`) |
| Identity | browser/server copies share the planned account and group context; Slack Connect feedback retains the answer's `team.id`, not the rater's home team; chat events carry the planned `userId` and, with cookies, `anonymousId` and `context.sessionId`; background events have no `userId` and carry `account_id` / `on_behalf_of` where planned |
| Content | no `prompt_text`, `response_text` or `feedback_text` unless the plan turns capture on; inspect tracking-plan declarations too: no `prompt_text` / `response_text` with capture off; `intent_summary` only when the plan's classifier sets `intent_summary: true` (the checker does not gate it on capture) |
| Counted once | no call reported by two integrations (one final answer per turn, not one per model call; multiple `paused` answers may precede it under the same `interaction_id`, each with segment totals; the final answer adds `pause_count` and `total_paused_ms`); browser copies carry `source: client` and no generation details (model, tokens, cost, `trace_id`) |
| Client copies | answer copies follow committed render, including hydrated history; first render includes question/approval cards; final status matches the required terminal-status response contract (`incomplete`, `blocked` and `paused` are client statuses too, never mapped to `error`); every chat entry point (each `feature` with a chat UI) sends copies, checked one by one; live and refreshed cards retain the turn ID; panel/actions send while the switch is unknown and stop only when known off; prompt and answer copies use the same switch snapshot from turn start; stale session completions are discarded; external links and enum normalisation are exercised. Unless the plan opts out: each driven turn started with the switch unknown or on has a client prompt and answer copy (one per rendered paused or final segment, all under the same IDs), and each feedback click while unknown or on both a server and a client `ai_user_action`; a click-through is a client `ai_user_action` with `clicked_through` and no URL |
| Background | guards that skip model work open no task and send no answer; one final `ai_response_received` per run and per planned child task (plus paused segments), optional `ai_task_started` once on a new run and never on resume, with `trigger: system`, `task_name`, `trigger_source`; children carry the parent's ID as `parent_interaction_id`; a parent with zero tokens is expected when all calls happen in children |
| Extra properties | each planned `surfaces[].extra_properties` value matches its source on successful and failed answers, including app-detected failures; finalized before the automatic end |
| App-detected failures | drive every reachable non-success path through the real entry point (stop before commit, zero messages/cards, non-throwing failed result); a failure the app catches and returns from reports `error`, `timeout`, `cancelled` or `incomplete` with an `error_type`, never `success` (`--failed-interaction`) |
| Refusals | manually check the captured server answer for each planned refusal: `response_status: blocked`, a `block_reason` and no `error_type`; the checker has no refusal-specific option |
| Flush | a script or job run delivers its events before exit |
| Switches | `ai_events_env` off: no AI event, server or browser, in the known-off capture after earlier turns/events finish (section 2), legacy events unchanged (`--no-ai-events`); unknown-state browser sending is checked separately; `legacy_events_env` off: no legacy event, AI events unchanged (`--absent`) |
| Legacy | each legacy event still sends, unchanged unless `## Breaking and semantic changes` says otherwise, while its switch is on |
| Spec coverage | for each planned surface, every spec event that fits something the app already does is sent or listed under `## Known limits`, found by reading the code, not the capture: a wait for user input or approval calls `pause()`; a stored verdict or rating sends `trackScore`; a hosted MCP server is wrapped; a suggestion list, copy button, regenerate control, answer link, assistant panel open/close or thread create/switch sends its client event; attached context sends `context_item_count`/`context_item_types`. Check every AI-related legacy event the app sends, not only those behind the legacy switch: one with a spec equivalent and no AI event is a FAIL |
| Scoping | `surface` on chat and client events matches the plan; `feature` too, except server `ai_user_action` |
| MCP | driven by a real client in the production session mode; one `mcp_client_seen` per client per run; one `mcp_tool_called` per call with `server_name`, `tool_status` and, on errors, `error_type`; `server_version` on every MCP event when the server info has a version; `client_name` from the planned client-info source, or absent as known limit `mcp_stateless_no_client`; `call_index` from 0 with no gaps per `mcp_session_id`, else `interaction_id` (a 2026-07-28 elicitation retry keeps its leg's index); `request_context` injected into each listed tool schema only when the plan enables it, then absent from `argument_keys` of a call that records `intent`, `user_sentiment` or `call_reason` (a tool that declares its own `request_context` keeps it: a note), compared as a set; when off, a client-sent `request_context` reaches the tool untouched and no request-context fields are extracted; when enabled, `intent` from the plan's list or `other`; no argument values, results, URIs or tokens; `identify` puts the authenticated subject in `userId` and the workspace in `account_id` (stateless tools: drive different workspace/account arguments and assert the account changes per call) (stdio without auth: no `userId`, `anonymousId: ai_system`); a call sent with `_meta` `com.rudderstack/interaction_id` carries that ID; declared tool events per the server's `event_rules`, also for a call that failed validation (`tool_status: error`) |
| Statuses | a stopped or cut-off run reports `cancelled`, `paused` with `pause_reason`, or `incomplete` with `error_type`, or `blocked` with `block_reason` as planned; a closed request reports `client_disconnected: true` where the plan's `client_disconnect` is not `none` |
| Models | `primary_provider` and `usage_breakdown[].provider` use `openai`, `anthropic`, `aws.bedrock`, `gcp.gemini`, `gcp.vertex_ai`, `azure.ai.openai` or the gateway's vendor; `requested_model` only where the served model differs (a dated snapshot is the same model) and only from integrations that set it (OpenAI, Anthropic, Google Gen AI, the Vercel AI SDK, LiteLLM, manual calls); on Anthropic models through Bedrock or Vertex AI IDs it is a known false positive, not a failure |
| Cost | every model ID the app can send is priced, `unpriced_models` with dummy prices (section 4); captured answers carry `total_cost_usd` where the plan has prices |
| v0.4 fields | planned confidence (`low`, `medium`, `high`), `agent_version`, `variant`, `compaction_count`, credits / `ai_limit_reached`, per-call purpose / fallback / BYOK and timings, denied tools and declared tool `mcp_server` / `result_size_bytes` match their sources; context overflow is `error_type: context_limit` |
| Sampling and resumes | configured high-volume events carry the planned `sample_rate` when kept; answers and client copies stay unsampled by default. Drive repeated pauses and JSON restore on another worker when planned; segment totals count each call once and final pause metrics include every wait. Use rates of 1 for coverage capture, then separately exercise the planned rates |
| New tests | entry-point tests use the real AI SDK, assert captured events and every reachable non-success status, and run in CI with the full suite, not only a local integration-test task; session-store fakes return copies (`structuredClone` or equivalent) so mutations cannot hide stale-read races |
| Breaking and semantic changes | what was captured matches `## Breaking and semantic changes`: event volume and coverage (which turns emit, background vs user), casing and request or response changes as stated; anything unlisted is a FAIL |
| Page-load calls | a call that fires on page load or render without a typed prompt is a background run (`trigger: system`, no `ai_user_prompt_created`), not a user prompt |
| Optional | tracking-plan output includes all SDK-emitted properties allowed by Config, including `end_reason` from shutdown/TTL; write-tool no-op returns send no declared mutation event at every endpoint (the MCP call event remains); `trace_id` only when tracing is planned (span processor with `linkTraceId: true` / `link_trace_id=True` in Node.js/Python, `rudderotel` in Go, or the app's own value); declared tool events per `event_rules`; `ai_interaction_classified` when the classifier is on; `ai_interaction_scored` when scores are planned |

Feedback checks: guards, greetings and pre-model errors send no action; feedback on an AI-backed reply joins its answer (`--expect-joins`); a repeated deletion sends no `feedback_retracted`. An outer-catch error reply retains the turn-local marker after the interaction context unwinds.

Claude Agent SDK persistence checks: fixture `result.usage` is per turn while `modelUsage` and `total_cost_usd` are cumulative. Assert the saved snapshot is actually passed as the next baseline, not just the resulting cost (the SDK's same-process cache can hide missing persistence). Use copy-returning store fakes and exercise session-slot contention, crash recovery, thrown/stopped/no-result runs and failed snapshot writes: none leaves a stale durable baseline; a successful run saves a fresh one. Keep the fresh-process cost checks in section 2.

A row is `n/a` only when the app has no surface it applies to. Page-load is `n/a` only when no surface is triggered from a UI; with a UI, load the page without typing and capture what it sends.

## 7. After deploy: compare with production

Run before a legacy turn-off, on at least two days of production data on the shipped SDK version. Query the warehouse; never state field coverage from SDK docs.

- **Parity:** join each legacy event to its AI equivalent per turn, both ways; compare counts, identity and the values both carry.
- **Coverage:** repeat the `Spec coverage` check against the deployed code, and list the AI-related legacy events that survive the turn-off with their spec equivalents.
- **Break down by `feature` and surface.** An overall gap (for example, client copies on 83% of answers) can hide an entry point that sends none.
- **Missing data is a finding until the code says otherwise.** When a planned status, action or score has no rows, check the code path exists before calling it "not yet testable".
- **Client against server:** per `interaction_id`, compare client and server `response_status`.

## 8. Common failures

| Finding | Usual cause |
|---|---|
| Several final `ai_response_received` for one turn (paused segments are expected) | model calls outside `aiInteraction` / `ai_interaction` / `RunInteraction` (Go: a call made with a context that is not the interaction's), a stream not returned or bound, a Python thread pool without `propagate`, a LangChain handler on the model constructor |
| `ai_user_action` without a matching answer | for interaction-scoped feedback: the client sent a different ID than the server used; check the `x-interaction-id` hand-off. Conversation / feature feedback may mint its own ID and needs no answer |
| `error_type: app_error` on a failed turn | the turn failed in the app's own code (a review, parsing or tool step that threw) with no model call failing; expected for such failures, so fix the app error itself if it is unintended. SDKs before 0.7.0 / v0.3.0 reported it as `api_error` |
| App-detected failure reported as `success` | the entry point catches the failure and returns normally without `end({ status, errorType })` (Python `end(status=..., error_type=...)`, Go `End(EndOptions{...})`) inside the callback |
| AI events with the AI switch off | the switch is read after `configure()`, or one entry point builds its own client; browser AI events: `trackAi` does not read the switch the server exposes to the page |
| `prompt_text` / `response_text` present | `captureContent` on, globally or per interaction |
| `userId` on a background run | `aiTask` / `ai_task` / `RunTask` not used, or a plain interaction opened inside the job |
| No events from a script or job | no flush before exit: Node.js / Python `flush()` or `shutdown()`, Go `Flush(ctx)` or `Shutdown(ctx)` and then `client.Close()`; a `false` result means a client did not finish in time (10 s by default) |
| No `total_cost_usd` | expected without prices or a provider-reported cost; with prices, one call in the turn used a model ID with no price (often a Bedrock geo-prefixed ID, see section 4) |
| `estimateCost` returns nothing for a model ID | no registered price for it, even after the SDK strips the Bedrock profile and vendor prefix; or the check used a different provider name than the events carry |
| `ai_user_prompt_created` with no typed prompt | a suggestion or summary call that fires on page load is wrapped as a chat interaction instead of a background task |
| Legacy and AI events disagree beyond the plan | a field compared by name, not meaning (cumulative vs per-turn cost, requested vs served model, latency start, status vocabulary); add the row to `## Breaking and semantic changes` |
| Legacy event missing | its switch defaulting to off, or the old call was removed |
| Hand-built `ai_*` event without `wrapperLibrary` | a legacy event with an AI event name: pass `--expect-legacy` for it and list it in the plan |
| Server answer with no client copy | the answer copy is not sent on every final state (error, stop), or a sampling wrapper or ad blocker dropped it; in production it can also mean the user left: the server answer then has `client_disconnected: true` (not detectable on Django or Flask) |
| `specVersion` is `0.2.0` or `provider` is `google` / `google.vertex` | an SDK older than the plan pins: reinstall at the planned version |
| `trace_id` missing | expected without a tracing source; with OpenTelemetry planned: the SDK's span processor is not registered, or registered without `linkTraceId: true` / `link_trace_id=True` (Node.js, Python), `WithTraceIDFrom(rudderotel.TraceID)` is missing (Go), or no span started inside the interaction |
| `response_text` or breakdown entries missing on a large answer | the event exceeded 30,000 bytes of properties: the SDK drops captured text first, then `tool_breakdown` / `usage_breakdown` entries |
| No `mcp_*` events | `wrapMcpServer` / `wrap_mcp_server` / `WrapMCPServer` / `ruddermcpgo.WrapServer` called after the server connected, a server factory returning unwrapped servers, a different server instance wrapped, or the process exited before its client flushed |
| No `client_name` on MCP events | check initialize `clientInfo` available to the instance, per-call `_meta` clientInfo and the planned `resolveClient` / `resolve_client` / `ClientInfo`; `mcp_stateless_no_client` applies only with no usable source |
| `request_context` in `argument_keys`, or a tool fails on it | with request context off, the wrapper passes a client-sent value untouched: expected in `argument_keys`, and the tool may reject it; when enabled, the tool already declares its own argument (the wrapper leaves it alone), or the server is on an unsupported MCP SDK |
| `tool_breakdown` MCP entries without `mcp_server` | OpenAI Agents SDK tracing is off: the server name comes from its function spans |
| No `mcp_event_delivered` | the delivery had no `subscription_id` or `event_id` and was dropped (one warning per process); Node.js, Python and Go send a missing `event_name` as `unknown` |
| `mcp_tool_called` not joined to an answer | the calling agent sends no `_meta` `com.rudderstack/interaction_id` (expected for hosted MCP tools) |
| Several `mcp_client_seen` for one client | several server processes or a restart (state is per server name, per process) |
| MCP counters or `mcp_client_seen` shared across endpoints | two endpoints wrapped with the same server name: give each its own |
| Feedback on one side only | the browser handler or the endpoint's `trackAction` is missing, and the plan does not opt that side out |
| Mock data plane captures nothing, app logs connection resets | the mock cannot read the gzip batch (use `mock_server.py` as shipped), or the app exited before its batch was sent |
| `feature None not in [...]` (or `surface None`) on an `ai_response_received` | an answer that escaped its interaction: a model call ran after the interaction ended or without its context (a stream read after the callback returned, a thread or goroutine without the interaction's context, a detached loop), and the SDK reported it as an answer of its own: no `ai_user_prompt_created`, no `feature` or `surface`, its own `interaction_id` (Python adds a `parent_interaction_id` naming the turn it escaped), and a warning in the app log ("model call ran after its ... ended"). Keep the call inside the interaction: return or `bind()` the stream, `propagate()` threads, pass the interaction's `ctx` (Go), or open the interaction around a detached loop (instrument recipes, section 4) |
| `what-changes` shows more new `ai_response_received` than the turns and runs driven | stray answers, counted as ordinary new answers: escaped calls (the row above) or a call outside any interaction or task (`check` notes those as `system answer without task_name`). Count the final and paused segments of the turns and runs you drove against the answer count, find the extras in the capture (an answer with no prompt copy and no `feature`, or `trigger: system` without `task_name`), and fix them before regenerating `## What changes` |
| No `anonymousId` / `context.sessionId` from test cookies | cookie values not in the JavaScript SDK's encoding (`RUDDERSTACK_AI_DEBUG=1` logs "unreadable cookie"); Go: the request not passed to `WithValues` / `InteractionOptions.Request` |

## 9. Production audit (after deploy)

- Query the warehouse; never infer field coverage from SDK docs or schema PASS. Optional fields can be absent in every valid event. Use aligned AI/legacy windows starting at the first production AI event per surface, not the merge or deploy date.
- Check that `primary_provider` agrees with the provider for `primary_model` in `usage_breakdown`, and that each model has one `primary_model` form across adapters; distinguish aliases from genuinely different models.
- Before comparing cost, trace legacy cost semantics: the Claude Agent SDK result's `total_cost_usd` is a running session total; legacy per-turn cost built on it overstates spend. Compare trustworthy per-turn deltas, not session totals.
- For background answers, check `surface` and user attribution (`user_id` / `on_behalf_of`): system tasks use `on_behalf_of` when acting for a user; per-user usage/cost queries must include it.
- Compare browser panel-event counts against legacy per user as well as in total, including users who opened the panel without chatting.
- Before any legacy turn-off, list dashboards and queries that read legacy tables, with their affected panels and semantic gaps.
- Recheck every SDK-attributed finding against the latest published SDK release before reporting it; reproduce on the production version first, then separate remaining behavior, fixes and unproven app-side causes.
- Group by surface: `server_name` for MCP, source/endpoint for chat. Measure identity (`user_id`, `account_id`), client (`client_name`, `client_version`), session (`mcp_session_id`, `call_index`, `trace_id`), `server_version`, the `tool_status` / `error_type` mix and, when the plan enables `request_context`, `intent` and `user_sentiment`. Treat null/empty strings as missing; `call_index: 0` is populated. Record the window, counts and percentages; split success and failure traffic.
- Compare AI and legacy coverage side by side for the same calls, including legacy `workspace_id` from tool arguments. A legacy value present with new `account_id` absent is an identity gap. Join on a shared unique call key, or a composite scoped to endpoint, client/session and request; a JSON-RPC request ID alone is not unique. Deduplicate retries and verify non-null key uniqueness on both sides within the audit window before aggregating; check unmatched calls. Do not equate unrelated aggregate traffic. Note planned sampling and fields that do not apply (e.g. sessions on stateless endpoints).
- Example MCP SQL (adapt warehouse syntax, time column, legacy table, tool argument column and shared unique `call_key`; `:audit_start` is the first production AI event for the audited surface; verify one row per key on both sides first). Percentages below are per server/status/error bucket; `calls` gives the error mix. Add the equivalent chat query by source/endpoint.

```sql
WITH paired AS (
  SELECT n.*, l.tool_arguments_workspace_id AS legacy_workspace_id
  FROM mcp_tool_called n
  LEFT JOIN legacy_mcp_tool_called l ON n.call_key = l.call_key
    AND l.received_at >= :audit_start AND l.received_at < :audit_end
  WHERE n.received_at >= :audit_start AND n.received_at < :audit_end
)
SELECT server_name, tool_status, error_type, COUNT(*) AS calls,
  SUM(CASE WHEN NULLIF(legacy_workspace_id, '') IS NOT NULL
    AND NULLIF(account_id, '') IS NULL THEN 1 ELSE 0 END) AS lost_workspace_calls,
  100.0 * COUNT(NULLIF(account_id, '')) / COUNT(*) AS account_id_pct,
  100.0 * COUNT(NULLIF(legacy_workspace_id, '')) / COUNT(*) AS legacy_workspace_id_pct,
  100.0 * COUNT(NULLIF(user_id, '')) / COUNT(*) AS user_id_pct,
  100.0 * COUNT(NULLIF(client_name, '')) / COUNT(*) AS client_name_pct,
  100.0 * COUNT(NULLIF(client_version, '')) / COUNT(*) AS client_version_pct,
  100.0 * COUNT(NULLIF(mcp_session_id, '')) / COUNT(*) AS mcp_session_id_pct,
  100.0 * COUNT(NULLIF(trace_id, '')) / COUNT(*) AS trace_id_pct,
  100.0 * COUNT(call_index) / COUNT(*) AS call_index_pct,
  100.0 * COUNT(NULLIF(server_version, '')) / COUNT(*) AS server_version_pct,
  100.0 * COUNT(NULLIF(intent, '')) / COUNT(*) AS intent_pct,
  100.0 * COUNT(NULLIF(user_sentiment, '')) / COUNT(*) AS user_sentiment_pct
FROM paired
GROUP BY server_name, tool_status, error_type
ORDER BY server_name, tool_status, error_type;
```

Report observed gaps against the plan and the paired legacy fields. Every accepted trade-off gets a follow-up ticket linked only from the plan's `## Known limits`; a limit row alone is insufficient. Keep the owner and acceptance criteria in the ticket, not the plan. No production access or deployment yet: report the audit as not verified and record its follow-up ticket link only in the plan's `## Known limits`.
