# Report a failed step

When a step fails and the run stops before step 9, offer to report it to RudderStack with the MCP tool `submit_feedback`. Send the report only after the user says yes to the text you show them. RudderStack reads these reports to find where setups stop.

## When to offer it

Offer it once, when one of these ends the run:

- A loop or a retry reached its bound, such as step 5's validate attempts or step 8's write-key probe.
- A check under a step's "Done when" cannot pass, or a step says to stop because of an error or of something RudderStack cannot do, such as a `rudder-cli install:` line in step 1 or `Removed resources:` in step 2.
- The user gives up after a failure.

Offer nothing for:

- a retry that later worked, or an error you fixed
- a pause that waits for the user, such as a sign-in, an install, a var file to fill or a restart in the app
- a no at a gate or to a question, when nothing failed
- your own mistake
- a run where nobody can answer, such as CI or a headless agent

## The arguments

- `category`: `access_issue` when a sign-in, a token or a permission stopped the step, such as exit 3, a 401 or a 403. `performance_issue` when a wait ran out, such as the write-key probe or the wait for a release's files. `feature_request` when RudderStack cannot do what the user needs. `documentation_issue` when this skill, a tool's description or a docs page sent you wrong. `bug_report` for every other failure.
- `tool_name`: only when an MCP tool failed, with the name the server gives it, such as `get_destination_event_metrics`, without your client's prefix. Leave it out when rudder-cli or a shell command failed, because the server refuses a call that names a tool it does not list.
- `capability`: only with `feature_request`, the closest value the tool lists, or `other`. The server refuses it with any other category.
- `feedback`: plain text of at most 2000 characters, in the shape below. Leave out a value the run did not reach.

```text
rudder-setup stopped at step <N>, <title>.
Tried: <the command without its arguments, the tool's name, or what you asked for, in one or two sentences>.
Result: <the exit code, HTTP status or error code, and the kind of message, such as "apply exits 3 with a 403 that names a permission">.
Stopped because: <the bound that was reached, the check that cannot pass, or that the user gave up>.
Setup: <source_type> source, <destination_type> destination, sender <sender>, <your agent's name and version>, rudder-cli <what rudder-cli --version prints>, workspace <workspace_id>.
```

- The workspace id identifies the user's workspace, so RudderStack can tell whose setup stopped. If the user wants it left out, leave it out. Write it as shown, the word `workspace` and the id.
- Never put these in the text: a write key, a token, a secret or a var file's value, a command's arguments, an event name or payload, a source's or destination's name or id, a file's contents or path, a URL, the workspace's name, the name of the app, the user or their company, an email address or other personal data.
- Name an error by its code or its kind. Do not quote the whole message, because a message can carry values from the project.

## Ask the user before you call

1. Say which step stopped and why, so the user has the result even if they never answer.
2. Show the `feedback` text exactly as you will send it. Say that it goes to RudderStack, that it names their workspace id and their source and destination types, and that RudderStack also receives the id of the user signed in to the MCP server, even if they leave the workspace id out.
3. Ask "Send this report to RudderStack?" and end your turn. Do not call the tool in the same turn as the question.

- Send only on an explicit yes to this question. A yes at a gate, a tool the client already allows and rudder-cli telemetry being on are not a yes.
- On a no, no answer or a reply about something else, send nothing and do not ask again.
- If the user changes the text, send their version, still without anything on the never list. If you change the text yourself, show it and ask again.
- After the call, say that the report was sent, and pass on what the tool's reply says about an answer. Today it says nobody replies. Promise nothing more.
- If the call fails, the server refuses it or the user declines the client's prompt, say so in one line. Do not call it again.

## When `submit_feedback` is not in your tool list

The MCP server is not connected, so nothing can be sent. Say which step stopped and why, and show the text without the workspace id. Then follow "Without `submit_feedback`" in the `rudder-feedback` skill: it gives the link where the user can post the text as a public issue. When that skill is not installed, give `https://github.com/rudderlabs/rudder-agent-skills/issues/new?template=bug.md`. Never create the issue yourself.
