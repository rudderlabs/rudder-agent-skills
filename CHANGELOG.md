# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- **`rudder-core` 0.0.21: `rudder-feedback`, one shared skill to report a blocked user
  (DEX-1351).** It covers the MCP server, rudder-cli, the Terraform provider, Profiles, the
  AI events SDKs and the skills themselves, with one reference file for each. The agent
  shows the user the exact report and calls the MCP tool `submit_feedback` only after an
  explicit yes, each time. Without the MCP server it sends nothing: it prints the report
  and the link for a public issue on the tool's repository, which the user opens.
- **`rudder-core` 0.0.21, `rudder-mcp` 0.0.7: three skills now ask before they report.**
  `rudder-mcp-workflow`, `rudder-destination-debugging` and
  `rudder-instrumentation-debugging` sent a `submit_feedback` report without a question.
  They now follow the rule that `rudder-setup` has since DEX-1348. `rudder-setup` gains
  the path for a session without the MCP server.

- `scripts/validate-skill-yaml.py` and the `Skill YAML` workflow run every rudder/v1 YAML
  block in `plugins/` through `rudder-cli validate` (DEX-1320).
- **Customer.io Audience in the rudder-cli skills (DEX-1334).** `rudder-reverse-etl` now
  covers `customerio` and `customerio_audience` connections with `destination_config`,
  a Customer.io Audience example project and the new failure messages.
  `rudder-cli-workflow` documents the `DESTINATION_CUSTOMERIO_AUDIENCE_API_KEY` account,
  which `apply` creates, and the version 2 destination that references it.
  `rudder-import-and-evolve` has a version 1 to version 2 pattern. Every statement that needs
  rudder-cli 2.2.0 says so. The `Skill YAML` check now pins rudder-cli 2.2.0, because 2.1.0
  rejects the blocks that use the feature.
- **`rudder-cli` 0.0.14 / `rudder-reverse-etl`.** The workflow now has the agent check a
  sync itself with the rudder-cli 2.4.0 commands: `retl-connections sync`, `syncs list`,
  `syncs view` and `stop`, and the `workspace` `view` commands. It says what each exit code
  means and when a preview has to wait for an apply. `customerio_audience` is verified in
  2.4.0, so the skills no longer ask for experimental flags for it. The list of `workspace`
  commands covers rETL connections and table sources.

### Fixed (review pass on #26)

- **Platform event-type support was stated wrongly, and the error mode is silent.**
  `track` / `identify` / `group` generate everywhere, but TypeScript has no `screen`
  (analytics-js has no `screen()` API) and Swift has no `page`. An unsupported rule is
  skipped with a warning on **stdout** and **exit 0** — so a plan serving a web and an
  iOS client can go green with a method missing. `tp-sync.sh` now passes `--strict` on
  rudder-cli 2.0.0 and later, and treats any generator warning as fatal on older
  versions, instead of redirecting it to `/dev/null`.
- **The artifacts the skill says to copy now ship with it.** `tp-sync.sh`, `client.ts`
  and `typed-client-drift.yml` live in the skill's `references/`, so `npx skills add`
  delivers them; `examples/` is not installed alongside a skill. CI `cmp`s the copies.
- **`references/ci-cd-integration.md` was orphaned** — rewritten by the PR, linked by
  nothing, so it never loaded. Linked from SKILL.md.
- **The drift workflow could not fire for two of the four cases it advertises.** Its
  `paths:` filter excluded call-site-only and catalog-only changes — exactly when the
  client is stale. Filter dropped, `schedule:` added, `.nvmrc` reference replaced (no
  such file), actions SHA-pinned, `permissions:` declared.
