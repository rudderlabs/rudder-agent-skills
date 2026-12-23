# Workspace commands, config file and experimental flags

Read this when you need to look at what a workspace holds, change a setting in the config file, turn on an experimental feature, or run `import workspace` with `--var-file` or `--merge`. It covers rudder-cli 2.1.0, and marks what needs 2.4.0. `rudder-cli-workflow` has the validate, dry-run and apply cycle.

## The `workspace` commands

Every `workspace` subcommand calls the RudderStack API, so each needs a signed-in CLI or `RUDDERSTACK_ACCESS_TOKEN`. Without a token it exits 3. An API failure exits 4. They only read, and none of them changes the workspace. Use `-c <path>` to pick a config file, as `SKILL.md` explains.

| Command | Flags | Lists |
|---------|-------|-------|
| `workspace info` | `--json` | The workspace the token belongs to |
| `workspace accounts list` | `--json`, `--category <name>`, `--type <name>` | Accounts |
| `workspace event-stream-sources list` | `--json` | Event stream sources |
| `workspace retl-sources list` | `--json` | RETL SQL model sources. From 2.4.0, table sources too. |
| `workspace retl-connections list` (from 2.4.0) | `--json` | RETL connections |
| `workspace tracking-plans list` | `--json` | Tracking plans |

Without `--json`, the list commands print a table. On a terminal the table is interactive. Piped, or with no terminal on stdin, the CLI prints the table once. An empty list prints `No resources found`. Agents use `--json`.

From 2.4.0, `workspace accounts view <id>`, `workspace retl-sources view <id>` and `workspace retl-connections view <id>` show one CLI-managed resource. `<id>` is the `id` in its spec. `accounts view` masks secrets and names the rETL sources that use the account. `rudder-reverse-etl` covers how to use them after an apply.

### `--json` output shapes

`workspace info --json` prints one indented object. Every value is a string. `dataPlaneURL` is empty when the workspace has none.

```json
{
  "dataPlaneURL": "https://example.dataplane.rudderstack.com",
  "environment": "PRODUCTION",
  "name": "My Workspace",
  "region": "US",
  "status": "ACTIVE",
  "workspaceID": "2iKXWU4QnqclkpPIfXfsbBqrAVa"
}
```

The list commands print one compact JSON object per line (newline-delimited, not an array). An empty list prints nothing and exits 0. Read it with `jq -c` or one `json.loads` per line. The keys:

| Command | Keys per object |
|---------|-----------------|
| `accounts list` | `id`, `name`, `definition` (`type`, `category`, `name`), `externalId`, `managed`, `options`, `createdAt`, `updatedAt` |
| `event-stream-sources list` | `id`, `name`, `type`, `enabled`, `writeKey`, `externalId` (left out when the source has none) |
| `retl-sources list` | `id`, `name`, `account_id`, `source_definition`, `createdAt`, `updatedAt`, `config` (`primary_key`, `sql`, `description`). From 2.4.0 also `kind` and `externalId`, and `sql` keeps its line breaks. A table's `config` has `primary_key`, `schema` and `table`, or `bucket_name` and `object_prefix` for s3 |
| `retl-connections list` | `id`, `name`, `sourceId`, `sourceName`, `destinationId`, `destinationName`, `enabled`, `externalId`, and `skipped` with the reason when `apply` and `import` pass over the connection |
| `tracking-plans list` | `id`, `name`, `version` (a number), `description`, `createdAt`, `updatedAt` |

For accounts, `externalId` is `""` for an account no project manages, and `managed` is `"-"` then, or the external id. `definition.name` can be missing for an account the legacy OAuth flow created, and such an account cannot be adopted. `options` holds the connection details the API returns. The API does not return secret values.

`event-stream-sources list` prints each source's `writeKey`. Treat the output as sensitive: do not paste it into a ticket, a PR or CI logs. Extract only the fields you need, for example `jq -r '.name, .id'`.

## Config file

The default config is `~/.rudder/config.json`. The CLI creates it with mode 0600 in a 0700 directory. It also writes its log to `~/.rudder/cli.log`. `-c <path>` or `--config <path>` selects another file, and the file is created if it does not exist. Do not edit a file that holds a token by hand when `rudder-cli auth` can do it, and never print one.

