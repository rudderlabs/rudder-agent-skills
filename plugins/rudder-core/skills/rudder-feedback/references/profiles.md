# Profiles

The `pb` command of RudderStack Profiles and the Profiles MCP server.

## A problem to report

- `pb` fails with a project that matches the documented YAML, and the error names no cause the user can fix.
- `pb` or the Profiles MCP server cannot do what the user needs.
- A Profiles MCP tool fails with correct arguments or returns a wrong result.
- A docs page or an error message pointed at a fix that does not exist.

## Not a problem to report

- A YAML mistake that the `rudder-profiles-debug` skill explains.
- A warehouse error that comes from the user's credentials, grants or SQL.
- A run that needs a newer `pb` than the installed one: update first.

## Evidence

- Version: `pb version`. First line: `Profiles pb <version>: ...`, or `Profiles MCP server: ...`.
- `Tried:` the `pb` subcommand without its arguments, or the tool's name.
- `Result:` the kind of the error and the stage, such as `compile fails on an entity var`.
- `Where:` add `warehouse <snowflake | bigquery | databricks | redshift>` and the model types in use. No model, table, column or schema name.
- With `submit_feedback`: leave `tool_name` out. The Profiles MCP server is a different server, and its tools are not in the list of the RudderStack MCP server.

## Public issues

- The Profiles MCP server: `https://github.com/rudderlabs/profiles-mcp/issues/new/choose`
- `pb`: it has no public repository. Give RudderStack support: `https://www.rudderstack.com/docs/contact-us/`
