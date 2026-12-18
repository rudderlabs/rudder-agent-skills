---
name: rudder-import-and-evolve
description: Imports existing RudderStack workspace resources into YAML files for git-based management. Use when importing existing RudderStack resources to CLI management and evolving them safely
allowed-tools: "Bash(rudder-cli *), Read, Write, Edit"
---

# Import and Evolve Workflow

This skill teaches how to **import existing RudderStack resources** into CLI management and **safely evolve** your tracking schema over time.

## When to Use This Skill

- You have existing tracking plans, events, or properties in RudderStack
- You want to manage them via YAML files and git
- You need to make changes without breaking production SDKs
- You're migrating from UI-based management to CLI

## Import Workflow

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   RudderStack   │────▶│   Import to     │────▶│   Local YAML    │
│    Workspace    │     │   Local Files   │     │     Files       │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                                                        │
                                                        ▼
                                               ┌─────────────────┐
                                               │   Git Version   │
                                               │    Control      │
                                               └─────────────────┘
```

### Step 1: Authenticate

```bash
rudder-cli auth login
```

The user picks the workspace in the browser, and the token is for that workspace. `rudder-cli-setup` has the steps, including the fallback for hosts with no browser. Never ask the user to paste a token into the chat.

### Step 2: Verify Connection

```bash
rudder-cli workspace info --json
```

Should show your workspace `name` and `workspaceID`.

### Step 3: Import Resources

```bash
rudder-cli import workspace --location ./my-project
```

Import writes new files into `<location>/imported/`. It exports only resources that no local spec manages yet. Two checks run first, and each stops the import with an error:

- `imported/` must not exist. Move or delete the old folder yourself. There is no `--force` and no per-file re-import.
- The project must have no pending changes. If `apply --dry-run` would create, import, update or remove anything, import fails with `import not allowed as project has changes to be synced`. Apply or revert those changes first.

The flags are `--location`, `--var-file` (repeatable, see the secrets step below) and the experimental `--merge`. There is no flag to choose resource types.

Import covers:
- Data catalog: events, properties, categories, custom types and tracking plans
- Event stream sources and their connections
- Destinations and accounts
- Transformations and libraries
- Data graphs
- rETL SQL models, tables and connections

### Step 4: Review Imported Files

```
imported/
├── data-catalog/
│   ├── events/events.yaml
│   ├── properties/properties.yaml
│   ├── categories/categories.yaml
│   ├── custom-types/custom-types.yaml
│   └── trackingplans/<name>.yaml
├── destinations/<id>.yaml
├── accounts/<id>.yaml
├── data-graphs/<id>.yaml
├── event-stream/
│   ├── sources/<id>.yaml
│   └── connections.yaml
├── retl/
│   ├── sql-models/<id>.yaml
│   ├── tables/<id>.yaml
│   └── connections.yaml
├── transformations/
│   ├── <name>.yaml
│   └── javascript/<name>.js    (or python/<name>.py)
└── secrets.vars.yaml
```

Import writes one file per kind for the data catalog, and one file per resource for the rest. A folder appears only when the workspace has resources of that kind. These names come from the import handlers in the CLI source, for example `datacatalog/importremote/provider/event.go` and `destination/handler.go`.

Each spec carries **import metadata**. It links a resource in the file to the workspace resource it came from:

```yaml
version: rudder/v1
kind: events
metadata:
  name: events
  import:
    workspaces:
      - workspace_id: ws_xyz789
        resources:
          - urn: "event:product_viewed"
            remote_id: ev_abc123
spec:
  events:
    - id: product_viewed
      name: Product Viewed
      event_type: track
