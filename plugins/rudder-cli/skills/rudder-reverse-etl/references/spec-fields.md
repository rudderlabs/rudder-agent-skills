# rETL spec fields (rudder-cli 2.1.0)

Every spec starts with `version: rudder/v1`, a `kind`, and `metadata.name`. The fields below sit under `spec`. `retl-source-table` and `retl-connections` accept only `rudder/v1`. `retl-source-sql-model` also loads the legacy versions `rudder/0.1` and `rudder/v0.1`; write `rudder/v1` in new specs.

## retl-source-sql-model

| Field | Required | Notes |
|---|---|---|
| `id` | Yes | Local id. Other specs reference it as `#retl-source-sql-model:<id>`. Stored remotely as the source's external id |
| `display_name` | Yes | Name in the RudderStack app. Unique across SQL models and tables in the project, compared without case |
| `description` | No | Free text |
| `sql` | One of `sql`, `file` | The query, inline |
| `file` | One of `sql`, `file` | Path to a `.sql` file, relative to the spec file unless absolute |
| `account_id` | One of `account_id`, `account` | Remote id of the warehouse account |
| `account` | One of `account_id`, `account` | `#account:<id>`, a reference to an `account` spec in the project |
| `primary_key` | Yes | Column that identifies a row |
| `source_definition` | Yes | `postgres`, `redshift`, `snowflake`, `bigquery`, `mysql`, `databricks`, `trino` or `maxcompute`. Cannot change after create |
| `enabled` | No | Defaults to `true` |

## retl-source-table

One flat shape for warehouse tables and s3 buckets. `source_definition` decides which fields apply.

| Field | Warehouse table | s3 | Notes |
|---|---|---|---|
| `id` | Required | Required | Referenced as `#retl-source-table:<id>` |
| `display_name` | Required | Required | Same uniqueness rule as SQL models |
| `account_id` or `account` | One required | One required | As for SQL models. An s3 account is not one the CLI manages, so name it with `account_id` |
| `source_definition` | Required | `s3` | The SQL model values plus `s3`. Cannot change after create |
| `primary_key` | Required | Rejected | |
| `schema` | Required | Rejected | Cannot change while a connection syncs from the source |
| `table` | Required | Rejected | Same as `schema` |
| `bucket_name` | Rejected | Required | |
| `object_prefix` | Rejected | Required | Non-empty |
| `enabled` | Optional | Optional | Defaults to `true` |

There is no `description` field. For `maxcompute`, `schema` and `table` cannot contain a backtick, a dot or a NUL byte.

An s3 source, validated:

```yaml
version: rudder/v1
kind: retl-source-table
metadata:
  name: events-bucket
spec:
  id: events-bucket
  display_name: Daily Events Export
  account_id: 2abcDEF0123456789xyzS3ACCT
  source_definition: s3
  bucket_name: acme-events
  object_prefix: daily/
  enabled: false
```

## Accounts

An `#account:<id>` reference needs an `account` spec with that `id` in the project. The CLI manages three warehouse account definitions:

| `account_definition_name` | Backs `source_definition` | Required config keys | Secret keys |
|---|---|---|---|
| `SOURCE_POSTGRES` | `postgres` | `host`, `dbname`, `user`, `port`, `sslMode` | `password` |
| `SOURCE_SNOWFLAKE` | `snowflake` | `account`, `dbname`, `warehouse`, `user`, `authenticationType` | `password`, `privateKey`, `privateKeyPassphrase` |
| `SOURCE_BIGQUERY` | `bigquery` | `project` | `credentials` |

Write every secret as a `'{{ .NAME }}'` reference. For other warehouses, use `account_id` with the id from `rudder-cli workspace accounts list --json`. `validate` treats a raw `account_id` as opaque and does not check it.

## retl-connections

`spec.connections` is a list. Each entry:

| Field | Required | Notes |
|---|---|---|
| `id` | Yes | Local id, stored remotely as the connection's external id |
| `source` | Yes | `#retl-source-sql-model:<id>` or `#retl-source-table:<id>` |
| `destination` | Yes | `#destination:<id>` |
| `enabled` | No | Defaults to `true` |
| `config` | Yes | See below. An unknown key under `config` is an error, so a typo fails validate |

`config` fields:

