# Accounts and destinations

Read this when a spec needs a workspace account: a warehouse connection, an OAuth connection such as Google Ads, a Customer.io Audience destination, or a Google Pub/Sub destination. It covers rudder-cli 2.1.0. A statement marked with a later version needs that version or later. `rudder-cli-workflow` has the validate, dry-run and apply cycle and the rules for var files.

## The account kind

An account spec has `kind: account` and `version: rudder/v1`. No other version exists.

| Field | Required | Meaning |
|-------|----------|---------|
| `metadata.name` | yes | Name of the spec. The fixtures use the value of `spec.id`. Generated specs use `account`. |
| `spec.id` | yes | Your id for the account. `apply` writes it onto the account as its external id, which marks the account as CLI-managed. Other specs point at it as `#account:<id>`. |
| `spec.name` | yes | Display name in the workspace. |
| `spec.account_definition_name` | yes | The account definition, for example `SOURCE_SNOWFLAKE`. |
| `spec.config` | per definition | One flat map. The CLI splits it into options and secrets by key. An OAuth definition takes no `config` at all. |

`validate` runs offline and checks the three required fields, the required `config` keys for the definition, and the auth mode. It does not reject other keys: a key it does not know is sent to the API as an option, and the API checks it. `validate` exits 2 for a definition the CLI does not register:

```
Error: validating project: loading spec accounts/pg.yaml: extracting resources from spec: unsupported account definition "SOURCE_MYSQL"
```

### Definitions in 2.1.0

| Definition | Required `config` keys | Secret keys |
|------------|------------------------|-------------|
| `SOURCE_POSTGRES` | `host`, `dbname`, `user`, `port`, `sslMode`, `password` | `password` |
| `SOURCE_SNOWFLAKE` | `account`, `dbname`, `warehouse`, `user`, `authenticationType`, plus the secret for the mode | `password`, `privateKey`, `privateKeyPassphrase` |
| `SOURCE_BIGQUERY` | `project`, plus the keys for the mode | `credentials` |
| `DESTINATION_GOOGLE_ADWORDS_OFFLINE_CONVERSIONS_OAUTH` | none, and `config` is refused | none |
| `DESTINATION_CUSTOMERIO_AUDIENCE_API_KEY` (from 2.2.0) | `siteId`, `region`, `apiKey`, `appApiKey` | `apiKey`, `appApiKey` |

Snowflake `authenticationType` is `keyPair` or `password`. `keyPair` requires `privateKey` and accepts `privateKeyPassphrase`. `password` requires `password`. The API rejects the other mode's secret, so leave it out.

BigQuery `authMethod` is `serviceAccountKey` or `workloadIdentityFederation`. When `authMethod` is absent, the CLI treats it as `serviceAccountKey` and requires `credentials`. `serviceAccountKey` needs `credentials`, the service account key file as JSON. `workloadIdentityFederation` needs `workloadIdentityProjectNumber`, `workloadIdentityPoolId` and `workloadIdentityProviderId`, and no `credentials`. The CLI refuses a `credentials` value that is not a `service_account` key file. For a bad one it prints a fixed message such as `credentials is not valid JSON; it must be the service account key file content`, and never echoes the value.

Definitions not in this table cannot be managed. `import workspace` skips accounts of those definitions without a message.

An account with secrets appears in every dry run under `Always re-applied`, because the API never returns a secret. That is not drift.

### Example: a Snowflake account with a key pair

```yaml
version: rudder/v1
kind: account
metadata:
  name: warehouse-snowflake
spec:
  id: warehouse-snowflake
  name: Snowflake analytics
  account_definition_name: SOURCE_SNOWFLAKE
  config:
    account: xy12345.us-east-1
    dbname: ANALYTICS
    warehouse: COMPUTE_WH
    user: RUDDER
    role: RUDDER_ROLE
    authenticationType: keyPair
    privateKey: '{{ .SNOWFLAKE_PRIVATE_KEY }}'
```

