# Claude Agent SDK upgrades and persisted usage

Load for a planned CLI/Agent SDK upgrade or persisted resume/storage change. Basic resume-cost tests remain in verify's `verification.md` §2.

## Upgrade preflight

Record exact Agent SDK and bundled CLI pins and planned behavior changes under dependency decisions. Run the Upgrade smoke below. For a Node.js 0.1.x to 0.3 / CLI 2.1.x migration that should preserve the old behaviour, check these options against the chosen release and the app's UI:

- Supply `title` to skip the session-title model call; use `thinking: { type: "disabled" }` when the old app did not expose thinking.
- Restrict built-in tools with an explicit `tools` allowlist, rather than `disallowedTools`; new releases can add tools a denylist permits. Use `tools: []` when none are needed, or, for a UI needing only the legacy todo tool, `["TodoWrite"]` with `CLAUDE_CODE_ENABLE_TASKS=false`.
- For a card-only UI, set `CLAUDE_CODE_TERMINAL_MCP_TOOLS` to the visible-output tool names; review system-message handling for `thinking_tokens` and `session_title_changed` and skip those messages when the UI does not use them.

## Durable storage lifecycle

For persisted usage snapshots, acquire the session's execution slot before reading the baseline and hold it through snapshot save or cleanup. Use `try/finally` with a flag set only after a fresh result snapshot was durably saved: clear the persisted snapshot in `finally` if the run threw, stopped, had no result or the snapshot write failed. Clear it too when crash recovery settles a dangling turn. Apply the lifecycle to every channel using that session store. Keep cleanup failures in the app's existing logging/recovery path so tracking does not change request behaviour; do not release a session for reuse with a known stale baseline.

`CLAUDE_CODE_TERMINAL_MCP_TOOLS` matches tool names, not actions inside a tool. Give each visible-output action its own tool; a tool serving both cards and title changes can make a title-only turn look answered. Where splitting is outside the plan, guard zero-card turns in the app and end them with the planned failure status.

## Upgrade smoke

For a planned Claude Agent SDK upgrade, supplement the offline captures with a real-API smoke through a request-logging proxy using the app's approved development credential mechanism. If credentials or network are unavailable, report the upgrade smoke as not verified and keep the shipping check incomplete. Inspect a new session and a resumed turn for extra title calls, no-visible-output nudges, thinking defaults, new tools and system messages; reconcile actual requests, visible output, tokens and cost with captured events. Follow setup's Install preflight checklist; do not copy provider keys or raw request/response content into the report.

## Storage audit

Claude Agent SDK persistence checks: fixture `result.usage` is per turn while `modelUsage` and `total_cost_usd` are cumulative. Assert the saved snapshot is actually passed as the next baseline, not just the resulting cost (the SDK's same-process cache can hide missing persistence). Use copy-returning store fakes and exercise session-slot contention, crash recovery, thrown/stopped/no-result runs and failed snapshot writes: none leaves a stale durable baseline; a successful run saves a fresh one. Keep the fresh-process cost checks in verify's [capture §2](../../../rudder-ai-events-verify/references/verification.md#2-capture-events).
