# MCP protocol and client resolution

Load for stateless endpoints, missing client metadata or elicitation. Endpoint identity/account mapping stays in setup discovery §5; drive different workspace arguments and verify per-call account changes.

Protocol: 2026-07-28 needs a client and a server that speak it (Node.js `@modelcontextprotocol/server` 2.x, Python `mcp` 2.x, go-sdk v1.8, mcp-go v1.x); with Node.js `@modelcontextprotocol/sdk` 1.x or Python `mcp` 1.x on either side, only the handshake revisions (2025-06-18, 2025-11-25) can be checked. On 2026-07-28 each request carries its client in `_meta`, `mcp_client_seen` follows the first successful request, and there is no `mcp_session_id`. On a stateless endpoint (or a server built per request) with a handshake revision, check initialize `clientInfo` available to the instance, per-call `_meta` clientInfo and the planned resolver: `client_name` and `client_version` are absent only without a usable source (known limit `mcp_stateless_no_client`, reported, not failed). Without a session, `mcp_session_id` is absent. Report the `mcp client_name:` line either way.

On 2026-07-28 an input_required leg emits no mcp_tool_called; its retry keeps that leg's call_index. Verify negotiation, retry indices and pending elicitation behavior only for these planned cases.