Pass the key in a git-ignored var file. A PEM key has line breaks, so write it as a literal block (see "Variables and secrets" in `SKILL.md`):

```yaml
# secrets.vars.yaml
SNOWFLAKE_PRIVATE_KEY: |
  -----BEGIN PRIVATE KEY-----
  ...
  -----END PRIVATE KEY-----
```

```bash
rudder-cli validate -l accounts --var-file secrets.vars.yaml
```

A JSON service account key for BigQuery goes in single quotes in both the spec and the var file. A double-quoted var file value turns the `\n` escapes in `private_key` into real line breaks, and `validate` then fails with the "not valid JSON" message above.

### Lifecycle

- `apply` creates a non-OAuth account with `spec.id` as its external id. A later change replaces the whole account, so a secret must keep a value in the var file on every run.
- Changing `account_definition_name` on an existing account fails: `account definition change is not supported`.
- Removing the spec makes `apply` delete the account. The API refuses while another resource still uses it. The error ends with `Point them at another account or remove them from the project`.
- `destroy` deletes CLI-managed accounts with everything else.

## Adopting accounts that already exist

An account made in the dashboard has no external id, so `apply` ignores it. To manage it, adopt it.

1. Find it. `rudder-cli workspace accounts list --json` prints one object per line. An empty `externalId` (and `managed` of `"-"`) means no project manages it. `definition.name` is the value for `account_definition_name`.
2. Write the spec, by one of two routes.
   - `rudder-cli import workspace -l <project dir> --var-file <file>` writes every importable resource of the workspace into `<project dir>/imported/`. An account lands at `imported/accounts/<id>.yaml` with its import metadata. Each secret is a `{{ .VAR }}` reference, and `imported/secrets.vars.yaml` holds an empty placeholder for it. The command refuses to run when `imported/` exists or when the project has unapplied changes.
   - Write the spec yourself and add `metadata.import`, as below.
3. Fill the var file placeholders, run `rudder-cli apply --dry-run`, show the plan to the user, then apply. The account appears under `Importable resources`.

Fill every secret before you apply. Adopting a warehouse account sends its config and secrets through the update path, which replaces the stored values. An empty placeholder overwrites a working secret. An OAuth account is different: adoption only claims the external id and sends nothing.

A hand-written adoption spec names the account's remote id and the workspace. The `urn` is `account:<spec id>`. `local_id` is refused for accounts:

```yaml
version: rudder/v1
kind: account
metadata:
  name: google-ads-prod
  import:
    workspaces:
      - workspace_id: 2iKXWU4QnqclkpPIfXfsbBqrAVa
        resources:
          - urn: account:google-ads-prod
            remote_id: 2fS9kQwPzX7rTnV4yLbH8mJcD1e
spec:
  id: google-ads-prod
  name: Google Ads (prod)
  account_definition_name: DESTINATION_GOOGLE_ADWORDS_OFFLINE_CONVERSIONS_OAUTH
```

Take `workspace_id` from `rudder-cli workspace info --json` and `remote_id` from `workspace accounts list --json`. `import workspace --merge` does not link accounts to local specs. It is experimental (see `workspace-commands.md`) and its link table has no account row.

## OAuth accounts

An OAuth account holds its credentials in RudderStack's auth service, so a spec for one has no `config`. `validate` refuses it:

```
error[accounts/spec-syntax-valid]: 'config' is not allowed for DESTINATION_GOOGLE_ADWORDS_OFFLINE_CONVERSIONS_OAUTH accounts: they carry no options, and their credentials are held by RudderStack's auth service
```

Only one OAuth definition is registered in 2.1.0 (the table above). Other OAuth definitions, and the `linkedin_ads` and `bingads_offline_conversions` accounts, which have no definition at all, cannot be adopted. A destination of those types takes the account's remote id.

