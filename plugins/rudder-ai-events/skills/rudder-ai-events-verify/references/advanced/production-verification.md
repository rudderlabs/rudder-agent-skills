# Production verification

Load before retiring legacy events or when a production audit is requested.

## Paired production traffic

Run before a legacy turn-off, on at least two days of production data on the shipped SDK version. Query the warehouse; never state field coverage from SDK docs.

- **Parity:** join each legacy event to its AI equivalent per turn, both ways; compare counts, identity and the values both carry.
- **Coverage:** repeat the [Spec coverage audit](exhaustive-audits.md#spec-coverage) against the deployed code, and list the AI-related legacy events that survive the turn-off with their spec equivalents.
- **Break down by `feature` and surface.** An overall gap (for example, client copies on 83% of answers) can hide an entry point that sends none.
- **Missing data is a finding until the code says otherwise.** When a planned status, action or score has no rows, check the code path exists before calling it "not yet testable".
- **Client against server:** per `interaction_id`, compare client and server `response_status`.

## Field and consumer audit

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

Report observed gaps against the plan and paired legacy fields. Without production access or deployment, report delivery/warehouse checks as unverified. Follow the plan reference's ticket policy.
