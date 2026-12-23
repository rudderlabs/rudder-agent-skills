# rETL failure messages and fixes (rudder-cli 2.1.0)

`validate` prints each finding as `error[<rule-id>]: <message>` or `warning[<rule-id>]: <message>`, followed by the file and line. Errors exit 2. Warnings alone exit 0. Quoted text is the message as 2.1.0 prints it; `<...>` marks a value from your spec.

## SQL model and table sources

| Message | Fix |
|---|---|
| `'primary_key' is required` | Add the column that identifies a row |
| `'sql' is required when 'file' is not specified` | Add `sql` or `file` |
| `'sql' and 'file' cannot be specified together` | Keep one |
| `reading SQL file <file> (resolved to <path>): ... no such file or directory` | The `file` path is relative to the spec file. Fix the path or create the file |
| `'account_id' is required when 'account' is not specified` | Add `account: "#account:<id>"` or `account_id` |
| `'account_id' and 'account' cannot be specified together` | Keep one |
| `account '<id>' not found in the project; reference an account spec in the project, or set account_id instead` | Add the `account` spec, fix the id, or use `account_id` with the remote id |
| `account '<id>' is a '<type>' account (<DEFINITION>) and cannot back source_definition '<definition>'` | Point at an account of the right warehouse, or fix `source_definition` |
| `'source_definition' must be one of [postgres redshift snowflake bigquery mysql databricks trino maxcompute]` | Use a listed value. Table sources also take `s3` |
| `duplicate display_name '<name>' (case-insensitive match with '<other>') within kind 'retl-source-sql-model'` | Rename one. Between a model and a table the message ends `across RETL sources` |
| `'table' is required unless 'source_definition' is s3` | Add `table`. `schema` and `primary_key` give the same message |
| `'object_prefix' is required when 'source_definition' is s3` | Add a non-empty prefix. `bucket_name` gives the same message |
| `'primary_key' is not allowed when 'source_definition' is s3` | Remove it, with `schema` and `table` |
| `'table' cannot be empty or contain a backtick, a dot or a NUL byte for source_definition maxcompute` | Put the schema in `schema` and the bare table name in `table` |
| `resource with external id '<id>' not found in project` (exit 1) | `retl-sources validate` or `preview` got an id that no SQL model or table in `-l` has. Check the `id` and the `-l` path |

## Connection spec shape

| Message | Fix |
|---|---|
| `unknown field "<name>"` | A misspelt key, such as `sync_behavior`. Use the spelling in `spec-fields.md` |
| `'sync_behaviour' is required` | Add it. Often appears with an `unknown field` for the misspelling |
| `'source' is invalid: must be of pattern #retl-source-sql-model:<id> or #retl-source-table:<id>` | Start the reference with `#` and the kind |
| `'source' must reference a rETL source (#retl-source-sql-model:<id> or #retl-source-table:<id>), got a 'event-stream-source' reference` | A rETL connection takes a rETL source. Event stream connections use the `event-stream-connections` kind |
| `'every_minutes' must be greater than or equal to 5` | Raise it to 5 or more |
| `'every_minutes' is required when 'type' is basic` | Add `every_minutes`, or change `type` |
| `'cron_expression' is not allowed when 'type' is basic` | Use `type: cron`, or remove `cron_expression` |
| `'cron_expression' is not valid: consecutive syncs have a 2-minute gap; the minimum supported interval is 5 minutes` | Space the runs at least 5 minutes apart, for example `*/5 * * * *` |
| `'cron_expression' is not valid: six-field expressions (leading seconds field) are not supported; use the five-field minute hour day-of-month month day-of-week form` | Drop the seconds field |
| `'cron_expression' is not valid: minute field "70": 70 is out of range 0-59` | Fix the field. Other out-of-range fields give the same shape |
| `'cursor_column' is not allowed unless 'sync_behaviour' is upsert` | Remove `cursor_column`, or use `upsert` |
| `'sync_behaviour' must be one of [upsert mirror full]` | Use one of the three |
| `'from' is not valid: must be a column name matching ^[A-Za-z_][\w$.]*$` | Use the column name as the warehouse returns it, without hyphens or spaces |
| `'key' must not equal 'context.mappedToDestination'` | The backend writes that key itself. Pick another key |
| `'name' and 'name_column' cannot be specified together` | Keep one in `event` |
| `'object' is not valid: must not be empty or have leading or trailing whitespace` | Remove `object` for the JSON mapper, or give the exact object name |

## Connection project checks