What `apply` does with an adopted OAuth account:

| Operation | Result |
|-----------|--------|
| Create | Refused. The error says to create the account in the dashboard, then adopt it with `import workspace`. |
| Change, including `name` | Refused. Rename it in the dashboard, then import it again. |
| No change | No diff. The account never shows in a plan. |
| Remove the spec, or `destroy` | Deletes the account, unless a destination still uses it. |

### Browser authorization (experimental)

`rudder-cli workspace accounts create` and `workspace accounts reauthorize` run the provider consent in a browser. Both are hidden and refuse to run until you set both variables, as `workspace-commands.md` explains:

```bash
export RUDDERSTACK_CLI_EXPERIMENTAL=true
export RUDDERSTACK_X_OAUTH_ACCOUNTS=true
```

The consent page also needs the webapp flag `enable-cli-account-handoff` for the workspace. No CLI setting turns that flag on. When it is off, the page refuses and the refusal reaches the waiting terminal. Both commands need a signed-in CLI and a person with a browser who is signed in to RudderStack. An agent cannot finish the consent itself.

What `create` does: it opens a session with the API, prints a link, opens a browser unless `--no-browser` is set, and waits for the person to finish. Then it prints the new account's id.

| Flag | Meaning |
|------|---------|
| `--definition` | Account definition to create. Required. Only OAuth definitions are accepted. |
| `--name` | Display name. Required. The spec id derives from it in kebab case, with `-1` added when the id is taken. |
| `--write-spec <dir>` | Write `<id>.yaml` into the directory, with the import metadata above. It never overwrites a file. |
| `--no-browser` | Print the link and open nothing. Use this for an agent, then ask the person to open the link. |
| `--timeout` | How long to wait. Default 5m. |

Without `--write-spec`, run `import workspace` afterwards to write the spec. Either way, `apply` then adopts the account. A late consent still creates the account, so after a timeout check `workspace accounts list` before you run `create` again.

`reauthorize` renews a revoked or expired grant. It takes one argument: `"#account:<id>"` (quote it, or the shell reads `#` as a comment), the bare spec id, or the remote account id. The remote account id stays the same, so no spec changes. Token refresh is automatic, and `apply` never needs it.

## Customer.io Audience accounts (from 2.2.0)

A `DESTINATION_CUSTOMERIO_AUDIENCE_API_KEY` account holds the site id, both API keys and the region of a Customer.io workspace. A version 2 `customerio_audience` destination points at it. Unlike an OAuth account, `apply` creates, updates and deletes this account from the spec, because its credentials sit in the account row. The spec needs no browser step and no adoption.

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

- All four keys are required, and the spelling is camelCase, not the destination spec's `site_id` and `app_api_key`. RudderStack merges the account over the destination config key for key.
- `region` is the Customer.io data center, `US` or `EU`. The CLI requires it because RudderStack stores a default of `US`, and a spec without it would differ from the stored account on every plan.
- `apiKey` and `appApiKey` are secrets. Write them as `{{ .NAME }}` references and keep the values in a git-ignored var file. Because the API never returns a secret, the account appears in every dry run under `Always re-applied`, which is not drift:

```text
Always re-applied (secret values can't be read back):
  - account:customerio-audience-account
    - Config: (secret, always re-applied)
```

- A missing key fails `validate` with `'region' is required for DESTINATION_CUSTOMERIO_AUDIENCE_API_KEY accounts`, naming the key.
- The account is rolling out per workspace. A workspace without access gets a 403 from the API on `apply`. A control plane that does not have the definition yet answers `Account definition with name "DESTINATION_CUSTOMERIO_AUDIENCE_API_KEY" does not exist`. In both cases stop and tell the user. Nothing in the spec fixes it.

## How destinations reference an account

