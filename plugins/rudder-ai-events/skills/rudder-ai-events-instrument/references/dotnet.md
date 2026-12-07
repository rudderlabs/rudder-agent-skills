# .NET recipes (`RudderStack.AI`, spec v0.4)

Events carry `context.wrapperLibrary.name: ai-sdk-dotnet`. The core package holds interactions, tasks, feedback, manual recording and the recorder; each integration is a separate NuGet package.

| Needs | |
|---|---|
| .NET | .NET 8+ (`net8.0`); no trimming or Native AOT |
| RudderStack client | `RudderAnalytics` 2.0.3 or later, before 3.0.0; the app's existing `IRudderAnalyticsClient` or a new `RudderClient` |
| OpenAI | `OpenAI` 2.6.0 or later, before 3.0.0; `RudderStack.AI.OpenAI` |
| Microsoft.Extensions.AI | `Microsoft.Extensions.AI` 10.3.0 or later, before 12.0.0; `RudderStack.AI.Extensions.AI` for `IChatClient` |
| MCP servers | official `ModelContextProtocol` 2.0.0 or later, before 3.0.0; `RudderStack.AI.ModelContextProtocol`; ASP.NET Core shared framework even for stdio |

`<VERSION>` is the plan's exact `sdks[].version` (0.18.0 for these recipes). Core and every integration in `sdks[].extras` must have the same version: integrations depend on that exact core release. Never resolve a newer version during instrumentation.

