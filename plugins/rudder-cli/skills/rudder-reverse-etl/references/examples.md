# rETL examples (rudder-cli 2.1.0)

Each block below passed `rudder-cli validate` with rudder-cli 2.1.0 and no experimental flag.

## End-to-end project

One Postgres account backs a SQL model and a table source. The SQL model feeds an HTTP destination through the JSON mapper. The table feeds Amplitude through object mapping, paused with `enabled: false` until the user turns it on.

```
retl-project/
  account.yaml
  models.yaml
  sql/active-users.sql
  tables.yaml
  webhook.yaml
  amplitude.yaml
  connections.yaml
  secrets.vars.yaml      # git-ignored
```

`account.yaml`:

```yaml
version: rudder/v1
kind: account
metadata:
  name: prod-postgres
spec:
  id: prod-postgres
  name: Production Postgres
  account_definition_name: SOURCE_POSTGRES
  config:
    host: db.internal
    dbname: analytics
    user: rudder
    port: "5432"
    sslMode: require
    password: '{{ .PG_PASSWORD }}'
```

`models.yaml`:

```yaml
version: rudder/v1
kind: retl-source-sql-model
metadata:
  name: active-users
spec:
  id: active-users
  display_name: Active Users
  account: "#account:prod-postgres"
  source_definition: postgres
  primary_key: user_id
  file: sql/active-users.sql
```

`sql/active-users.sql`:

```sql
SELECT user_id, email, plan, updated_at
FROM analytics.users
WHERE last_seen_at > now() - interval '30 days'
```

`tables.yaml`:

```yaml
version: rudder/v1
kind: retl-source-table
metadata:
  name: customers-table
spec:
  id: customers-table
  display_name: Customers
  account: "#account:prod-postgres"
  source_definition: postgres
  primary_key: customer_id
  schema: analytics
  table: customers
```

`webhook.yaml`:

```yaml
version: rudder/v1
kind: destination
metadata:
  name: users-webhook
spec:
  id: users-webhook
  display_name: Users Webhook
  type: http
  enabled: true
  definition_version: 1
  config:
    api_url: "https://example.com/rudder/users"
    auth: noAuth
    method: POST
    format: JSON
```

`amplitude.yaml`:

```yaml
version: rudder/v1
kind: destination
metadata:
  name: product-amplitude
spec:
  id: product-amplitude
  display_name: Product Amplitude
  type: am
  enabled: true
  definition_version: 1
  config:
    api_key: '{{ .AMPLITUDE_API_KEY }}'
    residency_server: standard
```

`connections.yaml`:

```yaml
version: rudder/v1
kind: retl-connections
metadata:
  name: warehouse-syncs
spec:
  connections:
    # JSON mapper: the http destination has no visual mapper and no object is set.
    - id: active-users-to-webhook
      source: "#retl-source-sql-model:active-users"
      destination: "#destination:users-webhook"
      config:
        sync_behaviour: upsert
        schedule:
          type: basic
          every_minutes: 60
        identifiers:
          - from: user_id
            to: user_id
        mappings:
          - from: email
            to: traits.email
        constants:
          - key: traits.origin
            value: warehouse
        event:
          type: track
          name: User Synced
    # Object mapping: Amplitude supports the visual mapper and object is set.
    - id: customers-to-amplitude
      source: "#retl-source-table:customers-table"
      destination: "#destination:product-amplitude"
      enabled: false
      config:
        object: users
        sync_behaviour: full
        schedule:
          type: manual
        identifiers:
          - from: customer_id
            to: user_id
        mappings:
          - from: email
            to: email
        sync_settings:
          sync_logs:
            retention_days: 7
          failed_keys:
            retry: false
```

`secrets.vars.yaml`. The user fills in the values; git-ignore the file first:

```yaml
# secrets.vars.yaml (git-ignored)
PG_PASSWORD: 'value-goes-here'
AMPLITUDE_API_KEY: 'value-goes-here'
```

Check it offline, from the project directory:

```bash
rudder-cli validate -l ./ --var-file secrets.vars.yaml
rudder-cli retl-sources validate active-users -l ./ --var-file secrets.vars.yaml
rudder-cli retl-sources validate customers-table -l ./ --var-file secrets.vars.yaml
```

Then, signed in and with the user's agreement, preview and plan:

```bash
rudder-cli retl-sources preview customers-table -l ./ --var-file secrets.vars.yaml --json --limit 5
rudder-cli apply --dry-run -l ./ --var-file secrets.vars.yaml
```

`apply` creates the account first, because both sources reference it, and connects the sources once both endpoints exist. The table preview resolves `#account:prod-postgres` against the workspace, so it fails until the account has been applied.

## What an imported SQL model looks like

`rudder-cli import retl-sources -i orders-model -r <remote-id>` writes a spec like this. `metadata.import` ties the local id to the remote source, and the first apply claims that source instead of creating a new one. Do not edit the block.

```yaml
version: rudder/v1
kind: retl-source-sql-model
metadata:
  name: orders-model
  import:
    workspaces:
      - workspace_id: 2exampleWorkspaceID000000000
        resources:
          - urn: retl-source-sql-model:orders-model
            remote_id: 2exampleRemoteSourceID000000
spec:
  id: orders-model
  display_name: Orders
  description: ""
  account_id: 2abcDEF0123456789xyzACCOUNT
  primary_key: order_id
  source_definition: snowflake
  enabled: true
  sql: SELECT order_id, user_id, total FROM ANALYTICS.ORDERS
```
