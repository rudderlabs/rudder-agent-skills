# RudderStack MCP server

The hosted server at `https://mcp.rudderstack.com/mcp`. Its team reads `submit_feedback` reports.

## A problem to report

- A tool fails with correct arguments, or returns a result that the workspace contradicts.
- No tool does what the user needs: give `feature_request` with the closest `capability`.
- The user's role cannot use a tool, and they cannot grant the permission.
- A call times out or is too slow to use.
- A tool's description or argument help sent you the wrong way.

## Not a problem to report

- A call with wrong arguments that worked after you corrected them.
- The wrong workspace: call `user_details` and pass the right `workspace_id`.
- A sign-in that the user has not finished yet.

## Evidence

- First line: `RudderStack MCP server: ...`. The server has no version to give.
- `Tried:` the tool's name and the names of the arguments, without their values.
- `Where:` add `client <how your client connects: plugin, HTTP server or mcp-remote>`.
- Set `tool_name` to the tool, without your client's prefix.

## When the server is not connected

`submit_feedback` lives on this server, so a server that cannot be reached cannot take the report. Follow the `rudder-mcp-setup` skill first when it is available. If the connection still fails, print the report and give RudderStack support: `https://www.rudderstack.com/docs/contact-us/`. The server has no public repository.