- **`rudder-cli validate` is offline from 0.29.0** (rudder-iac#905): it needs no login
  and no network. The tracking-plan example now says so, and notes that earlier releases
  need `rudder-cli auth login`.
- **A fourth file still carried the phantom commands** —
  `rudder-instrumentation-debugging/references/error-reference.md` had `apply` inside
  the regeneration loop and a bare `typer generate`. `--verbose`, declared phantom in
  the typer skill, was still used in three other files; removed.
- **Two of the three corrected skills contradicted themselves** within five lines of
  the correction — an import of a module the same commit deleted, and a Kotlin snippet
  violating the `track`-prefix rule stated three lines above.
- **A custom type no event rule references is silently omitted** from the generated
  client (exit 0, no warning). Documented; the previous skill said so and the fact went
  out with the fiction around it.
- **`--check` accepted any CLI ≥ 0.22.0** while the committed client encodes an exact
  version, so a permitted-but-different CLI reported a false diff and advised a commit
  that breaks pinned CI. It now ignores the version stamp in the generated header and
  names both CLI versions when a real drift fails.
- **`SOURCE.md` claimed `clean` when there was no git checkout at all** — provenance a
  reviewer reads as evidence. Reports `UNKNOWN` instead.
- **README Step 5 did not compile**: `@/analytics` (no such alias) and `analytics` /
  `analyticsTypes` (the exports are `storefront` / `storefrontTypes`).
- **`-c/--config` is real** — a global flag naming rudder-cli's own config file, not
  v1's codegen config. Qualified rather than declared phantom. `typer init` exits 0.
- **Nothing in CI exercised the ~4,900 lines of runnable artifact.** New `examples.yml`
  loads both catalogs, generates all seven plan × platform combinations, and runs the
  example app's typecheck, tests and drift check.
- Internal repository names and a production-defect narrative removed from this public
  repo; the teaching survives in generic form.
- Smaller: the absent-SDK stub — the entire reason `client.ts` exists — now has tests
  in both directions; `--check`'s temp directory no longer lands on the system volume;
  the troubleshooting table distinguishes a missing `--platform` from an invalid one;
  discovery text no longer advertises the retired npm `rudder-typer`; the README's
  examples table lists all four; an install command and honest timing for Part 1.

### Changed

- **`rudder-typer-workflow`** — rewritten against the actual CLI. The skill
  documented a `rudder-cli typer init` command, a `ruddertyper.yml` config file, and
  `--config` / `--verbose` flags, none of which exist (they belong to the retired npm
  `rudder-typer` v1); it listed TypeScript as "manual" and shipped a long section on
  hand-writing types to mirror a tracking plan, when TypeScript has been a generated
  platform; it omitted `--platform`, which is required, so every command in it would
  have failed; and it put `rudder-cli apply` inside the iteration loop, mutating a
  live workspace on every turn. Now covers the offline `--local` flow, the
  experimental setup that rudder-cli 0.24.0 and earlier needed, the real flag and option sets, the resolver-only constructor,
  and the provenance/drift discipline a committed client needs. Adds
  `references/platforms.md` (per-platform output, verified against generator output)
  and rewrites `references/ci-cd-integration.md`, which carried the same phantom
  config-file flags.
- **`rudder-instrumentation-planning`, `rudder-code-first-instrumentation`** — fixed
  the same phantom commands where they had spread: `typer init`, bare
  `typer generate` with no `--platform`, and the instruction to hand-write TypeScript
  types "since RudderTyper only does Swift/Kotlin".

### Removed

- **`examples/typer-workflow/`** — removed. Every artifact in it was fictional: a
  `ruddertyper.yml` nothing reads, a `typer init` step that does not exist, and
  hand-written files labelled "example generated code" that do not resemble generator
  output. Superseded by `examples/instrumentation-e2e/`.

### Added

- **`rudder-cli` 0.0.10 / `rudder-cli-workflow`.** Two new references cover what the
  skills left out for rudder-cli 2.1.0. `accounts-and-destinations.md` has the
  `account` kind with its fields per definition, adopting accounts made in the
  dashboard, OAuth accounts and the experimental browser authorization, how a
  destination names an account, and Google Pub/Sub `auth_method` with workload
  identity, each with an example checked by `validate`. `workspace-commands.md` has the
  `workspace` subcommands with their flags and `--json` shapes, the config file keys,
  experimental flags and the rule that `RUDDERSTACK_CLI_EXPERIMENTAL` must be on before
  any `RUDDERSTACK_X_*` variable works, and `import workspace --var-file` and `--merge`.

- **`rudder-cli` 0.0.9 / `rudder-reverse-etl`.** New skill for reverse ETL with
  rudder-cli 2.1.0. It covers the `retl-source-sql-model`, `retl-source-table` and
  `retl-connections` specs with every field, the mapping flows, sync behaviours and
  cron rules, `retl-sources validate` (offline), `retl-sources preview` run with
  `--json` or `--interactive=false` in an agent shell, `import retl-sources` and
  `import workspace` for adoption, the changes `apply` refuses, and the validate
  messages with their fixes. Every example passed `rudder-cli validate` (DEX-1276).

- **`rudder-core` 0.0.11 / `rudder-tracking-review`.** New skill for a coding
  agent that reviews, or self-reviews, a code change to analytics calls. It says what
  to look for, and how to check the change against the tracking plan, the events the
  source receives, the transformations and the destinations, through the MCP server.
  `rudder-cli` covers the tracking plans when the MCP server is not connected. It only
  reads.
  Step 9 of `rudder-setup` can add one line to `AGENTS.md`, or to `CLAUDE.md`, after
  one yes/no question, so an agent runs the skill before it reports an analytics change
  as done.

- **`rudderstack-skills` 0.0.1.** Umbrella plugin that depends on `rudder-core`,
  `rudder-cli`, `rudder-mcp`, `rudder-profiles`, `rudder-terraform` and
  `rudder-ai-events`, so one install gets every RudderStack skill. Marketplace
  catalog version 0.0.7.

### Changed

- **`rudder-core` 0.0.20 / `rudder-setup`.** The skill offers to report a failed step.
  When a retry reaches its bound, a "Done when" check cannot pass or the user gives up
  after a failure, the agent shows the user a report, asks whether to send it, and calls
  the MCP tool `submit_feedback` only after an explicit yes. The text names the step,
  what the agent tried, the error code or kind, the agent, the rudder-cli version and
  the workspace id, and holds no secret, payload, file content, command argument, URL,
  name or personal data. It leaves `tool_name` out for a rudder-cli failure, which the
  server refuses, and does not retry a failed call. This replaces the narrower rule that
  reported only a RudderStack bug or a missing feature.

- **`rudder-core` / `rudder-code-first-instrumentation`,
  `rudder-design-first-instrumentation`, `rudder-instrumentation-debugging`**.
  Added a "verify locally with `rudder-cli sources listen`" step before the
  dev workspace step, a runtime debugging section, and checklist items.
- **`rudder-core` / `rudder-setup`.** Says that `rudder-cli sources` needs the two
  experimental variables only before rudder-cli 2.1.0. The recipes still export them.
- **`rudder-cli` / `rudder-typer-workflow`**. After the build, fire the event
  and confirm the payload locally.
- **`rudder-mcp` / `rudder-mcp-workflow`**. Optional step 0 in the
  instrumentation verification workflow, to capture locally before applying the
  tracking plan. `rudder-mcp` 0.0.5 to 0.0.6.

- **`rudder-core` / `rudder-setup`.** The skill sets `RUDDERSTACK_CLI_SKILL=rudder-setup`
  on every rudder-cli command it runs. rudder-cli 1.4.0 and later read the variable
  (rudderlabs/rudder-iac#1054) and add the name to the usage telemetry and to the
  User-Agent of API calls. An older rudder-cli ignores it, and one with telemetry
  turned off sends neither.

- **`rudder-core` 0.0.18 / `rudder-setup`.** The skill matches rudder-cli 2.1.0.
  `sources listen` needs no experimental variable, `workspace info` with no token
  exits 3, and the skill branches on exit codes 2, 3 and 4 where it matched message
  text. A new `references/cli-notes.md` covers `apply --json`, the write key in
  `workspace event-stream-sources list --json`, `auth login --json`, the stderr
  output and 5 minute limit of `auth login`, a Linux host with no keychain, the plain
  text token that `--with-token` stores, EU routing, telemetry and
  `RUDDERSTACK_CLI_DEVICE_NAME`. The upgrade prompt lists the 2.0.0 and 2.1.0 breaking
  changes, and a source build that reports 0.0.0 is no longer told to upgrade.
  `NAME: ""` fails validation on a required secret, a `RUDDER_<NAME>` variable does
  not rescue an empty var-file line, and `unique`, `onlyForSourceTypes` and the extra
  `docs destination` fields are described.

- **`rudder-cli` 0.0.8 / `rudder-cli-setup`, `rudder-cli-workflow`, `rudder-transformations`, README.**
  The skills match rudder-cli 2.1.0. `rudder-cli-workflow` drops `validate --verbose`,
  uses the real error text, lists `apply --json`, `validate --json`, `destroy` and the
  exit codes 0 to 4, names every plan section, and tells the agent to point `-l` at the
  spec folder because `-l ./` parses every YAML file under it. The plain accounts table
  no longer needs a terminal from 2.1.0. `rudder-cli-setup` adds exit codes,
  `auth login --json`, the 5 minute sign-in limit, token expiry warnings, EU routing and
  the API URL variable, telemetry and its opt-out, `RUDDER_CLI_VERSION`, the keychain
  failure on Linux and what `--with-token` stores, and says what 2.x changed.
  `rudder-transformations` uses `transformEvent` for Python and describes
  `transformations test` as a remote test that stages unpublished versions, writes
  `test-results.json` and needs `--force` on a second run. The README names
  `rudder-cli typer` and its four platforms.

- **`rudder-core` 0.0.17 / instrumentation, catalog, tracking plan, data graph and
  debugging skills.** The YAML in these skills now validates with `rudder-cli` 2.1.0:
  plural kinds, `id` lists, `#kind:id` references, snake_case config, `event_type`, and
  rules in the tracking plan. Unplanned events are handled with the `drop_*` settings on
  the event stream source, not `governance` on the plan. Removed `validate --verbose`,
  `rudder-cli get`, `typer init` and the `log` and `forward` modes, which do not exist.
  Non-interactive `apply` examples pass `--confirm=false`, and the skills list the exit
  codes. The catalog and tracking plan skills have a variants and discriminator section.
  The data graph skill fixes the worked example, the column description limit and the
  troubleshooting messages, and says that `data-graphs validate` checks the warehouse.
  `rudder-environment-check` checks the CLI version.

- **`rudder-cli` 0.0.7 / `rudder-import-and-evolve`.** Documents the real `imported/`
  layout, the `metadata.import` shape, what import covers, the secrets var file, and
  that import refuses an existing `imported/` or a project with pending changes.
  Removes `--force`, `--resources` and re-import to overwrite. The evolution patterns
  are `rudder/v1` specs that pass `validate`.

- **`rudder-ai-events` 0.0.13.** The skills no longer name an SDK or checker release.
  .NET plans resolve the latest `RudderStack.AI` from NuGet like the other SDKs, with
  0.19.2 as the floor (earlier releases lack the `System.Text.Json` security floor).
  Verification resolves the latest Go `cmd/aicheck` and .NET `RudderStack.AI.Check`
  and runs that exact version (SDK-7546).

- **`rudder-ai-events` 0.0.12.** .NET plans and recipes pin `RudderStack.AI` 0.19.1,
  the latest release; 0.19.x changed only the checker, so the recipes are unchanged.
  The plugin README gives the non-interactive Skills CLI command the RudderStack app
  uses. `docs/installation.md` drops the pre-release sections and gives the real
  global paths for Cursor and Codex (`~/.agents/skills/`). The plugin names Cursor again
  instead of Grok Build, until Cursor's deep links and config IDs change (SDK-7546).

- **`rudder-core` 0.0.16 / `rudder-setup`.** Step 8 no longer waits for delivery
  counts once the payload is confirmed at a readable destination, and the agent does
  not end its turn to wait for a count it will not be resumed for (CFD-174).

- **`rudder-core` 0.0.15 / `rudder-setup`.** Step 1's `cli_features` probe prints
  `old-sign-in` for a rudder-cli without browser sign-in, and the skill offers the
  upgrade before it signs in. Before, 1.4.0 passed as `ok` (CFD-172).

- **`rudder-ai-events` 0.0.11** — fixes browser status contracts, Python streaming
  and Go feedback/capture guidance. Approval preserves unresolved identity questions;
  four-section plans include required test infrastructure and reuse approved pins.
  Verification covers finalization paths and exercised models, with advanced audits
  loaded on demand.
  .NET verification uses the released .NET checker.

- **`rudder-ai-events` 0.0.10** — added production fill-rate audits against legacy
  calls, stateless MCP per-call account and client-info planning, follow-up
  tickets for accepted trade-offs, tool-result error classification and
  server-version coverage. Review fixes require MCP-capable SDK pins
  (`@rudderstack/ai` / `rudderstack-ai` 0.10.0, `ai-sdk-go` v0.6.0),
  retain verified user identity with per-call workspace mapping, and audit
  unique call pairs and lost workspace identity. MCP `request_context` is
  opt-in from those SDKs: plans default it off and verify expects it only
  when enabled.
  Production lessons add provider/model and legacy-cost checks, legacy-table consumers, background attribution and per-user panel parity; setup and instrumentation preserve non-content extras, feedback and client events while the server switch is unknown.

- **`rudder-ai-events` 0.0.9.** Added .NET SDK 0.18.0 (spec v0.4) coverage to setup, instrument and verify: NuGet and ASP.NET Core discovery, exact core/integration pins, OpenAI and IChatClient tracking, interactions, tasks, feedback, official C# MCP servers, identity and bounded shutdown. Verification uses the Track-only .NET recorder or mock data plane and the structural checks in `rudder-ai-events-verify` (`rudder-ai-events-verify/references/verification.md` section 6). Integration and platform gaps are documented as limits. Updated SDK listings and marketplace descriptions.

- **`rudder-cli` 0.0.6, `rudder-core` 0.0.14, `rudder-mcp` 0.0.5; `docs/installation.md`, `templates/AGENTS.md`.**
  Sign in rudder-cli with the browser flow of `rudder-cli auth login`, which needs rudder-cli 2.0.0 or later (CFD-107).
  An agent runs it and shows the user the code and URL. `RUDDERSTACK_ACCESS_TOKEN` stays the fallback for CI, SSH and containers.

- **`rudder-core`, `rudder-mcp`.** Send feedback at a blockage. `rudder-setup`,
  `rudder-destination-debugging`, `rudder-instrumentation-debugging` and
  `rudder-mcp-workflow` now call the MCP server's `submit_feedback` tool once when the
  user's goal is held up by a bug or a missing capability, with the category and
  capability to use for each kind of wall, what to write in the tool's required
  `feedback` description, what to keep out of it (payloads, credentials, customer data),
  what not to report, and the line to tell the user. `rudder-mcp-workflow` lists the tool
  in its catalog. Skipped when the tool is not in the agent's tool list.
  `rudder-core` is now 0.0.13 and `rudder-mcp` 0.0.4.

- **`rudder-core` / `rudder-setup`; `docs/installation.md`.** Added a Codex CLI
  token check and a restart command for sessions that hide an exported
  `RUDDERSTACK_ACCESS_TOKEN` from shell tools. The command starts a fresh process
  and inherits the terminal environment. If the token remains filtered, the
  skill now checks policy filters or uses a saved CLI login instead of retrying.
  Documented how to give Codex CLI access to the CLI home log when the sandbox
  blocks even `rudder-cli --version`.
  `rudder-core` is now 0.0.12.
- **`rudder-core`, `rudder-cli`, `rudder-profiles`, `rudder-ai-events`, `rudder-terraform`.**
  Add a plugin README to each (contents, install, data handling) for directory
  submissions.

- **`rudder-mcp`.** Add a plugin README (contents, install, data handling) for
  directory submissions.

- **`rudder-ai-events` 0.0.7** — tightened setup, instrumentation and verification
  with rollout lessons: install and Agent SDK upgrade preflight, durable usage
  snapshot cleanup, feedback eligibility, browser render/context handling,
  result-aware write rules, tracking-plan coverage and CI integration checks.

- **`rudder-ai-events` / `rudder-ai-events-setup`, `rudder-ai-events-instrument`,
  `rudder-ai-events-verify`.** Update the unreleased 0.0.6 plugin to spec v0.4:
  `@rudderstack/ai` and `rudderstack-ai` 0.8.0, `ai-sdk-go` v0.4.0,
  provider integrations v0.3.0 and `cmd/aicheck` v0.2.0. Discovery plans
  one-shot buttons with the SDK's conversation-ID default, repeated HITL
  pauses with in-process or JSON snapshot resume, and per-event sampling for
  high-volume MCP and per-call sources. Legacy mappings and recipes now use
  blocked answers and denied tools, confidence, credits and usage limits,
  per-call timing, purpose, fallback and BYOK, agent versions, variants,
  compactions and context-limit errors, declared-tool MCP names and result
  sizes, and the added client controls and feedback fields. Verification
  checks v0.4 server events, v0.2 client events, segment totals and final pause
  metrics; SDK checkers accept 0.3.0 and 0.4.0 captures. Removes the five known
  limits these APIs resolve; plugin version stays 0.0.6.
- **`rudder-cli` / `rudder-cli-setup`, `rudder-cli-workflow`, `rudder-transformations`,
  `rudder-import-and-evolve`; `rudder-core` / `rudder-instrumentation-debugging`.**
  Agents now check auth with `rudder-cli workspace info --json` and read the token
  from `RUDDERSTACK_ACCESS_TOKEN`. Every place that tells an agent to run
  `rudder-cli auth login` now says that the command prompts on a terminal, that
  the agent should ask the user to export the variable instead, and that it must
  never ask the user to paste a token into the chat. rudder-cli-setup documents
  that the variable wins over the token saved by `auth login`.
- **`rudder-cli` / `rudder-cli-workflow`, `rudder-transformations`,
  `rudder-import-and-evolve`; `rudder-mcp` / `rudder-mcp-workflow`.** Apply
  commands an agent runs now carry `--confirm=false`. That flag applies with
  no prompt, and the rudder-cli skills' `allowed-tools` pre-approve
  `rudder-cli`, so each of these applies says the agent first shows the user
  the dry run and waits for an explicit yes. The interactive iteration loop in
  rudder-cli-workflow is labelled as being for a person at a terminal.
  rudder-import-and-evolve says its reference examples need the same flag and
  the same yes when an agent runs them. In the multi-workspace flows, an agent
  checks that `rudder-cli workspace info --json` shows the target workspace ID
  before each dry run, because `apply` writes to the workspace of the CLI's
  token. Those flows are rudder-mcp-workflow's Dev and Prod pattern and its
  Instrumentation Verification Workflow, and the Promote Changes example in
  rudder-import-and-evolve. The expected ID comes from the user or from the
  import, never from a spec's `metadata.import`, which a copied spec brings
  from another workspace. Changing that workspace means the user restarts the
  agent with that workspace's token. The Promote Changes example now switches
  workspaces between steps.
- **`rudder-core` / `rudder-code-first-instrumentation`.** The dev and prod
  applies in Phase 6 first check that `rudder-cli workspace info --json` shows
  the target workspace, and the prod step switches the CLI to the prod
  workspace before it applies.
- **Versions.** `rudder-cli` 0.0.3 to 0.0.5, `rudder-mcp` 0.0.2 to 0.0.3,
  `rudder-core` 0.0.6 to 0.0.10.

- **Breaking (repo layout):** renamed the top-level `skills/` directory back to
  `plugins/` (reverting the earlier `plugins/` → `skills/` rename). Each plugin
  lives at `plugins/<plugin>/skills/<skill>/SKILL.md`; marketplace `source` fields
  were updated to match. The rename to `skills/` was unnecessary — skills.sh
  discovery is manifest-driven and name-agnostic — and it broke cursor.directory,
  whose parser derives a skill's name from the first `skills/` path segment and so
  collapsed every plugin's skills into a single mis-named entry. `npx skills add`
  and Claude Code install UX are unchanged.

### Fixed

- **Docs links.** The `rudder-ai-events-setup` skill and the README pointed at
  `/docs/dev-tools/rudder-cli/` and `/docs/features/ruddertyper/`, which answered 404.
  They now link to `/docs/rudder-cli/` and `/docs/rudder-cli/ruddertyper-v2/`.

- **`rudder-cli` / `rudder-cli-setup`, `rudder-typer-workflow`; `docs/installation.md`;
  `examples/typer-workflow`.** The rudder-cli install instructions now point at
  files that exist. rudder-cli-setup named raw binaries such as
  `rudder-cli_darwin_arm64` that no release has. It now downloads the
  `install.sh` attached to the latest rudder-iac release into a new temporary
  folder and runs it. The script installs that release's archive (the arm64
  build under Rosetta) after checking it against the release's checksums file,
  and puts `rudder-cli` in `~/.local/bin`. When the download of the script gets
  a 404 because a release that just came out is still uploading its files, the
  agent waits a minute and tries again, up to 10 times. It does not retry an
  error the script itself prints, and when a sandbox keeps the script from
  writing to `~/.local/bin` or reaching github.com, it asks the user to run the
  install outside the sandbox instead of installing into the project. When
  `~/.local/bin` is not on PATH, the
  agent runs `"$HOME/.local/bin/rudder-cli"` for the rest of the session, gives
  the user that path for any rudder-cli command they run, and shows the
  `export PATH` line in its closing summary, or when it stops earlier. The
  installation guide named a Homebrew tap that does not exist, the typer example installed
  `@rudderlabs/rudder-cli` from npm, which does not exist, and
  rudder-typer-workflow's CI reference used a `rudderstack/setup-rudder-cli`
  action that does not exist. The guide now gives the same install, and
  both CI examples download the release archive and check its checksum.
- **`rudder-cli` / `rudder-cli-setup`, `rudder-cli-workflow`, `rudder-transformations`.**
  Replaced `RUDDER_ACCESS_TOKEN` with `RUDDERSTACK_ACCESS_TOKEN`, the variable
  rudder-cli reads (rudder-iac `cli/internal/config/config.go:86`).
- **`rudder-cli` / `rudder-cli-workflow`, `rudder-transformations`.** Removed
  `rudder-cli plan`, which does not exist; `rudder-cli apply --dry-run` is the
  plan. Removed `rudder-cli export` from the transformations command table for
  the same reason.
- **`rudder-cli` / `rudder-cli-workflow`.** Corrected what `apply` deletes. It
  plans a delete for every CLI-managed resource (one with an external id) in the
  workspace that the local project does not declare, across all providers.
  Resources created in the dashboard have no external id and are never touched.
  The old text said every remote resource of any kind was deleted.

- **`rudder-profiles` / `rudder-profiles-setup`, `rudder-profiles-update`** —
  quoted the `description` frontmatter. An unquoted `: ` (colon-space) made the
  skills.sh CLI's YAML parser read it as a nested mapping and reject the
  frontmatter, silently dropping both skills from skills.sh (21/23 → 23/23 now).

### Added

- **`examples/instrumentation-e2e/`** — a runnable end-to-end example of the catalog
  → typed client → call sites workflow: a storefront app whose analytics client is
  generated from YAML on disk with `typer generate --local` (no workspace, apply or
  auth), a `tp-sync.sh` with provenance recording and a `--check` mode, a CI
  drift-check workflow, tests pinning the late-binding contract, and type-level
  assertions that fail the typecheck if the generator stops enforcing the plan.

- **`rudder-cli` / `rudder-cli-sources-listen`** (new). Runs
  `rudder-cli sources listen`, a local server that accepts events the way
  RudderStack ingestion does and prints each accepted event on stdout as one
  JSON line. The skill covers the background loop, pointing web, server and
  mobile SDKs at the listener, checks with `grep` and `jq`, CI recipes,
  `--store` for request records, and diagnosis. Requires Rudder CLI 2.1.0
  or later. `rudder-cli` 0.0.10 to 0.0.11.

- **`rudder-cli` / `rudder-cli-workflow`, `rudder-transformations`.** A
  "Variables and secrets" section on `--var-file` for `validate` and `apply`:
  `{{ .NAME }}` references in single quotes, doubling a `'` inside a value, the
  `.vars.yaml` / `.vars.yml` name rule, later files winning, `RUDDER_<NAME>`
  environment variables winning over files, the
  `error[project/var-substitution]` failure, git-ignoring the var file, and that
  substitution is on by default only from rudder-cli 0.25.0. The var file's
  one-line values are single-quoted too, since YAML reads `\` as an escape
  inside double quotes, and a `'` in a value is written as four inside those
  quotes. A multi-line value, such as a PEM key, goes in a `|` block with each
  `'` written as `''`, since single quotes would turn its line breaks into
  spaces; up to rudder-cli 0.28.0 the spec's quotes still do. The recipe
  filters the output of `validate`, the dry run, apply and
  `transformations test`, since each shows a diagnostic's source line after
  substitution, secrets included, whether the value comes from a var file or a
  `RUDDER_<NAME>` variable. Each filter drops every diagnostic's whole source
  block, so every line of a multi-line value is dropped too, and keeps the
  error lines, the plan and the test results. The filtered apply is in Step 3,
  apart from the others, so it runs only after a dry run that exits 0 and the
  user's yes.
  rudder-transformations says `transformations test` needs the same
  `--var-file` flags and the same filter.
- **`rudder-mcp` / `rudder-mcp-setup`, `rudder-mcp-workflow`.** OAuth setup
  uses Claude Code's native HTTP transport:
  `claude mcp add --transport http rudderstack https://mcp.rudderstack.com/mcp`,
  then `/mcp` and Authenticate, with no `npx` or `mcp-remote`. OAuth is the
  route for people and coding agents alike. The access-token route,
  `https://mcp.rudderstack.com/bearer-auth-mcp` with `Authorization: Bearer
  <token>` and `X-Workspace-ID` headers referenced as
  `${RUDDERSTACK_ACCESS_TOKEN}` in `.mcp.json`, is documented for sessions that
  cannot open a browser. The skills say that route has no `user_details` or
  `user_switch_workspace` tool. A "Choose the workspace" section in
  rudder-mcp-workflow tells an agent on the OAuth route to pass the workspace
  ID as `workspace_id` when the workspace tools take that argument, and to call
  `user_switch_workspace` when they do not. The MCP server is replacing
  `user_switch_workspace` with a `workspace_id` argument on every workspace
  tool, so the guidance works with both versions. When `claude mcp list`
  already shows a server at `https://mcp.rudderstack.com/mcp`, as
  `plugin:rudder-core:rudderstack` or under any other name, both skills
  authenticate that entry instead of adding a second server, and they give the
  plugin entry's name for `claude mcp login` and `claude mcp logout`.
  rudder-mcp-workflow also uses an entry at
  `https://mcp.rudderstack.com/bearer-auth-mcp` as it is, since adding a server
  under the name a project's `.mcp.json` already uses hides that entry. With the
  access-token route, rudder-mcp-setup says to disable that entry for the
  folder in `/mcp`, since its different URL would leave both servers listed.
  rudder-mcp-setup's `allowed-tools` pre-approves only the OAuth
  `claude mcp add` command, so the access-token command waits for the user's
  approval. Its troubleshooting table maps `403` `insufficient_scope` to a
  wrong `X-Workspace-ID`, `401` `bearer token authentication failed` to a
  token that expired or was revoked, and `401`
  `bearer token authorization failed` to a token refused during the workspace
  lookup.
- **`rudder-core` carries the RudderStack MCP server** — `plugins/rudder-core/.mcp.json`
  declares `rudderstack`, an HTTP server at `https://mcp.rudderstack.com/mcp` with no headers.
  Installing the plugin connects MCP; the client asks the user to sign in to RudderStack in the
  browser (OAuth) the first time a tool runs. Claude Code lists it as
  `plugin:rudder-core:rudderstack`, and cursor.directory picks up the same file.
  When the MCP tools are missing, `rudder-destination-debugging` and `rudder-environment-check`
  connect the server that is there before adding one. They find it by its URL under any name with
  `claude mcp list`, keep an access-token entry at `/bearer-auth-mcp` with the plugin's entry
  disabled, and have the user enable that entry in `/mcp` without `Authenticate` if it is
  disabled, or approve it at Claude Code's next start if it is pending approval. They have the user
  authenticate an entry at `/mcp`, and give the `claude mcp add` command,
  and a line for other agents, only when there is none. The environment check also looks for
  `list_sources` and `get_source`, which both routes have. Claude Code skips the
  plugin's entry when a hand-added HTTP server has the same URL, but keeps both beside a hand-added
  `npx -y mcp-remote` entry, so remove that one with `claude mcp remove rudderstack`. It also
  keeps both beside an access-token entry at `https://mcp.rudderstack.com/bearer-auth-mcp`, a
  different URL, so in that folder disable the plugin's entry in `/mcp`. The README says the
  server comes with plugin installs only, and how to add it after `npx skills add`.
- **`rudder-core` / `rudder-setup`.** New skill that takes an app from no analytics to one real
  event delivered to a destination the user picks, in nine steps: start, explore, goal,
  destination and secrets, plan and apply, instrument, verify locally, verify live, wrap up. The
  pipeline is rudder-cli specs in `rudder/`, and each change is a commit of its own.
  - It sets up web apps (Capacitor and Cordova included), Android (Kotlin or Java), iOS (Swift
    or Objective-C), Flutter, React Native (Expo through a development build), Unity and server
    apps. In a repository with several apps it asks which one sends events. With no app, or an
    app the user will not upgrade or cannot run, the first event goes out with curl.
  - Step 1 stops on uncommitted changes and commits an app that is not in git before it changes
    anything. When rudder-cli is missing or lacks `docs destination` and validate's secret check,
    it installs the latest release with the installer attached to it, and it uses a RudderStack
    MCP server that is already set up instead of adding a second one.
  - Step 4 writes the destination spec from what `rudder-cli docs destination` lists for the
    installed release and checks its secrets with validate, so the skill needs the first
    rudder-cli release with rudderlabs/rudder-iac#989 and #990. A webhook with no public endpoint
    gets a quick tunnel to this machine, where the agent keeps background processes, or a request
    bin.
  - The user approves the event plan, picks the destination, and says yes to every apply after
    seeing its dry run. A dry run that would delete a resource this project did not create, such
    as another project's, stops the skill.
  - Secrets and the write key go in git-ignored files, and the skill drops the spec lines
    rudder-cli prints with secrets filled in.
  - An app that already uses a RudderStack SDK keeps its source unless the user agrees to move
    it. Run in a folder whose `rudder/` came from an earlier run, the skill adds a source of the
    app's type beside the old one.
  - Step 7 checks the app's events against the plan on this machine with `rudder-cli sources
    listen` (an emulator or simulator for a mobile app). Step 8 sends a real event and confirms
    that the destination received it.
  - When the user asks, in the same session or a later one, step 9 undoes a run from the record
    it keeps in the git directory: it reverts the commits that run made, puts back the key files
    it changed, and applies, after checking that rudder-cli points at the workspace the run
    changed and that the apply removes only what the run created.

- **`rudder-ai-events`** — new plugin that onboards an existing app to RudderStack AI events
  (spec v0.3) with the `@rudderstack/ai` (Node.js), `rudderstack-ai` (Python) and `ai-sdk-go` (Go)
  SDKs. Versions are resolved at run time (0.7.0 / v0.3.0 or later); all three install from public
  registries. Node.js apps on Deno, browser-only repos whose chat backend lives elsewhere, and
  repos that generate typed tracking calls are covered.
  - `rudder-ai-events-setup` — discovers chat, background-agent, browser-client and MCP server
    surfaces (read-only) and drafts the committed `ai-events.md` plan. The plan opens with a
    customer-facing `## What changes` summary (events new / changed / removed, code touched, identity,
    data that leaves the app, impact, switch-off and rollback), then the breaking-change checks against
    legacy events, intents and outcomes, known limits and one `## Config` YAML block. Decisions the code
    answers are taken with evidence; only identity per entry point, intent lists, true blockers and
    approval are asked, in one round.
  - `rudder-ai-events-instrument` — exact-pinned install with lockfile hygiene, `configure()` with the
    existing RudderStack client, wrappers or integrations, one interaction per user turn and one task
    per background run, app-detected failures ended with a status, MCP server wrappers (one per
    endpoint), independent switches for AI and legacy events, bounded flush and shutdown, and browser
    events on the existing JavaScript SDK. Covers agent loops the app starts without awaiting, cache-write
    prices, and restoring the `tarball:` URLs pnpm drops from unrelated lockfile entries. A verify PASS
    comes before any commit or PR.
  - `rudder-ai-events-verify` — offline capture with the SDKs' recorders, a mock data plane and model
    server, or an MCP client in the server's production session mode; the SDKs' migration check
    (`npx @rudderstack/ai check`, `python -m rudderstack.ai.check`, `aicheck`) validates the AI events
    v0.3 and browser-event schemas, joins, counts, identity, content, switches and app-detected failures,
    and its `what-changes` regenerates `## What changes` from captured payloads for the PR body. The AI
    events switch is required; a no-op client stands in only when checking an older instrumentation.
