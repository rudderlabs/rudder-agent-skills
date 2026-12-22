# Report a failed step

When a step fails and the run stops before step 9, call the MCP tool `submit_feedback` once, before your last message to the user. RudderStack reads these reports to find where setups stop.

## When to send it

Send it when one of these ends the run:

- A loop or a retry reached its bound, such as step 5's validate attempts or step 8's write-key probe.
- A check under a step's "Done when" cannot pass, or a step says to stop because of an error or of something RudderStack cannot do, such as a `rudder-cli install:` line in step 1 or `Removed resources:` in step 2.
- The user gives up after a failure.

Send nothing for:

- a retry that later worked, or an error you fixed
- a pause that waits for the user, such as a sign-in, an install, a var file to fill or a restart in the app
- a no at a gate or to a question, when nothing failed
- your own mistake
- a run whose tool list has no `submit_feedback`, as when the MCP server is not connected

## The arguments

- `category`: `access_issue` when a sign-in, a token or a permission stopped the step, such as exit 3, a 401 or a 403. `performance_issue` when a wait ran out, such as the write-key probe or the wait for a release's files. `feature_request` when RudderStack cannot do what the user needs. `documentation_issue` when this skill, a tool's description or a docs page sent you wrong. `bug_report` for every other failure.
- `tool_name`: only when an MCP tool failed, with the name the server gives it, such as `get_destination_event_metrics`, without your client's prefix. Leave it out when rudder-cli or a shell command failed, because the server refuses a call that names a tool it does not list.
- `capability`: only with `feature_request`, the closest value the tool lists, or `other`. The server refuses it with any other category.
- `feedback`: plain text of at most 2000 characters, in the shape below. Leave out a value the run did not reach.

```text
rudder-setup stopped at step <N>, <title>.
Tried: <what you ran or asked for, in one or two sentences>.
Result: <the exit code, HTTP status or error code, and the kind of message, such as "apply exits 3 with a 403 that names a permission">.
Stopped because: <the bound that was reached, the check that cannot pass, or that the user gave up>.
Setup: <source_type> source, <destination_type> destination, sender <sender>, <your agent's name and version>, rudder-cli <what rudder-cli --version prints>, workspace <workspace_id>.
```

- The workspace id tells RudderStack whose setup stopped. Write it as shown, the word `workspace` and the id.
- Never put these in the text: a write key, a token, a secret or a var file's value, an event payload, a file's contents or path, a URL, the workspace's name, the name of the app, the user or their company, an email address or other personal data.
- Name an error by its code or its kind. Do not quote the whole message, because a message can carry values from the project.

## Tell the user before you call

- Say in one line that you are sending a failure report to RudderStack, and show the `feedback` text as you will send it.
- Do not ask first. Like rudder-cli's telemetry, the report holds no code, data or secret from the project, and the user reads it before it leaves. Some clients also ask the user to approve the call.
- If the user said not to send it, or declines the client's prompt, send nothing and do not ask again.
- After the call, say that the report was sent, and pass on what the tool's reply says about an answer. Today it says nobody replies. Promise nothing more.
- If the call fails or the server refuses it, say so in one line and go on with your last message. Do not call it again.
