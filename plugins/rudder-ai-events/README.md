# rudder-ai-events

Skills for adding RudderStack AI events to an existing app with the Node.js, Python, Go or .NET SDK: find the AI surfaces, plan them in an `ai-events.md` file, add the instrumentation, and verify the events locally.

## What's included

- `rudder-ai-events-instrument`: Adds RudderStack AI events code from an approved ai-events.md plan: installs @rudderstack/ai, rudderstack-ai, ai-sdk-go or RudderStack.AI, wraps model clients and MCP servers, opens interactions and tasks, wires feedback and browser events.
- `rudder-ai-events-setup`: Onboards an app to RudderStack AI events, including moving existing RudderStack LLM, chat or agent events to them: discovers chat, agent, browser and MCP surfaces and drafts ai-events.md.
- `rudder-ai-events-verify`: Verifies RudderStack AI events locally and checks a move from existing RudderStack events: validates captures against the v0.4 schema, joins, switches and legacy events.

## Install

```
/plugin marketplace add rudderlabs/rudder-agent-skills
/plugin install rudder-ai-events@rudder-agent-skills
```

For another agent such as Grok Build or Codex, use the Skills CLI. Replace `<agent>` with the agent's ID, for example `claude-code`, `cursor` (Grok Build) or `codex`:

```bash
npx skills add rudderlabs/rudder-agent-skills \
  --skill rudder-ai-events-setup \
  --skill rudder-ai-events-instrument \
  --skill rudder-ai-events-verify \
  -a <agent> -g -y
```

## Data handling

The plugin ships skills only. It stores no data and sends nothing anywhere itself. The instrumentation it adds to your app sends events with the write key and data plane URL you configure. The skills tell your agent not to paste keys into chat or commit them.

## Links

- Repository: https://github.com/rudderlabs/rudder-agent-skills
- .NET SDK: https://www.rudderstack.com/docs/ai-features/ai-events-sdk/dotnet/ (NuGet `RudderStack.AI` and its OpenAI, Extensions.AI and ModelContextProtocol integrations, 0.19.1)
- Homepage: https://www.rudderstack.com/
- License: MIT