| Message | Fix |
|---|---|
| `rETL source '<id>' not found in the project` | Add the source spec or fix the reference id |
| `destination '<id>' not found in the project` | Add the destination spec, or run `rudder-cli import workspace` to adopt an existing one |
| `source '<source>' and destination '<destination>' are connected more than once in the project` | Keep one entry per pair, across all connection files |
| `destination '<id>' is also connected to rETL source '<other>' in this project; a destination can only receive from one rETL source` | Give each source its own destination |
| `destination '<id>' is also connected to event stream source '<other>' in this project; a destination cannot receive from both event stream and rETL sources` | Use a separate destination for the rETL sync |
| `destination '<id>' (type '<type>') does not accept rETL sources: source type 'warehouse' is not among supported source types: <types>` | Pick a destination type that accepts warehouse sources |
| `destination '<id>' config is missing fields required to connect a 'warehouse' source: <keys>` | Add the keys to the destination config. `rudder-cli docs destination <type>` lists them |
| `destination type '<type>' is not supported; supported types: ...` | The type is unknown to this CLI or needs an experimental flag. The audience types `fb_custom_audience`, `google_adwords_remarketing_lists` and `iterable_audience` give this error, and their connections are unsupported from a spec in 2.1.0. `customerio_audience` gives it too before 2.4.0, so upgrade the CLI |
| `destination api type "<TYPE>" uses a destination-specific rETL flow, which is not supported` | rudder-cli 2.1.0 only, for `customerio` and `customerio_audience` destinations. Manage the connection outside the CLI, or use a CLI from 2.2.0 and see "Customer.io connections" below |
| `'object' is not allowed: destination api type "<TYPE>" does not support object mapping` | Remove `object`. The connection runs the JSON mapper |
| `'to' is not valid: a JSON mapping identifier must target 'user_id' or 'anonymous_id'` | Set the identifier's `to` to one of the two. Move other fields to `mappings` |
| `'mappings' is required with JSON mapping` | Add at least one mapping |
| `'to' is not valid: mapping to '<target>' is reserved for identifiers` | Move it to `identifiers`. A mapping there would diff on every apply |
| `object mapping supports a single identifier, found <n>` | Keep one identifier |
| `'constants' is not allowed with object mapping` | Remove `constants`. `event` gives the same message |
| `'sync_behaviour' must be one of [upsert full] for source definition '<definition>' and destination '<id>' on JSON mapping` | Use a listed value. `mirror` works only on the visual mapper v2 flow |
| `source definition '<definition>' and destination '<id>' share no sync behaviour on <flow>; the connection cannot sync` | The pair cannot sync on this flow. Change the flow (add or remove `object`) or the destination |
| `'sync_settings' is not allowed: source definition 's3' does not support sync settings` | Remove `sync_settings` |

## Customer.io connections (from 2.2.0)

These rows come from the rudder-cli source for 2.2.0, not from a 2.1.0 run. `"CUSTOMERIO_AUDIENCE"` and `"CUSTOMERIO"` are the destination's API type.

| Message | Fix |
|---|---|
| `'destination_config' is required for destination api type "CUSTOMERIO_AUDIENCE": set 'audience_id'` | Add `destination_config` with `audience_id`. A `customerio` connection gives the same message ending `set 'object'` |
| `'audience_id' is required for destination api type "CUSTOMERIO_AUDIENCE"` | Add `audience_id` under `destination_config` |
| `'object' is not allowed for destination api type "CUSTOMERIO_AUDIENCE", which takes 'audience_id'` | Remove `object` from `destination_config`. A `customerio` connection gets the same shape of message about `audience_id` |
| `'audience_id' must be greater than or equal to 1` | Use the positive integer id of a Customer.io manual segment. A fraction gives `'audience_id' is not valid: expected an integer, got 1.5` |
| `destination api type "CUSTOMERIO_AUDIENCE" supports a single identifier, found <n>` | Keep one entry under `identifiers` |
| `'object' is not allowed with a destination-specific flow; set the target under 'destination_config'` | Move the object into `destination_config`. `constants`, `event` and `cursor_column` give the same shape, for example `'constants' is not allowed with a destination-specific flow` |
| `'sync_behaviour' must be one of [mirror] for source definition '<definition>' and destination '<id>' on the destination-specific flow` | Use `mirror` for a Customer.io Audience destination |
| `'destination_config' is not allowed: destination api type "<TYPE>" does not run a destination-specific rETL flow` | Remove `destination_config`. Only `customerio` and `customerio_audience` take it |
| `'destination_config' is missing: a new connection to destination api type "CUSTOMERIO" needs 'object' under 'destination_config'; ...` | `customerio` only. Without `destination_config` the spec reads as a legacy JSON mapper connection, which the CLI cannot create. Add `destination_config.object` |
| `destination api type "CUSTOMERIO": customerio destinations create destination-specific connections only; add destination_config.object ...` | `apply`, `customerio` only. Same fix as the row above |