| Key | Meaning |
|-----|---------|
| `apiURL` | API host. Default `https://api.rudderstack.com`. Environment variable `RUDDERSTACK_API_URL`. |
| `appURL` | App host. Default `https://app.rudderstack.com`. Environment variable `RUDDERSTACK_APP_URL`. |
| `auth.accessToken` | Token from `auth login --with-token`. `RUDDERSTACK_ACCESS_TOKEN` overrides it. |
| `auth.tokenStore`, `auth.workspaceID`, `auth.workspaceName`, `auth.tokenName`, `auth.tokenExpiresAt` | Written by browser sign-in. The token itself is in the OS keychain. |
| `telemetry.disabled` | `rudder-cli telemetry enable` and `disable` write it. `RUDDERSTACK_CLI_TELEMETRY_DISABLED` and `DO_NOT_TRACK` override it. The other `telemetry.*` keys are written by the CLI. |
| `debug` | `true` logs at debug level to `cli.log` and unhides the `debug` command. Environment variable `RUDDERSTACK_CLI_DEBUG`. |
| `experimental` | The umbrella switch for experimental features. See below. |
| `flags.<name>` | One experimental flag. See below. |
| `concurrency.syncer`, `.catalogClient`, `.compositeProvider`, `.catalogProvider`, `.dataGraph` | Parallel request limits. Defaults 30, 10, 2, 4, 4. A `concurrency.syncer` below 1 is raised to 1. Four of them have `RUDDERSTACK_CLI_CONCURRENCY_<NAME>` variables: `SYNCER`, `CATALOG_CLIENT`, `COMPOSITE_PROVIDER`, `CATALOG_PROVIDER`. |

`rudder-cli-setup` covers `auth` and the token keys.

## Experimental flags

An experimental flag needs two settings, and the first is easy to miss. The umbrella `RUDDERSTACK_CLI_EXPERIMENTAL=true` (or `"experimental": true` in the config file) must be on. With it off, the CLI reads every flag as `false`, whatever its own variable or `flags` entry says. A per-flag variable such as `RUDDERSTACK_X_OAUTH_ACCOUNTS=true` does nothing alone.

Check what the CLI sees. `experimental list` itself fails when the umbrella is off, which is the first thing to rule out:

```
$ RUDDERSTACK_X_OAUTH_ACCOUNTS=true rudder-cli experimental list
Error: experimental commands are disabled
```

| Flag | Variable | What it gates |
|------|----------|---------------|
| `importMerge` | `RUDDERSTACK_X_IMPORT_MERGE` | `import workspace --merge`, and writing and reading `import-manifest.yaml` |
| `oauthAccounts` | `RUDDERSTACK_X_OAUTH_ACCOUNTS` | `workspace accounts create` and `reauthorize` |
| `unverifiedDestinations` | `RUDDERSTACK_X_UNVERIFIED_DESTINATIONS` | Destination types marked unverified in `docs destination` |
| `eventRuleIncludes` | `RUDDERSTACK_X_EVENT_RULE_INCLUDES` | Event rules included from other tracking plans |

The variable name is `RUDDERSTACK_X_` plus the flag name in upper snake case. Three ways to set a flag:

```bash
# This shell and its children, good for CI
export RUDDERSTACK_CLI_EXPERIMENTAL=true
export RUDDERSTACK_X_IMPORT_MERGE=true

# The config file, with "experimental": true in it
rudder-cli experimental enable importMerge     # after the umbrella is on
rudder-cli experimental disable importMerge
rudder-cli experimental reset                  # removes the whole flags section
```

`enable`, `disable` and `reset` write to the config file, so they persist across sessions. Prefer the environment variables in an agent session. Do not turn on a flag the user did not ask for. The `experimental` command stays hidden until the umbrella is on.

`sourcesListen` was an experimental flag in earlier releases. It is gone in 2.1.0, and `sources listen` and `sources events` are generally available.

## `import workspace`

`rudder-cli import workspace` needs auth. It writes the workspace's unmanaged resources into `<location>/imported/` and refuses to run when that directory exists. It also refuses when the project has unapplied changes. With `--merge`, only pending deletions block it.

| Flag | Meaning |
|------|---------|
| `-l`, `--location` | Project directory. Default `.`. |
| `--var-file <name>.vars.yaml` | Resolves `{{ .NAME }}` references while the CLI loads the project. Repeatable, and later files win. The name must end in `.vars.yaml` or `.vars.yml`. |
| `--merge` | Experimental. Links unmanaged workspace resources to local resources that match, instead of writing a second spec. Allows import on a project that has unapplied changes. |

Pass `--var-file` with the same files you give `apply`. The CLI compares the loaded project with the workspace, and an unresolved reference reads as a change that blocks the import.

`--merge` needs `RUDDERSTACK_CLI_EXPERIMENTAL=true` and `RUDDERSTACK_X_IMPORT_MERGE=true`. Without the flag it fails at once:

```
--merge requires the "importMerge" experimental flag to be enabled
```

What `--merge` does:

- It links by unique identity: name for categories, custom types, tracking plans, event stream sources and transformations, name and event type for events, import name for libraries, display name and account for SQL models, and the account for a data graph. Accounts are not in that list.
- A linked resource gets no new spec. The import records it in `imported/import-manifest.yaml`, and `apply` adopts it. Your local spec wins, and any difference shows up in the next plan.
- Two remote resources that match one local resource stop the import, and so do pending local deletions.
- While `importMerge` is on, every command that loads the project reads the manifest. If you turn the flag off while the manifest exists, `validate` and `apply` fail on the unknown kind until you remove the file or turn the flag on again.

After either form of import, the CLI prints a warning that secrets are not imported. Fill the placeholders in `imported/secrets.vars.yaml`, keep it out of git, and pass it to `apply --var-file`. `accounts-and-destinations.md` covers what that means for accounts.