Public API and examples: [.NET docs](https://www.rudderstack.com/docs/ai-features/ai-events-sdk/dotnet/), [core](https://www.nuget.org/packages/RudderStack.AI/0.18.0), [OpenAI](https://www.nuget.org/packages/RudderStack.AI.OpenAI/0.18.0), [IChatClient](https://www.nuget.org/packages/RudderStack.AI.Extensions.AI/0.18.0), [MCP](https://www.nuget.org/packages/RudderStack.AI.ModelContextProtocol/0.18.0).

## 1. Install

Run in the plan's project directory, or pass its `.csproj` before `package`:

```bash
dotnet add package RudderStack.AI --version <VERSION>
# Only sdks[].extras from the plan, all at the core version:
dotnet add package RudderStack.AI.OpenAI --version <VERSION>
dotnet add package RudderStack.AI.Extensions.AI --version <VERSION>
dotnet add package RudderStack.AI.ModelContextProtocol --version <VERSION>
# HTTP MCP hosts only, at the approved exact provider version:
dotnet add package ModelContextProtocol.AspNetCore --version <approved exact version>
```

Core already depends on `RudderAnalytics`; do not add another client. An existing client or provider below its floor needs an approved exact upgrade under Dependencies and blockers. Azure: `Azure.AI.OpenAI` 2.1.0 throws `MissingMethodException` with OpenAI 2.6+; the supported example uses 2.9.0-beta.1, which must be approved before upgrading.

Keep the repo's central package management: `PackageReference` in `.csproj`, `PackageVersion` in `Directory.Packages.props` when enabled. Use singleton NuGet versions (`Version="[0.18.0]"`, not a floating version or minimum range) for core and integrations; the command's bare version may need tightening to singleton syntax. Preserve existing lockfile settings and review `packages.lock.json` / central manifest changes for unrelated churn. Run `dotnet restore --locked-mode` when the repo uses lockfiles, after the approved dependency update.

## 2. Configure once at startup

Next to the existing RudderAnalytics client, before requests or jobs:

```csharp
using RudderStack;
using RudderStack.AI;

var analytics = new RudderClient(
    Environment.GetEnvironmentVariable("RUDDERSTACK_WRITE_KEY")!,
    new RudderConfig(Environment.GetEnvironmentVariable("RUDDERSTACK_DATA_PLANE_URL")!));

RudderStackAI.Configure(o =>
{
    o.Analytics = analytics; // use the app's existing client when present
    o.CaptureContent = false; // spec.config.capture_content
    // o.ToolBreakdown = true;
    // o.IdentityFromCookies = false; // apps without a browser
    // o.ServerFeedback = false;     // only with opt_out: [server_feedback]
});
```

`Configure` changes only properties the callback sets. Invalid options throw `ArgumentException` and leave the current configuration unchanged. Extra message context (such as `groupId`) goes in `AIContextValues.Context`, `InteractionOptions.Context` or `TaskOptions.Context`.

Translate `emit_llm_calls`, `sample_rates`, `credits` and `emit_task_started` to `EmitLlmCalls`, `SampleRates`, `Credits` and `EmitTaskStarted`. Unlisted events are unsampled; keep answers and browser copies unsampled. `CaptureContent` accepts a boolean or `CaptureContentPolicy`; with capture off, also set `CaptureContent = new CaptureContentPolicy { Default = false, IntentSummary = false }` when a configured classifier must omit its supplied summary. Classifiers and evaluators still receive unmasked text; name that data path in the plan.

## 3. Wrap the model client

| Integration | Change |
|---|---|
| OpenAI Chat Completions and Responses, including streaming | `new OpenAIClientOptions().AddRudderStack()` from `RudderStack.AI.OpenAI` |
| Azure or OpenAI-compatible gateway | set `OpenAIClientOptions.Endpoint`; `AddRudderStack(new RudderStackOpenAIOptions(Provider: "openrouter"))` (`litellm`, etc.) |
| `IChatClient` provider adapter | `inner.AsBuilder().UseFunctionInvocation().UseRudderStack().Build()` from `RudderStack.AI.Extensions.AI`; put tracking after function invocation, next to the provider |
| Any other client | `interaction.RecordCall(new LlmCall { ... })` inside the interaction; tools through `RecordToolCall(new ToolCall { ... })` and `RecordToolResult(new ToolResult { ... })` |

```csharp
using System.ClientModel;
using OpenAI;
using OpenAI.Chat;
using RudderStack.AI.OpenAI;

var options = new OpenAIClientOptions().AddRudderStack();
var chat = new ChatClient("gpt-4.1-mini",
    new ApiKeyCredential(Environment.GetEnvironmentVariable("OPENAI_API_KEY")!), options);
```

Do not combine `UseRudderStack` with `AddRudderStack` underneath it: calls are recorded twice. OpenAI records one call per SDK method, including its retries; non-streamed Responses with `background: true` are not tracked. Streamed Chat Completions inject `stream_options.include_usage` by default and retry without it when the endpoint rejects that parameter; `RudderStackOpenAIOptions(StreamUsage: false)` opts out.

Per-call metadata: `RudderStackOpenAIOptions(CallPurpose: "summarize", FallbackUsed: false, Byok: true)`; `UseRudderStack(o => { o.CallPurpose = "summarize"; o.FallbackUsed = false; o.Byok = true; })` configures `RudderStackChatClientOptions`. Manual recording uses the served model and observed usage and boundaries:

```csharp
interaction.RecordCall(new LlmCall
{
    Provider = provider, Model = servedModel, ResponseId = responseId,
    InputTokens = inputTokens, OutputTokens = outputTokens,
    CachedInputTokens = cachedInputTokens, CacheWriteTokens = cacheWriteTokens,
    CallPurpose = "summarize", FallbackUsed = false, Byok = true,
    StartedAt = startedAt, EndedAt = endedAt, FirstTokenAt = firstTokenAt,
});
```

Input tokens include cache reads and writes; output tokens include reasoning. Unknown usage uses `UsageUnknown = true`, not zero placeholders. Record manual failures too (`ErrorType = RudderStackAI.ErrorTypeForError(ex)`), then rethrow. Repeated response IDs are deduplicated; without an ID, a second report counts again.

## 4. Chat surface: one `RunInteractionAsync` per user turn

In ASP.NET Core, set identity from the app's verified user and forward browser cookies explicitly. No built-in ASP.NET identity middleware is installed:

With neither `UserId` nor `AnonymousId` after cookie resolution, events send `anonymousId: ai_system`, not a generated per-request ID. For chat without login, use the plan's `rl_anonymous_id` cookie (forward `CookieHeader` with `IdentityFromCookies = true`) or client header mapped to `AIContextValues.AnonymousId`; carry the same identity to feedback.

```csharp
using var scope = RudderStackAI.UseContext(new AIContextValues
{
    UserId = userId, // identity.user_id from the plan; no placeholder fallback
    AccountId = accountId,
    Surface = Surfaces.Web,
    CookieHeader = httpContext.Request.Headers.Cookie.ToString(),
    Disconnected = () => httpContext.RequestAborted.IsCancellationRequested,
});

var interactionId = "";
var answer = await RudderStackAI.RunInteractionAsync(new InteractionOptions
{
    ConversationId = conversationId,
    InteractionId = Guid.TryParse(clientInteractionId, out var id) ? id.ToString() : null,
    Feature = "support_bot", InputMethod = "text", PromptText = prompt,
}, async interaction =>
{
    interactionId = interaction.Id; // first, so errors can return it too
    var reply = (await chat.CompleteChatAsync([new UserChatMessage(prompt)],
        cancellationToken: httpContext.RequestAborted)).Value;
    var text = reply.Content[0].Text;
    interaction.End(new EndOptions { ResponseText = text });
    return text;
});
// Existing response and error handling return interactionId and conversationId to the browser.
```

- An exception from the callback ends the answer with its classified error and is rethrown unchanged. App-detected failures that return normally must call `interaction.End(new EndOptions { Status = "error", ErrorType = "empty_response" })` inside the callback; `cancelled`, `timeout` and `incomplete` likewise. Pass planned extras through `EndOptions.ExtraProperties` on successful and failed turns and preserve failure status. Later ends are no-ops.
- Streams: consume them inside the callback, or return `interaction.Bind(stream)`; `RunInteractionStream(options, interaction => stream)` binds an `IAsyncEnumerable<T>`. Do not open an interaction around only the code that starts an unawaited agent loop: keep construction and the whole loop inside the callback. Calls after it ends become separate answers.
- `StartInteraction(options)` does not make it current: run work through `interaction.RunAsync(...)` and end it explicitly.
- One-shot: `OneShot = true, InputMethod = "button"`, without an explicit or context conversation ID, defaults it to the interaction ID. Return that ID for accept, edit and reject actions.
- Attachments: `AttachmentCount`, `AttachmentTypes` (kinds only). Agent release / experiment: `AgentVersion`, `Variant` on context, interaction or task options.
- Refusal: `End(new EndOptions { Status = "blocked", BlockReason = "policy" })`, without `ErrorType`. App labels: `SetIntent`, `SetOutcome`; confidence: `SetConfidence("high")`; compaction: `RecordCompaction()`.
- Pauses: `interaction.Pause(new PauseOptions { Reason = "approval" })` returns a snapshot; `Resume()` continues in process. Persist `snapshot.ToJson()` with the app's run state, parse with `PausedInteraction.TryParse`, and pass `InteractionOptions.Resume` or `TaskOptions.Resume` on another worker configured with the same rates. Each pause sends segment totals; the final answer adds `pause_count` and `total_paused_ms`. Paused runs survive shutdown and TTL.

## 5. Feedback (server copy)

```csharp
RudderStackAI.TrackAction(new TrackActionOptions
{
    ActionType = ActionTypes.FeedbackGiven,
    InteractionId = requestInteractionId, ConversationId = requestConversationId,
    UserId = userId, Surface = Surfaces.Web,
    ActionDetails = new Dictionary<string, object?>
    {
        ["feedback_type"] = "thumbs", ["feedback_value"] = 1,
    },
});
```

Both IDs are required. Use the IDs returned for the answer; other `ActionTypes` include `CopiedResponse`, `Regenerated`, `Accepted` and `Rejected`. Preserve the existing endpoint. `client_events.opt_out: [server_feedback]` keeps the call and sets `ServerFeedback = false`. Preset reasons and scope use `ActionDetails["feedback_reasons"]` and `["feedback_scope"]`. App limits use `RudderStackAI.TrackLimitReached(new TrackLimitReachedOptions { LimitType = "credits", Feature = "support_bot" })`.

## 6. Background surface: one `RunTaskAsync` per run

```csharp
await RudderStackAI.RunTaskAsync("nightly-digest", new TaskOptions
{
    AccountId = accountId, OnBehalfOf = requestedBy,
    ConversationId = "nightly-digest:" + accountId,
    TriggerSource = "schedule", Feature = "digest",
}, async task =>
{
    await chat.CompleteChatAsync(new UserChatMessage("Summarize today's activity."));
});
```

Do not set a user or anonymous ID: the default actor is `anonymousId: ai_system`. Tasks never inherit a context user or cookies. Nested tasks chain to the current interaction, inheriting conversation and `trigger_source: agent`; the parent's usage excludes child calls. An MCP Events run uses `TriggerSource = "mcp_event"` and `TriggerEventId`. A top-level task flushes on completion within `TaskOptions.FlushTimeout` (2 s default); child tasks do not wait on delivery.

## 7. Flush

After the host drains requests, before the app disposes its client:

```csharp
await RudderStackAI.ShutdownAsync(TimeSpan.FromSeconds(5));
analytics.Dispose(); // retain the app's existing client lifecycle
```

ASP.NET Core can use the existing post-drain hook: `app.Lifetime.ApplicationStopped.Register(() => RudderStackAI.ShutdownAsync().GetAwaiter().GetResult())`. Do not use `ApplicationStopping` to end turns that are still running.

Use `FlushAsync(TimeSpan.FromSeconds(5))` between serverless invocations or before a script returns; it keeps interactions open. Shutdown ends open interactions as incomplete, waits for classification/evaluation and flushes all clients used, within one deadline (10 s default). Both return `false` on timeout or client flush failure and never throw. Neither disposes the client. Move client flush error reporting into `AIOptions.OnError` for `ErrorKind.FlushFailed`; late failures are still reported. The process-exit flush is best effort and cannot replace explicit shutdown.

## 8. Optional config (only what the plan lists)

```csharp
RudderStackAI.Configure(o =>
{
    o.EventRules = new Dictionary<string, ToolEventRule>
    {
        ["refund_order"] = refundRule, // success predicate below; define it before Configure
    };
    o.Prices = new Dictionary<string, ModelPrice>
    {
        ["gpt-4.1-mini"] = new(InputPerMillion: 0.4m, OutputPerMillion: 1.6m,
            CacheReadPerMillion: 0.1m), // replace with the plan's rates
    };
});
```

`ToolEventRule.When` is `Func<object?, object?, bool>?`: `(arguments, result) => bool`; `Properties` receives the same inputs. `false` or a thrown predicate suppresses the event. Check the integration's actual result shape, never `result.ToString()`: MCP supplies a `JsonNode` from `structuredContent` or parsed JSON in a single text block, otherwise `null` (including plain-text results). For a refund tool returning JSON `{ "refunded": true }` only after a write, skip failed, not-found, no-op and missing results:

```csharp
using System.Text.Json.Nodes;

var refundRule = new ToolEventRule("refund_processed")
{
    When = (_, result) => result is JsonObject obj
        && obj["refunded"] is JsonValue value
        && value.TryGetValue<bool>(out var refunded) && refunded,
}; // put under EventRules["refund_order"] on each planned endpoint
```

If a tool returns only plain text, plan a structured success result before using this predicate. With `labels_set_by: classifier`, configure `ClassifierOptions.FromChatClient(client, model, intents: ...)` or the app's callback; omit `other` from the list. Scores use `EvaluatorOptions` or `RudderStackAI.TrackScore(new TrackScoreOptions { ... })`. Prices support `Provider`, cache-write rates, tiers, long context and server tools; translate from the plan using the public docs, never invent rates. Check each model with `RudderStackAI.EstimateCost(new CostInput { Provider = provider, Model = model, InputTokens = 1000, OutputTokens = 100 })`; `null` means unpriced.

## 9. trace_id

Opt-in: pass the app's existing trace ID through `InteractionOptions.TraceId`, `TaskOptions.TraceId` or `interaction.SetTraceId(...)`. There is no .NET OpenTelemetry exporter or automatic Activity trace-ID registration in this release. MCP requests read joins from `_meta` (`traceparent` / `com.rudderstack/trace_id`). Wrapper chat and manual spans (`EmitSpans`) are separate from an OpenTelemetry exporter; enable only when planned.

## 10. Switches (`spec.switches`)

Use the app's config library and the plan's env names. A supported no-send RudderAnalytics client stops AI delivery without changing wrapped calls:

```csharp
var off = new RudderClient("disabled", new RudderConfig(send: false));
var aiEventsOn = Environment.GetEnvironmentVariable("AI_EVENTS_ENABLED") != "false";
RudderStackAI.Configure(o =>
{
    o.Analytics = aiEventsOn ? analytics : off;
    if (!aiEventsOn) { o.Classifier = null; o.Evaluator = null; o.EmitSpans = false; }
    // Apply the plan's enabled options when on.
});
if (aiEventsOn)
{
    // AddRudderStack / UseRudderStack may stay in place; register WithRudderStack here.
}
if (Environment.GetEnvironmentVariable("AI_EVENTS_LEGACY_EVENT") != "false")
{
    // Existing analytics.Track(...) call, unchanged.
}
```

Reloadable config reapplies the enabled options when turning on. Explicit `Analytics` on contexts, interactions or integrations overrides the configured client: it must follow the switch too. Give MCP registrations the effective client; an existing wrapper retaining its own client follows the switch on restart, as the plan must say. Expose the effective AI switch to the browser and gate `trackAi` (`client-events.md`). Dispose the no-send client in the existing shutdown lifecycle too.

## 11. MCP server on the official C# SDK: `WithRudderStack`

Once per endpoint, after tools are registered and before the host starts:

```csharp
using Microsoft.AspNetCore.Builder;
using Microsoft.Extensions.DependencyInjection;
using RudderStack.AI;
using RudderStack.AI.ModelContextProtocol;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddMcpServer()
    .WithHttpTransport()
    .WithTools<GatewayTools>() // the app's registered tool class
    .WithRudderStack(o =>
    {
        o.ServerName = "workspace-mcp"; // distinct per endpoint
        o.IdentifyAsync = (request, ct) => ValueTask.FromResult<McpIdentity?>(new()
        {
            UserId = request.User?.FindFirst("sub")?.Value,
            AccountId = request.User?.FindFirst("account_id")?.Value,
        });
        // o.EventRules = new Dictionary<string, ToolEventRule> { ["refund_order"] = refundRule };
        // o.FeedbackRequests = new McpFeedbackRequestOptions { Capabilities = ["bulk_export"] };
    });
var app = builder.Build();
app.MapMcp("/mcp");
try { await app.RunAsync(); }
finally { await RudderStackAI.ShutdownAsync(); }
```

Configure analytics first (section 2). Preserve auth middleware and resolve identity only from verified claims. For stdio, preserve the app's stdio transport registration and `Transport = "stdio"`; it has no HTTP claims or headers, so use the app's identity resolver. No auth defaults to `ai_system`. Request context is off by default in .NET; enable it explicitly when the approved plan calls for injected intents. Raw arguments, results and User-Agent headers are never automatically emitted.

Opt-in example, inside `WithRudderStack`, only for a plan meeting setup's request-context restrictions:

```csharp
o.RequestContext = new McpRequestContextOptions
{
    Enabled = true, Intents = ["lookup_order", "create_ticket"],
};
```

Native elicitation is tracked; `server.ElicitWithRudderStackAsync(parameters, ct)` also records locally rejected elicitation. `FeedbackRequests` adds `submit_feedback`, emitting `mcp_feedback_submitted`; the deprecated `CapabilityRequests` adds `request_capability`, and the two cannot coexist. Experimental MCP Events use `McpEvents`, `TrackMcpEventSubscription` and `WrapMcpEventSender` only when planned. An outbound MCP caller supplies `com.rudderstack/interaction_id` in `_meta` itself; no .NET client wrapper adds it.

## 12. Tests

Use the app's existing .NET test runner, replace the client factory before startup with `RudderStack.AI.Testing.Recorder`, and drive each route or job against its model mock. The recorder implements `IRudderAnalyticsClient`:

```csharp
using RudderStack.AI.Testing;

var recorder = new Recorder(); // or new Recorder("<scratch>/events.jsonl")
// Inject recorder where the app builds its client, before Configure and switches run.
// Drive the real handler/job, including failures and switch-off cases.
await RudderStackAI.FlushAsync();
var answers = recorder.Tracks.Where(e => e["event"]?.GetValue<string>() == "ai_response_received").ToList();
if (answers.Count != 1 || answers[0]["properties"]?["conversation_id"]?.GetValue<string>() != expectedConversationId)
    throw new InvalidOperationException("Expected one answer joined to the driven conversation");
// Assert the plan's usage, status and identity too.
```

Run `dotnet build` and `dotnet test` with the repo's configuration. The recorder captures only `Track`; other analytics methods throw `NotSupportedException`, so use the mock data plane when the app also calls them. Run the structural checks in `rudder-ai-events-verify`; report the schema check as not verified (see Known limits).

## Known limits

- No .NET `check` / `what-changes` CLI; released checkers do not accept `context.wrapperLibrary.name: ai-sdk-dotnet` (Node.js 0.8.0 / 0.17.0 and Go aicheck included). Schema verification remains incomplete; do not try several checker versions.
- No direct Anthropic, Google Gen AI or Bedrock wrapper; use an `IChatClient` adapter or `RecordCall`.
- No LangChain, OpenAI Agents, Claude Agent SDK, Vercel AI SDK or framework span integration; no Claude usage-snapshot recipe.
- No OpenTelemetry exporter; pass trace IDs explicitly. Reflection serialization prevents trimming and Native AOT.
- `IChatClient` cannot expose gateway response headers (header-only served model and cost are lost); its OpenAI adapter cannot retry rejected stream-usage parameters and can reject custom tools, missing tool-call IDs or partial streamed arguments before tracking sees them.
- MCP requests rejected before message filters (auth, session, built-in metadata validation, malformed JSON-RPC IDs) are not tracked. Low-level list handlers should read `RequestContext.User`, not a late `IHttpContextAccessor`.
- MCP state is per process/server name; stdio has no HTTP identity fallback. Transport acceptance does not prove client receipt; inspect the negotiated protocol rather than assuming 2026-07-28 support. A repeated `WithRudderStack` on the same service collection replaces options; independently configured endpoints need separate server registrations/hosts, not repeated calls on one collection.
- RudderAnalytics cannot report a full queue or set a span's message ID.