- **CI / dev tooling** — both directory crawlers now run as gates against the
  working tree: cursor.directory's real `parse.ts` (vendored, pinned) via
  `scripts/cursor-preview/preview.mts`, and skills.sh's real `skills` CLI (pinned)
  via `scripts/skills-sh-check.py`. Each asserts all manifest-declared skills are
  discovered, so a layout/frontmatter regression fails CI instead of a live submission.

- **`rudder-core` / `rudder-data-graphs`** — documented the optional per-column
  `pii_mask` flag in the Data Graph YAML template: `pii_mask: true` marks a
  warehouse column as PII so its values are masked (`***`) in the Data Graph
  preview (enterprise-only; server rejects it on other plans). Added it to the
  annotated `columns:` example (including a PII-only entry with no alias), the
  **Column metadata fields** table, and the validation rules (a column entry now
  needs `name` plus at least one of `display_name` / `description` / `pii_mask`).
  Extended the **Schema visibility** pitch in `capability-comparison.md` to note
  PII columns stay masked in the preview.
- **`rudder-core` / `rudder-data-graphs`** — documented the optional per-column
  `columns:` block in the Data Graph YAML template: `display_name` (alias) and
  `description` overrides that surface in the Audience Builder. Added a worked
  `columns:` example to the annotated template, a `columns` row to the Model
  fields table, a new **Column metadata fields** reference table, and validation
  rules (sparse list; each entry needs `name` plus at least one of
  `display_name` / `description`; alias is case-insensitive-unique per model).
  Reframed the **Schema visibility** pitch in `capability-comparison.md` around
  aliases/descriptions making raw warehouse columns marketer-readable.

