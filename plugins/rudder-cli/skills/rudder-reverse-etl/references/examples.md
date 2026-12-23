# rETL examples (rudder-cli 2.1.0)

Each block below passed `rudder-cli validate` with rudder-cli 2.1.0 and no experimental flag, except the Customer.io Audience project. That project needs rudder-cli 2.4.0 or later.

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

Then, signed in and with the user's agreement, preview and plan. The preview needs `prod-postgres` in the workspace already. If the account is new, first apply the project without the new connections and without any destination that was never applied. Keep every spec that was already applied, because `apply` deletes managed resources that have no spec:

```bash
rudder-cli retl-sources preview customers-table -l ./ --var-file secrets.vars.yaml --json --limit 5
rudder-cli apply --dry-run -l ./ --var-file secrets.vars.yaml
```

`apply` creates the account first, because both sources reference it, and connects the sources once both endpoints exist. After the apply, and with the user's agreement, test one connection (rudder-cli 2.4.0 or later). Its first sync sends every row of the source:

```bash
rudder-cli retl-connections sync active-users-to-webhook
```

## Customer.io Audience project

For rudder-cli 2.4.0 or later. This project syncs one Postgres table into an existing Customer.io manual segment. Add it to the project above, which already holds the `prod-postgres` account. The `audience_id` is the id of an existing Customer.io manual segment. The CLI does not create the segment, so replace `12345` with the real id.

Version 2 and the account definition roll out per workspace. A workspace without access gets a 403 from the API on `apply`.

```
audience-project/
  customerio-account.yaml
  customerio-destination.yaml
  audience-table.yaml
  audience-connection.yaml
  secrets.vars.yaml      # git-ignored
```

`customerio-account.yaml`. `apply` creates this account, and its two secrets show under "Always re-applied" in every dry run:

```yaml
version: rudder/v1
kind: account
metadata:
  name: customerio-audience-account
spec:
  id: customerio-audience-account
  name: Customer.io Audience (prod)
  account_definition_name: DESTINATION_CUSTOMERIO_AUDIENCE_API_KEY
  config:
    siteId: '{{ .CUSTOMERIO_SITE_ID }}'
    region: US
    apiKey: '{{ .CUSTOMERIO_TRACK_API_KEY }}'
    appApiKey: '{{ .CUSTOMERIO_APP_API_KEY }}'
```

`customerio-destination.yaml`. Version 2 has no inline keys and no `region`:

```yaml
version: rudder/v1
kind: destination
metadata:
  name: customerio-audience-prod
spec:
  id: customerio-audience-prod
  display_name: Customer.io Audience Production
  type: customerio_audience
  enabled: true
  definition_version: 2
  config:
    rudder_account_id: "#account:customerio-audience-account"
    connection_mode:
      warehouse: cloud
```

`audience-table.yaml`:

```yaml
version: rudder/v1
kind: retl-source-table
metadata:
  name: audience-members-table
spec:
  id: audience-members-table
  display_name: Audience Members
  account: "#account:prod-postgres"
  source_definition: postgres
  primary_key: email
  schema: analytics
  table: audience_members
```

`audience-connection.yaml`:

```yaml
version: rudder/v1
kind: retl-connections
metadata:
  name: audience-syncs
spec:
  connections:
    - id: members-to-customerio-audience
      source: "#retl-source-table:audience-members-table"
      destination: "#destination:customerio-audience-prod"
      config:
        sync_behaviour: mirror
        schedule:
          type: basic
          every_minutes: 30
        identifiers:
          - from: email
            to: email
        destination_config:
          audience_id: 12345
```

`secrets.vars.yaml` gains three entries. The user fills in the values:

```yaml
# secrets.vars.yaml (git-ignored)
CUSTOMERIO_SITE_ID: 'value-goes-here'
CUSTOMERIO_TRACK_API_KEY: 'value-goes-here'
CUSTOMERIO_APP_API_KEY: 'value-goes-here'
```

Check it offline, then plan:

```bash
rudder-cli validate -l ./ --var-file secrets.vars.yaml
rudder-cli apply --dry-run -l ./ --var-file secrets.vars.yaml
```

`apply` creates the Customer.io account first, then the destination that references it, then the connection once the table source and destination both exist. Re-running `apply` changes nothing. A different `audience_id` is refused at plan time.

To use version 1 instead, set `definition_version: 1`, drop `rudder_account_id` and the account spec, and give the destination `site_id`, `api_key`, `app_api_key` and `region`. `accounts-and-destinations.md` in `rudder-cli-workflow` has the details.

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