A 403 from the API on the account or the version 2 destination means the workspace has no access to them yet. See `accounts-and-destinations.md` in `rudder-cli-workflow`.

## Warnings

| Message | Fix |
|---|---|
| `connection '<id>' is enabled but its source '<source>' is disabled; the connection will not sync` | Enable the source, or set `enabled: false` on the connection. The destination form reads `its destination '<id>' is disabled` |
| `'cron_expression' could not be checked locally: timezone directives such as "CRON_TZ=..." are not supported; expressions are evaluated in UTC; ...` | Convert the schedule to UTC and drop the prefix, or ask the user to confirm the schedule |
| `secret key "<key>" must hold only a variable reference with no default, such as '{{ .<NAME> }}'; ...` | Move the secret to a var file and write `'{{ .<NAME> }}'` |

## Load, preview, import and apply

| Message | When | Fix |
|---|---|---|
| `error[project/var-substitution]: undefined variable "<NAME>"` | Any command that loads the project | Pass `--var-file` or set `RUDDER_<NAME>` |
| ``account "<id>" is referenced but does not exist in the workspace yet; run `rudder-cli apply` first, or set account_id to preview against an existing account`` | `retl-sources preview` | Apply the account first, or preview with `account_id` |
| `--limit must be between 1 and 100, got <n>` | `retl-sources preview` | Pass 1 to 100. The check is from 2.4.0 |
| `preview request failed: <reason>` | `retl-sources preview` | The reason comes from RudderStack or the warehouse. Check the account's host, credentials and permissions, then the query or table name |
| `preview is not supported for s3 table sources` | `retl-sources preview` | An s3 source has no query. Skip the preview |
| `source <remote-id> is not a SQL model (type: <type>)` | `import retl-sources` | The command imports SQL models only. Use `import workspace` for tables |
| `SQL directory does not exist: <dir>` | `import retl-sources -s` | Create the directory first |
| `cannot update rETL connection config that is immutable:` followed by `sync_behaviour is immutable ("<old>" -> "<new>"); delete and recreate the connection to apply it` | `apply` and `apply --dry-run` | Same for `cursor_column`, `object` and `event`, and from 2.2.0 for `destination_config`. Revert the field, or delete the connection in one apply and recreate it in the next |
| `table "<old>" -> "<new>" cannot be changed while the source is connected to a destination (connections: <ids>); delete the connection first, or create a new source for the new table` | `apply` and `apply --dry-run` | Same for `schema`. Delete the connection first, or add a new table source |
| `updating table source <id>: source_definition cannot be changed from "<old>" to "<new>"` | `apply` | Create a new source with the new definition |
| `source definition name cannot be changed` | `apply` on a SQL model | Same fix |
| `deleting RETL source: ...: connections this run is not managing are never removed with it. Delete them in the workspace first` | `apply` that removes a source | A connection outside the project still uses the source. Delete it in the RudderStack app, or adopt it with `import workspace` |

## Syncs (from 2.4.0)

| Message | Exit | Fix |
|---|---|---|
| `no rETL connection with external id "<id>" in this workspace` | 1 | Pass the connection's `id` from the spec. Check that it was applied, and that `workspace info` shows the right workspace |
| `sync <run-id> failed: <n> rows failed` | 1 | The run finished and dropped rows. The CLI gives the count, not the rows |
| `sync <run-id> aborted: <reason>` | 1 | The run died. Fix the reason. `task cancelled` means someone stopped it |
| `sync <run-id> did not finish within <timeout>; it is still running` | 1, or 4 when the last status check failed | The run keeps going. Follow it with `syncs view` |
| `... http status code: 409, error code: '', error: 'Job already running'` | 4 | A run is in progress. Follow it with `syncs list`, then start yours |
| `run "<run-id>" is not in the history of rETL connection "<id>"; it may have just started: ...` | 4 | Wait and check again if you just started it. Otherwise check the run id |
| `run "<run-id>" is not among the latest <n> runs of rETL connection "<id>"; it may be older, or have just started: ...` | 4 | Same check. For an older run, page back with `syncs list <id> --limit 100 --page 2` |