Destination types with a `rudder_account_id` key are `google_adwords_offline_conversions`, `google_adwords_remarketing_lists`, `linkedin_ads`, `fb_custom_audience` and `iterable_audience`. From 2.2.0, `customerio_audience` has it too, at `definition_version: 2` only. `customerio_audience` is verified from 2.4.0 and needs no flag there. The other five are unverified, so they register only with `RUDDERSTACK_CLI_EXPERIMENTAL=true` and `RUDDERSTACK_X_UNVERIFIED_DESTINATIONS=true`. Without both, `validate` says `destination type '...' is not supported`, even when the per-flag variable is set.

In 2.1.0 only `google_adwords_offline_conversions` accepts a reference. From 2.2.0 `customerio_audience` accepts one as well. Use the first once the account is adopted:

```yaml
version: rudder/v1
kind: destination
metadata:
  name: google-ads-offline
spec:
  id: google-ads-offline
  display_name: Google Ads offline
  type: google_adwords_offline_conversions
  definition_version: 1
  enabled: true
  config:
    rudder_account_id: "#account:google-ads-prod"
    customer_id: "6293829833"
    connection_mode:
      web: cloud
```

```bash
RUDDERSTACK_CLI_EXPERIMENTAL=true RUDDERSTACK_X_UNVERIFIED_DESTINATIONS=true \
  rudder-cli validate -l .
```

Put this file in the same project as the account spec above. If the project has no account spec named in the reference, `validate` exits 2:

```
error[destination/semantic-valid]: account 'google-ads-prod' not found in the project. Adopt it with 'rudder-cli import workspace', or write the account's ID here instead of a reference
```

The other four types take the account's remote id, and a reference fails at load with `takes the account's ID, not a reference`. Once an account is adopted, name it by reference. The destination README says `apply` refuses a literal id that names an adopted account.

### Customer.io Audience, version 1 and version 2

From 2.2.0. `customerio_audience` has two definition versions, and they take different keys:

| Version | Credentials | Config keys |
|---------|-------------|-------------|
| 1 | Inline in the destination | `site_id`, `api_key`, `app_api_key`, `region`, all required, the first three secret |
| 2 | A linked account, which also holds the region | `rudder_account_id`, required. No inline keys and no `region` |

A version 2 destination names the account from the section above:

```yaml
version: rudder/v1
kind: destination
metadata:
  name: customerio-audience-prod
spec:
  id: customerio-audience-prod
  display_name: Customer.io Audience Production
  type: customerio_audience
  definition_version: 2
  enabled: true
  config:
    rudder_account_id: "#account:customerio-audience-account"
    connection_mode:
      warehouse: cloud
```

Put it in the same project as the account spec, and use rudder-cli 2.4.0 or later, where the type needs no experimental flag. `apply` creates the account first and the destination after it. Failures to expect:

- `unknown config field "rudder_account_id"` on a version 1 destination, and `unknown config field "region"` on a version 2 destination.
- A reference to an account of another definition fails with `account '<id>' is a SOURCE_POSTGRES account of type 'postgres', which cannot back a 'customerio_audience' destination`. The definition name and type in the message are the account's own.
- A reference to an account the project does not hold fails with `account '<id>' not found in the project. Add a 'kind: account' spec with id '<id>', adopt it with 'rudder-cli import workspace', or write the account's ID here instead of a reference`.
- An account named by its remote id, without `#account:`, is not checked locally.

`import workspace` writes a version 2 destination with `rudder_account_id` as a reference to the account spec it writes beside it. It writes a version 1 destination with inline keys, as before. A version 1 or 2 destination can be the target of a rETL connection. See `rudder-reverse-etl`.

Version 2 and its account roll out per workspace, so a workspace without access gets a 403 and only version 1 works there. The user has to ask RudderStack for access.

## Google Pub/Sub destinations

Look the keys up in the binary, not in memory:

```bash
rudder-cli docs destination googlepubsub --source javascript --id pubsub-events
```

The type is `googlepubsub` and the definition is verified, so no experimental flag is needed. Required key `project_id` is a GCP project id of at most 100 characters.