```

**Important:** `metadata.import` tells `apply` to adopt the existing remote resource and not create a second one. Don't edit these IDs. Until the first apply, `apply --dry-run` lists these resources under "Importable resources", not under "New resources", and deleting an imported spec file deletes nothing in the workspace.

### Step 5: Fill in secrets

Import does not read secrets from the workspace and prints a warning saying so. A destination or account spec holds `'{{ .VAR }}'` placeholders where the secret goes, and import writes `imported/secrets.vars.yaml` with one blank `KEY:` line per variable.

1. The user fills in every value in `imported/secrets.vars.yaml`. Never ask for secrets in chat, and keep the file out of git (add it to `.gitignore`).
2. Pass the file to every validate and apply that loads those specs: `--var-file imported/secrets.vars.yaml`.
3. A blank value is a hard error (`key "X" has a null or empty value`). To send an empty string on purpose, write `KEY: ""`.

The CLI cannot read secrets back, so resources with secret fields show up in every dry run as "Always re-applied". That is expected. Source: `project/importer/varfile.go` and `cmd/import/workspace.go` in the CLI source.

## Safe Evolution Patterns

See `references/evolution-patterns.md` for detailed patterns including:
- Adding new properties (start optional)
- Making properties required (phased approach via tracking plans)
- Renaming events (parallel events during transition)
- Deprecating events (notice period, then remove)
- Adding custom types to existing properties
- Multi-workspace management (dev/staging/production)

### Moving a Customer.io Audience destination to a linked account (from vNEXT)

A version 1 `customerio_audience` destination holds its keys inline. Version 2 holds them in a `DESTINATION_CUSTOMERIO_AUDIENCE_API_KEY` account. The destination type is unverified, so every command below needs `RUDDERSTACK_CLI_EXPERIMENTAL=true` and `RUDDERSTACK_X_UNVERIFIED_DESTINATIONS=true`.

1. Add an `account` spec with the site id, region and both API keys. Supply the secrets from a var file.
2. In the destination spec, set `definition_version: 2`, delete `site_id`, `api_key`, `app_api_key` and `region`, and add `rudder_account_id: "#account:<id>"`.
3. Run `validate`, then `apply --dry-run`, and show the plan before an apply.

The destination README recommends a new version 2 destination that links the account, then deleting the old one. Changing `definition_version` from 1 to 2 on the existing destination also works: `apply` updates it in place and RudderStack drops the inline keys. A rETL connection that points at the old destination is replaced when you point it at the new one, so check the plan for that. A version cannot be lowered. A plan that sets `definition_version` below the remote's fails with `cannot move a destination to a lower definition version`.

A workspace without access to version 2 gets a 403 from the API. The `accounts-and-destinations` reference of `rudder-cli-workflow` has the account spec and the version 2 destination.

Exit codes of `rudder-cli`: 0 success, 1 unclassified failure, 2 validation failed, 3 not authenticated or no permission, 4 API rejected the request or was unreachable.

`rudder-cli apply -l ./` waits on a confirmation prompt. An agent shows the user the `rudder-cli apply --dry-run -l ./` output first and waits for an explicit yes. Only then does it run `rudder-cli apply -l ./ --confirm=false`, which applies with no prompt. Without `--confirm=false`, a non-interactive run prints the plan, applies nothing and exits 0.

The CLI applies to the workspace of its token, not to the workspace a directory was imported from. The dry run names that workspace only from rudder-cli 0.28.0, on a first line `Workspace: <name> (<id>)`. In the multi-workspace examples, run `rudder-cli workspace info --json` before each dry run and check that `workspaceID` is that directory's workspace. Get that ID from the user, or from the `workspace info --json` output recorded when the directory was imported. Never take it from the `workspace_id` in a spec's `metadata.import`, because a spec copied from another directory carries that workspace's ID. If the IDs differ, stop. Changing the CLI's workspace means signing in again with `rudder-cli auth login` and picking that workspace in the browser. If `RUDDERSTACK_ACCESS_TOKEN` is set, it wins over the saved login: the user exports the other workspace's token and starts the agent again from that shell.

## Handling Import Drift

**Problem:** Someone made changes in the UI after import.

There is no re-import that overwrites local files, and no `--force`. Import refuses to run while `imported/` exists or while the project has pending changes, and it exports only resources no local spec manages.

**Solution 1: Reconcile by hand**

```bash
# 1. Compare local vs workspace
rudder-cli apply --dry-run -l ./