## [0.0.3] - 2026-06-03

### Changed

- **`rudder-cli` / `rudder-cli-workflow`** — documented
  `rudder-cli workspace accounts list` as the authoritative way to discover
  workspace account IDs. Added a "Looking up account IDs" subsection covering
  the mandatory `--json` flag in non-interactive contexts (plain output needs
  a TTY), the meaningful fields (`id` is the value for a spec's `account_id`),
  the `--category source` / `--type` filters, and the note that this surfaces
  accounts the MCP cannot (Data Graph UI / standalone warehouse connections).
- **`rudder-core` / `rudder-data-graphs`** — reframed `account_id` resolution
  around the CLI account list instead of requiring a RETL source config. Added
  **Step 4a — Resolve the warehouse `account_id`** with a "building from
  scratch / no RETL source yet" branch, a why-not-MCP note, and a
  failed-apply-on-missing-`account_id` troubleshooting entry in the YAML
  template.
- **`rudder-mcp` / `rudder-mcp-workflow`** — added a "Don't do this" item:
  don't rely on the MCP to discover account IDs (it only sees accounts behind
  a RETL source or destination); fall back to
  `rudder-cli workspace accounts list --category source --json`.
- **Breaking (repo layout):** renamed top-level `plugins/` directory to `skills/` so the [skills.sh](https://skills.sh) catalog indexer surfaces all 17 skills (it walks `skills/` but not `plugins/`). Each plugin still lives at `skills/<plugin>/skills/<skill>/SKILL.md`, mirroring the [`dbt-labs/dbt-agent-skills`](https://github.com/dbt-labs/dbt-agent-skills) layout. Marketplace manifest plugin `source` fields updated accordingly. The `npx skills add rudderlabs/rudder-agent-skills` install UX is unchanged.

### Updating from a previous install

Already installed `0.0.2` (or earlier)? Pull the new skill content:

- **Vercel Skills CLI:** `npx skills update` (or `npx skills update rudder-cli-workflow rudder-data-graphs rudder-mcp-workflow` to update only the changed skills).
- **Claude Code marketplace:** `/plugin marketplace update rudder-agent-skills`, then the updated `rudder-core`, `rudder-cli`, and `rudder-mcp` plugins are picked up automatically.
- **Manual git clone:** `cd ~/.claude/plugins/marketplaces/rudder-agent-skills && git pull`.

## [0.0.2] - 2026-05-28

### Changed

- **`rudder-core` / `rudder-data-graphs`** — documented the entity `root`
  flag (optional, entity-only, multiple roots valid, count not enforced),
  the relationship sidedness rule (declare once, never the inverse), and a
  warehouse-agnostic join-key verification step (Snowflake / BigQuery /
  Postgres / Redshift / Databricks) with a no-access fallback. Added SCD2
  surrogate-key and ingestion-timestamp modeling edge cases, a date-dimension
  anti-pattern, per-type `display_name` uniqueness, and a symmetric-name
  collision fix in the YAML template.
- **`rudder-cli` / `rudder-cli-workflow`** — documented `--confirm=false`
  for non-interactive apply (default `--confirm=true` silently no-ops in
  non-TTY contexts), the full-source-of-truth deletion semantics of `apply`,
  and `-c <config>` selection for multi-environment workspaces. Fixed the
  misleading "unexpected deletion" troubleshooting row.

## [0.0.1] - 2026-05-28

Initial public release of the `rudder-agent-skills` Claude Code plugin marketplace.

### Added

#### Plugins

- **`rudder-core`** — cross-tool RudderStack domain knowledge
  - `rudder-data-catalog` — events, properties, categories, custom types
  - `rudder-tracking-plans` — tracking plan assembly with nested properties
  - `rudder-data-graphs` — entity / event / relationship modeling for Audiences
  - `rudder-instrumentation-planning` — event taxonomy design
  - `rudder-instrumentation-debugging` — validation error diagnosis
  - `rudder-design-first-instrumentation` — taxonomy-first instrumentation workflow
  - `rudder-code-first-instrumentation` — code-first instrumentation workflow
  - `rudder-environment-check` — diagnostic for all tool prerequisites
- **`rudder-cli`** — workflows for the `rudder-cli` and `rudder-typer` CLIs
  - `rudder-cli-setup` — installation and authentication
  - `rudder-cli-workflow` — validate → dry-run → apply iteration loop
  - `rudder-import-and-evolve` — import existing resources, safe evolution patterns
  - `rudder-typer-workflow` — type-safe SDK generation (Swift, Kotlin)
  - `rudder-transformations` — transformation and library authoring
- **`rudder-mcp`** — workflows for RudderStack's hosted MCP server at `mcp.rudderstack.com`
  - `rudder-mcp-setup` — Claude Code connection walkthrough (OAuth)
  - `rudder-mcp-workflow` — AI-agent usage patterns aligned with the official catalog
- **`rudder-terraform`** — workflows for the RudderStack Terraform provider
  - `rudder-terraform-setup` — provider installation and configuration
  - `rudder-terraform-workflow` — resource and data-source usage patterns

#### Installation paths

- Vercel Skills CLI: `npx skills add rudderlabs/rudder-agent-skills` (works with 40+ coding agents)
- Claude Code plugin system: `/plugin marketplace add rudderlabs/rudder-agent-skills`
- Manual symlink / submodule / copy paths documented in `docs/installation.md`

#### Repo tooling

- `scripts/review-skills.py` — self-contained linter covering frontmatter discipline, description quality, progressive disclosure, and security hygiene
- `.githooks/pre-commit` (fast local checks) and `.githooks/pre-push` (strict gate matching CI)
- GitHub Actions workflow runs the linter, JSON manifest validation, and `claude plugin validate .` on every PR
- `step-security/harden-runner` with egress auditing on the validate workflow; all action references SHA-pinned

#### Governance and docs

- `README.md`, `CONTRIBUTING.md`, `docs/installation.md`
- `.github/pull_request_template.md` and `.github/ISSUE_TEMPLATE/{bug,skill-proposal,config}` for external contributors
- MIT License