`auth_method` takes two values. When you omit it, the value is `serviceAccountKey`.

| `auth_method` | Required keys | Notes |
|---------------|---------------|-------|
| `serviceAccountKey` | `credentials` | The service account JSON key, as a secret. The account needs the Pub/Sub Publisher role on the topics. |
| `workloadIdentityFederation` | `workload_identity_project_number`, `workload_identity_pool_id`, `workload_identity_provider_id` | No stored key. `workload_identity_target_service_account` is optional. |

Value rules for the workload identity keys:

- `workload_identity_project_number`: 1 to 20 digits, written as a string. Quote it, or `validate` fails with `'workload_identity_project_number' must be a string`.
- `workload_identity_pool_id` and `workload_identity_provider_id`: 4 to 32 lowercase letters, digits or hyphens, and not starting with `gcp-`.
- `workload_identity_target_service_account`: an email ending in `.iam.gserviceaccount.com`. Leave it out to publish as the federated identity.
- None of the four accepts a `{{ path || fallback }}` template.

Always write `auth_method: workloadIdentityFederation` when you use those keys. If you leave `auth_method` out, the default applies and `validate` asks for `credentials`:

```
error[destination/spec-syntax-valid]: 'credentials' is required when 'auth_method' is serviceAccountKey
```

`validate` accepts a leftover `credentials` value next to `workloadIdentityFederation`, but only the key method uses it. Remove it.

The other failures are `'auth_method' must be one of [serviceAccountKey workloadIdentityFederation]`, `'workload_identity_pool_id' is required when 'auth_method' is workloadIdentityFederation`, and the `gcp-` prefix error `must be 4 to 32 lowercase letters, digits or hyphens, and must not start with 'gcp-'`.

`display_name` allows only letters, digits, underscores, spaces, periods and hyphens, 2 to 100 characters. `Pub/Sub events` fails with `'display_name' is not valid`, so write `PubSub events`.

A destination needs a `connection_mode` entry for each source type you connect to it. `cloud` is the only mode. Topic routing uses `event_to_topic_map`, and an event that matches no entry is not delivered, so end the list with `from: "*"`. Quote `"*"`.

### Example: service account key

```yaml
version: rudder/v1
kind: destination
metadata:
  name: pubsub-events
spec:
  id: pubsub-events
  display_name: PubSub events
  type: googlepubsub
  definition_version: 1
  enabled: true
  config:
    project_id: acme-analytics
    auth_method: serviceAccountKey
    credentials: '{{ .PUBSUB_EVENTS_CREDENTIALS }}'
    event_to_topic_map:
      - from: Order Completed
        to: rudder-orders
      - from: "*"
        to: rudder-events
    connection_mode:
      web: cloud
```

The var file holds the key file content on one line in single quotes:

```yaml
# secrets.vars.yaml
PUBSUB_EVENTS_CREDENTIALS: '{"type":"service_account", ...}'
```

### Example: workload identity federation

```yaml
version: rudder/v1
kind: destination
metadata:
  name: pubsub-events
spec:
  id: pubsub-events
  display_name: PubSub events
  type: googlepubsub
  definition_version: 1
  enabled: true
  config:
    project_id: acme-analytics
    auth_method: workloadIdentityFederation
    workload_identity_project_number: "123456789012"
    workload_identity_pool_id: rudderstack-pool
    workload_identity_provider_id: rudderstack-provider
    workload_identity_target_service_account: publisher@acme-analytics.iam.gserviceaccount.com
    event_to_topic_map:
      - from: "*"
        to: rudder-events
    connection_mode:
      web: cloud
```

This one has no secret, so `rudder-cli validate -l .` needs no var file.

`validate` checks the shape of the values only. It cannot tell whether the pool trusts RudderStack, whether the service account may publish to the topics, or whether a topic exists. Those fail at delivery.