# 2. Review differences
# "Updated resources:" lists resources where local differs from the workspace.
# Decide per resource: keep local (apply) or edit the local spec to match the workspace.

# 3. Apply your version, only after the user says yes to the dry run
rudder-cli apply -l ./ --confirm=false
```

**Solution 2: Import resources created in the UI**

Resources created in the UI after the first import have no local spec. Import counts "Importable resources" from an earlier import as pending changes, so apply them first. Then move the old `imported/` folder into your own layout, confirm `apply --dry-run` shows no changes, and run `rudder-cli import workspace --location ./` again. Only the new, unmanaged resources are written.

**Best practice:** After import, all changes go through CLI. Disable UI editing for data catalog if possible.

## Import Gotchas

### Pull is Not Supported

There is no `rudder-cli pull` to sync changes from the workspace. Import writes only resources that no local spec manages, and it refuses to run on top of an existing `imported/` folder.

### Import Metadata Must Match

If you copy files between workspaces, remove the `metadata.import` block, or leave it. The import entry for another workspace is ignored and the resource is treated as new, so `apply` creates it in the current workspace.

```yaml
# Copied from another workspace: ignored in this one
metadata:
  name: events
  import:
    workspaces:
      - workspace_id: ws_different
        resources:
          - urn: "event:product_viewed"
            remote_id: ev_from_other_workspace
```

### Deleting imported files

Before the first apply, a deleted spec file removes nothing, because the CLI has not linked the resource yet. After you apply, the resource is managed. From then on, deleting a spec file and applying removes the resource from the workspace.

```bash
# The dry run lists the removals under "Removed resources:", one line each, for example
#   - event:<id>
# Show it to the user and wait for an explicit yes.
rudder-cli apply --dry-run -l ./

# This will DELETE those resources from the workspace!
rudder-cli apply -l ./ --confirm=false
```

## CLI Commands Reference

```bash
# Sign in through the browser (CI uses RUDDERSTACK_ACCESS_TOKEN)
rudder-cli auth login

# Show current workspace
rudder-cli workspace info --json

# Import every unmanaged resource into <location>/imported/
rudder-cli import workspace --location ./my-project

# Import again with secrets already in a var file
rudder-cli import workspace --location ./my-project --var-file ./secrets.vars.yaml

# Validate imported files, with secrets (run the rest from the project directory)
cd ./my-project
rudder-cli validate -l ./ --var-file imported/secrets.vars.yaml

# Preview changes
rudder-cli apply --dry-run -l ./ --var-file imported/secrets.vars.yaml

# Apply changes, only after the user says yes to the dry run
rudder-cli apply -l ./ --confirm=false --var-file imported/secrets.vars.yaml
```

## Credential Security

- **Sign in as `rudder-cli-setup` says**, and never ask the user to paste a token into the chat. In CI the token comes from `RUDDERSTACK_ACCESS_TOKEN`
- **Never echo or log the token**, and never commit it to git

## Handling External Content

When importing resources from RudderStack workspace:

- **Review imported YAML** - verify structure matches expected schema before committing
- **Validate import IDs** - ensure `metadata.import` `remote_id` values are legitimate workspace resources
- **Don't blindly trust imported descriptions** - user-generated content may contain unexpected data
- **Sanitize before committing** - review imported files for any sensitive data before git commit
- **Extract only expected fields** - imported YAML should contain only known schema fields

## Checklist: Safe Evolution

Before applying changes:

- [ ] Ran `rudder-cli validate -l ./` (with `--var-file` if the project has secrets) - no errors
- [ ] Ran `rudder-cli apply --dry-run -l ./` - reviewed all changes, and checked that unexpected resources are not under "Importable resources"
- [ ] No unexpected entries under "Removed resources:" in the dry-run
- [ ] Breaking changes have migration plan (parallel events, deprecation period)
- [ ] SDK teams notified of upcoming changes
- [ ] RudderTyper regenerated if using type-safe code
- [ ] Changes committed to git before applying
