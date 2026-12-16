# Exhaustive coverage audits

Load when requested or when changing spec-coverage/persistence mechanisms.

## Spec coverage

for each planned surface, every spec event that fits something the app already does is sent or listed under `## Decisions and open questions`, found by reading the code, not the capture: a wait for user input or approval calls `pause()`; a stored verdict or rating sends `trackScore`; a hosted MCP server is wrapped; a suggestion list, copy button, regenerate control, answer link, assistant panel open/close or thread create/switch sends its client event; attached context sends `context_item_count`/`context_item_types`. Check every AI-related legacy event the app sends, not only those behind the legacy switch: one with a spec equivalent and no AI event is a FAIL

## Persistence

For Claude usage storage, load instrument's [advanced/claude-agent.md](../../../rudder-ai-events-instrument/references/advanced/claude-agent.md) Storage audit.
