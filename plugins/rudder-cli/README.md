# rudder-cli

Skills for driving `rudder-cli`: install and sign in, validate specs, preview with dry-run, apply changes, import existing resources into git, manage transformations and reverse ETL, and generate typed tracking code with `rudder-cli typer`.

## What's included

- `rudder-cli-setup`: Installs and authenticates rudder-cli.
- `rudder-cli-workflow`: Validates, previews, and applies RudderStack resource changes via YAML specs.
- `rudder-import-and-evolve`: Imports existing RudderStack workspace resources into YAML files for git-based management.
- `rudder-transformations`: Creates and manages RudderStack transformations and libraries, and tests them against the workspace.
- `rudder-reverse-etl`: Manages reverse ETL SQL models, table sources and connections, previews and imports rETL sources, and runs and checks syncs.
- `rudder-typer-workflow`: Generates type-safe tracking code (Go, Kotlin, Swift or TypeScript) from tracking plans with `rudder-cli typer generate`.

## Install

```
/plugin marketplace add rudderlabs/rudder-agent-skills
/plugin install rudder-cli@rudder-agent-skills
```

To pick single skills instead, or to use another agent such as Cursor, use the Skills CLI: `npx skills add rudderlabs/rudder-agent-skills --skill <skill-name>`.

## Data handling

The plugin ships skills only. It stores no data and sends nothing anywhere itself. `rudder-cli` uses the RudderStack access token you configure (`rudder-cli auth login`, which keeps it in your OS keychain, or `RUDDERSTACK_ACCESS_TOKEN` in CI), so what it can change follows that token.

## Links

- Repository: https://github.com/rudderlabs/rudder-agent-skills
- Homepage: https://github.com/rudderlabs/rudder-iac
- License: MIT