| Field | Required | Notes |
|---|---|---|
| `sync_behaviour` | Yes | `upsert`, `mirror` or `full`. Which of them a connection may use depends on the flow and both endpoints. Cannot change after create |
| `schedule` | Yes | See schedules |
| `identifiers` | Yes, at least one | List of `{from, to}`. `from` is a column name |
| `mappings` | Per flow | List of `{from, to}`. Required on the JSON mapper flow |
| `constants` | No | List of `{key, value}`, JSON mapper flow only. `key` cannot be `context.mappedToDestination` |
| `event` | No | JSON mapper flow only. `type` is `identify` or `track`; set at most one of `name` and `name_column`. Cannot change after create |
| `object` | No | Destination object name for object mapping. Not empty, no leading or trailing whitespace. Cannot change after create |
| `cursor_column` | No | Column for incremental reads. Only with `sync_behaviour: upsert`. Cannot change after create |
| `sync_settings` | No | See below. Not allowed for `s3` sources |
| `destination_config` | Per flow | From 2.2.0. Names the target of a `customerio` or `customerio_audience` connection. See below. Cannot change after create |

A column name (`from`, `cursor_column`, `name_column`) matches `^[A-Za-z_][\w$.]*$`.

### destination_config

From rudder-cli 2.2.0. The destination-specific flow requires it, and no other flow accepts it. Each destination takes exactly one field:

| Destination type | Field | Rules |
|---|---|---|
| `customerio_audience` | `audience_id` | Required. Positive integer, the id of an existing Customer.io manual segment. `object` is not allowed |
| `customerio` | `object` | Required. Any Customer.io object name, not empty and without leading or trailing whitespace. `audience_id` is not allowed |

### Schedules

| `type` | Field | Rules |
|---|---|---|
| `basic` | `every_minutes` | Required integer, at least 5 |
| `cron` | `cron_expression` | Required. Five fields, evaluated in UTC, at least 5 minutes between consecutive runs |
| `manual` | none | Takes no other field |

A field that belongs to another type is an error, for example `cron_expression` on a `basic` schedule. Six- and seven-field cron expressions and Quartz extensions fail. A `CRON_TZ=` or `TZ=` prefix gives a warning, because the CLI cannot evaluate it and the backend stores it unparsed.

### sync_settings

| Field | Backend default |
|---|---|
| `sync_logs.enabled` | `true` |
| `sync_logs.retention_days` | 30 |
| `sync_logs.snapshots_to_retain` | 5 |
| `failed_keys.retry` | `true` |

Leave out any field to keep its default. A block that spells out exactly the defaults is the same connection as no block. Deleting the block resets the stored settings to these defaults on the next apply.

### Flows

| Flow | Selected when | `object` | Identifiers | `mappings` | `constants`, `event` | `sync_behaviour` |
|---|---|---|---|---|---|---|
| JSON mapper | Destination has no visual mapper v2 and `object` is absent | Absent | Each `to` is `user_id` or `anonymous_id` | Required; no `to` of `user_id` or `anonymous_id` | Allowed | `upsert`, `full` |
| Object mapping | Destination supports the visual mapper and `object` is set | Required | Exactly one | No `to` of `user_id` or `context.externalId[0].id` | Rejected | `upsert`, `full` |
| Visual mapper v2 | Destination declares visual mapper v2 | Rejected | One or more | Optional | Rejected | `mirror` possible |
| Destination-specific (from 2.2.0) | Destination is `customerio` or `customerio_audience` and `destination_config` is set | Rejected; `destination_config` names the target | `customerio_audience`: exactly one. Each `to` is a Customer.io field, with no reserved target | Optional | Rejected, and `cursor_column` is rejected too | `customerio_audience`: `mirror`. `customerio`: `upsert` or `mirror` |

Setting `object` on a destination without the visual mapper is an error. In rudder-cli 2.1.0, Customer.io and Customer.io Audience destinations run a destination-specific flow, which the CLI refuses. From 2.2.0 it supports the flow. A `customerio` connection with neither `destination_config` nor `object` is a legacy JSON mapper connection. The CLI imports and updates it but refuses to create one.

### Source warehouse limits

| `source_definition` | `sync_behaviour` values | SQL model | `sync_settings` |
|---|---|---|---|
| `postgres`, `redshift`, `snowflake`, `bigquery`, `mysql`, `databricks`, `trino` | `upsert`, `mirror`, `full` | Yes | Yes |
| `maxcompute` | `upsert` | Yes | Yes |
| `s3` | `upsert` | No | No |

The accepted `sync_behaviour` is what the warehouse, the destination and the flow all allow.

### Destination rules

- The destination type must accept warehouse sources. Google Ads (`googleads`), for one, accepts web sources only.
- The destination config must carry the keys a warehouse source needs. Facebook Pixel needs `access_token`, for example. `rudder-cli docs destination <type>` prints a type's keys and connection modes, offline.
- A destination needs no `connection_mode.warehouse` entry for a rETL connection.
- A destination receives from one rETL source, and not from an event stream source as well. From 2.2.0, a `customerio` or `customerio_audience` destination may receive from several rETL sources, but still not from an event stream source.
- A source and destination pair appears once across all connection files.
