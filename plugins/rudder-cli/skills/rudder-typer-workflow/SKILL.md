---
name: rudder-typer-workflow
description: Generates a type-safe analytics client (TypeScript, Kotlin, Swift, Go) from a RudderStack tracking plan, including the offline `--local` flow needing no workspace, apply or auth. Use when generating typed tracking code, wiring a generated client into an app, or setting up the catalog-to-code loop.
allowed-tools: "Bash(rudder-cli *), Read, Write, Edit"
---

# RudderTyper workflow

Generate a type-safe analytics client from a tracking plan, so event names and
payload shapes are enforced by the compiler instead of by review.

Everything this skill tells you to copy ships **with the skill**, under `references/`:
`tp-sync.sh`, `client.ts` (the construction point) and `typed-client-drift.yml`. Read
those files rather than reproducing them from the prose here.

A complete runnable app around them — catalog, call sites, tests — lives at
[`examples/instrumentation-e2e/`](https://github.com/rudderlabs/rudder-agent-skills/tree/main/examples/instrumentation-e2e), which is in the repo but is *not* installed
alongside the skill.

## Ways to generate

| | Reads from | Needs auth/network | Use for |
| --- | --- | --- | --- |
| `--local` | tracking plan YAML on disk | no | the design loop, CI, monorepos with the catalog in-repo or a sibling checkout |
| default | the tracking plan in your workspace | yes | generating against a plan you did not author, or one that only exists remotely |
| `--snapshot` | a file saved by `typer snapshot` | only to write the snapshot | CI and builds where the repo does not hold the catalog |

`--local` is what makes the loop short. Generation publishes nothing, so reshaping an
event and regenerating costs a second and mutates no shared state. The remote flow
needs a workspace, a plan ID, an `apply` and an authenticated round-trip before you
can see a single type.

**Do not put `rudder-cli apply` in the iteration loop.** Applying is how a catalog
change reaches a workspace, which is a merge-time concern. It is not a prerequisite
for generating code.

## Enabling `--local`

**On rudder-cli 0.25.0 and later there is nothing to enable** — `--local` is generally
available, promoted in [rudder-iac#821](https://github.com/rudderlabs/rudder-iac/pull/821).

<details>
<summary>On 0.24.0 and earlier it sits behind two feature flags</summary>

Both must be on, and each can be an environment variable *or* a persisted setting in
`~/.rudder/config.json`:

| Gate | Environment variable | `~/.rudder/config.json` |
| --- | --- | --- |
| Umbrella experimental switch | `RUDDERSTACK_CLI_EXPERIMENTAL=true` | `"experimental": true` |
| The `localTyper` flag | `RUDDERSTACK_X_LOCAL_TYPER=true` | `"flags": { "localTyper": true }` |

The umbrella gate zeroes *every* experimental flag when off, so setting only
`RUDDERSTACK_X_LOCAL_TYPER` on a fresh install did nothing. If `"experimental": true`
was already persisted, the env var alone worked — which is why the same command could
succeed on one machine and fail on another. Both settings above are inert on 0.25.0+,
so leaving them in place is harmless. `rudder-cli experimental enable localTyper` is
the exception: on 0.25.1 it fails with `Error: experimental commands are disabled`.

</details>

Requires **rudder-cli >= 0.22.0**. Check with `rudder-cli --version` before anything
else; older versions generate a client with a different constructor (see
[The event-drop footgun](#the-event-drop-footgun)).

## Commands

There are three subcommands.

```bash
rudder-cli typer generate --platform <typescript|kotlin|swift|go> [flags]
rudder-cli typer options  --platform <typescript|kotlin|swift|go>
rudder-cli typer snapshot --tracking-plan-id <id> -o tracking-plan.snapshot.json
```

`snapshot` (rudder-cli 1.1.0 and later) saves a remote tracking plan to a file. That
needs an authenticated workspace once. `typer generate --snapshot <file>` then generates
from the file with no login and no network call, so it is the fit for CI when the build repo
does not hold the catalog and you do not want a second checkout. Go generation arrived
in 1.4.0.

There is **no `typer init`**, no `ruddertyper.yml` and no `--verbose`. Code generation
is configured entirely by flags. (`typer init` prints help and exits **0** rather than
erroring, so a script chaining `typer init && …` proceeds as if a config was written.)

`-c/--config` does exist, but it is not v1's: it is a global flag naming rudder-cli's
own `~/.rudder/config.json` — the same file the two gates above can live in — not a
codegen config. Same spelling, different flag.

| Flag | Notes |
| --- | --- |
| `--platform` | **required**: `typescript`, `kotlin`, `swift` or `go` |
| `--local` | read specs from disk instead of the workspace |
| `-l`, `--location` | project directory or spec file for `--local` (default `.`) |
| `--tracking-plan-id` | the workspace plan ID; with `--local`, the plan's `spec.id`. Optional when the project has exactly one plan — with more, the CLI lists the available IDs |
| `--tracking-plan-version` | remote only: generate a specific plan version instead of the latest (1.1.0) |
| `--snapshot` | generate from a file written by `typer snapshot`: no auth, no network (1.1.0) |
| `--strict` | fail without writing files when an event is skipped (2.0.0) |
| `-o`, `--output` | output directory (default `.`) |
| `--option k=v` | platform option, repeatable — run `typer options` for the list |

```bash
# offline, from a catalog checked out beside the app
rudder-cli typer generate \
    --local --location ../catalog \
    --tracking-plan-id storefront \
    --platform typescript \
    --output src/analytics/generated \
    --option outputFileName=index.ts
```

Combinations the CLI refuses, with the messages it prints:

| Command | Error |
| --- | --- |
| `--local` with `--snapshot` | `--local and --snapshot cannot be used together` |
| `--snapshot` with `--tracking-plan-id` | `--tracking-plan-id does not apply with --snapshot` |
| `--tracking-plan-version` with `--local` or `--snapshot` | `--tracking-plan-version only applies when generating from the remote workspace` |
| a negative `--tracking-plan-version` | `--tracking-plan-version must not be negative` |

Platform options differ per platform: `outputFileName` on all four, `packageName` on
Kotlin and Go, and `emit` (`all` or `common`) and `composeImmutable` on Kotlin. An option
the platform lacks fails the run. See `references/platforms.md` for the options table,
output shapes and SDK wiring per platform, and `references/ci-cd-integration.md` for the
drift check, pre-commit hook and multi-platform layouts.

## The loop

```
edit the catalog  ──▶  regenerate  ──▶  typecheck / build  ──▶  fix call sites
      ▲                                                              │
      └──────────  types awkward? the catalog is wrong  ◀────────────┘
```

1. **Edit the catalog** — event, properties, and the tracking-plan rule binding them.
2. **Regenerate** — `typer generate --local`. Nothing is published.
3. **Compile.** The generated types are now the contract; the compiler lists every
   call site that no longer complies.
4. **If the types fight you, fix the YAML.** Go back to 1.

Only when the call sites need no adapters do you open PRs.

### Never cast to satisfy a generated type

An `as` cast, a `?? ''`, or a sentinel like `'none'` to make a payload fit is not a
workaround — it is a finding about the catalog being suppressed.

A required property that the app cannot always supply is the most common way this
happens. The type is unsatisfiable at some call site, and the quickest way out is a
cast — which restores the build and leaves the plan asserting something false about
the data. Every consumer downstream then reads that assertion as true.

Treat an unsatisfiable generated type as a question about the contract: can this
property genuinely be present on every call? Answer it from the data, not from the
call site that is currently failing to compile.

If a property is genuinely not always available, mark it `required: false` and let it
be optional in the generated type.

## Reading the generated client

Track events are **`track`-prefixed** — `trackCheckoutStarted`, not `checkoutStarted`.
Non-track calls keep their plain names. The prefix is what keeps an event named `page`
from colliding with the SDK's own `page` method.

**Not every event type exists on every platform**, and a rule of a type the platform
does not support is *not* an error:

| Event type | TypeScript | Kotlin | Swift | Go |
| --- | :-: | :-: | :-: | :-: |
| `track`, `identify`, `group` | ✅ | ✅ | ✅ | ✅ |
| `page` | ✅ | — | — | ✅ |
| `screen` | — | ✅ | ✅ | ✅ |

For TypeScript, Kotlin and Swift this mirrors the platforms, not the generator: a screen
impression on web is a **page** call, and the same impression in a mobile app is a
**screen** call. `page` is web-only; `screen` is mobile-only. Go generates both.

It matters because **one tracking plan is routinely attached to both a web and a mobile
source.** A plan carrying both impression types is correct — each platform's client
takes the half that applies to it. What is not correct is a plan carrying only `page`
and a mobile client generated from it, which loses the impression event entirely.

That loss is silent unless you ask for an error. A `screen` rule generating for
TypeScript prints `Warning: unsupported event type "screen", skipping` **on stdout** and
exits **0**; the method is simply absent. Pass **`--strict`** (rudder-cli 2.0.0 and later)
and the same run ends with `Error: --strict: 1 event(s) skipped, no files written; see the
warnings above`, exit code 1, and nothing written to the output directory. Use it in every
sync script and CI job.

On a CLI older than 2.0.0 there is no such flag. Redirecting stdout throws away the only
signal, so capture the output and fail on `Warning:` instead. `references/tp-sync.sh` does
both: `--strict` when the CLI supports it, the grep otherwise.

Go is the exception to the table: it generates `Page` and `Screen` for both kinds of rule
and prints no warning.

Custom types become named unions/enums shared across events; a property's `enum`
becomes a union scoped to that property. Optional plan properties become optional
fields. The client also stamps a `ruddertyper` context block (platform, CLI version,
plan ID and version) onto every call, which is how you tell typed traffic apart
downstream. Generated with `--local`, the version in that block is always `0`, because a
spec on disk has no workspace version. Real versions appear only when you generate from
the workspace or from a snapshot.

Kotlin, Swift and Go clients take an SDK instance, not a resolver. Since rudder-cli 2.0.0
the Swift initializer is `RudderTyperAnalytics(analytics:trackingPlanId:trackingPlanVersion:)`.
The two plan arguments default to the values the client was generated with, so
`RudderTyperAnalytics(analytics: analytics)` still compiles. Pass both or neither.

## The event-drop footgun

The TypeScript constructor takes a **resolver, not an instance**:

```ts
export const analytics = new RudderTyper(() => window.rudderanalytics);
```

The standard RudderStack snippet installs a buffering preloader on
`window.rudderanalytics` and swaps in the real SDK when the async script lands. A
client that captured the instance at import time — before the swap — holds the
preloader forever, and every event fired after the SDK loads goes into an abandoned
queue. No error, no type error, no failed build. Events simply stop arriving.

Since 0.22.0 the constructor is resolver-only, so the unsafe form does not compile.
Construct the client **exactly once**, in one module, and export that instance.

Two related gaps to know about:

- The generated code calls `analytics.track(...)` unguarded, so an *absent* SDK (no
  write key configured) throws rather than no-opping. Absorb it in your construction
  point with a stub — `references/client.ts` is the whole file, ready to copy.
- Wrap `track` calls in `try {} catch {}` when they sit inside a `try` whose `catch`
  shows the user an error, or a blocked SDK will make a successful action report as a
  failure. Analytics must never change behaviour.

## Check the payload locally

After the build, fire each changed event from the app and confirm the payload locally with `rudder-cli sources listen` (the `rudder-cli-sources-listen` skill). Set the SDK's `dataPlaneUrl` and `controlPlaneUrl` to the listener `url`. A clean compile proves the types; the capture proves what the app sends.

## Provenance: the client is a build artifact of someone else's repo

Types come from specs on disk, so a stale or wrong-branch catalog checkout silently
produces a **different, valid-looking** client that compiles and passes tests. Nothing
in the type system notices, and the default catalog path is usually a directory that
exists and is usually on some other branch.

Write a `SOURCE.md` beside the generated client recording the catalog commit, branch
and whether the tree was dirty, and regenerate it on every sync. Check it before
committing, and when reviewing either side of the pair — it is the only thing tying
the two repos together.

**Only when the catalog is a separate repository.** Then the commit it names is already
final and the record is exact. In a single repo it cannot be: writing the hash changes
the file, which changes the hash, so it always names the previous commit, and a
mid-session regeneration records `DIRTY`. Committing that reads as evidence while
asserting something untrue — `references/tp-sync.sh` detects the case and skips the
file. When both sides land in one commit, that commit is the provenance, and the drift
check still proves the client matches the catalog.

Wrap the raw command in a small sync script rather than asking people to remember the
flags. Copy `references/tp-sync.sh`, which also enforces a
minimum CLI version (any newer release, 2.x included, works), sets `TMPDIR` beside the repo (belt-and-braces: the CLI renames a temp file onto
the target, which fails across volumes on older CLIs), and offers a `--check` mode.

### Merge order, when the catalog is a separate repo

Catalog PR **first**, consumer PR second. The committed client has to be reproducible
by regenerating off the catalog's default branch; merging the consumer first makes a
regen off main produce a different client, so the committed one drifts and its
`SOURCE.md` becomes false. Keep the catalog PR rebased on main while it is open, or a
regen off a stale branch silently drops whatever else landed.

### Enforce it in CI

The above is a convention, and conventions hold as long as everyone remembers them.
`references/typed-client-drift.yml` regenerates against the
catalog's default branch and fails if the committed client differs — which enforces
the merge order mechanically, because a consumer PR ahead of its catalog change cannot
pass. Pin the CLI version in that job, since generator output can change between
releases. `tp-sync.sh --check` ignores the version stamp in the generated header, so a
newer CLI does not report a diff on the stamp alone.

## Mixed-kind projects

`typer generate --local` registers only the data catalog provider and **skips kinds no
registered provider owns**, so `data-graphs/` and `transformations/` specs can sit
beside the catalog without breaking the load. This matters because a tracking plan
needs its catalog loaded alongside it, and the two usually only coexist at the repo
root — which is exactly where the other kinds live. `rudder-cli apply` is unaffected
and still validates every kind.

## Troubleshooting

| Symptom | Cause |
| --- | --- |
| `--local is experimental; enable it by setting both …` | rudder-cli 0.24.0 or earlier — upgrade to 0.25.0+, or set both flags |
| `required flag(s) "platform" not set` | `--platform` omitted. `--help` advertises `(default "kotlin")`, but the flag is still required |
| `unsupported platform: …` | `--platform` given an invalid value. The message lists the supported ones: `go, kotlin, swift, typescript` |
| `multiple tracking plans found, specify --tracking-plan-id` | pass the plan's `spec.id`; the error lists the available ones |
| `'kind' must be one of [...]` | the project holds a kind generation does not own, on a CLI older than 0.21.0 — upgrade |
| `cross-device link` on generate | repo on a different volume than `/tmp` on a CLI older than 0.22.0 — set `TMPDIR` beside the repo |
| `error TS2345: … not assignable to parameter of type '() => RudderAnalytics'` | you passed an SDK instance; pass a resolver |
| Events stop arriving after the SDK loads, no errors | an instance was captured at construction — the resolver is the fix |
| Generated client changes with no catalog change | a different CLI release. The header stamp changes with every release and the generated code can too. Pin the CLI |
| Regenerating drops events you did not touch | you generated from a stale catalog branch. Check `SOURCE.md` |

## Red flags — stop

- Writing a `ruddertyper.yml`, or running `rudder-cli typer init` → neither exists
- Hand-writing TypeScript types to mirror a tracking plan → TypeScript is generated
- `rudder-cli apply` inside the design loop → applying is a merge-time concern
- An `as` cast or `?? ''` to satisfy a generated type → fix the catalog
- Editing the generated file → it is overwritten on the next sync
- Constructing the client in more than one place, or with an instance
- Committing a client whose `SOURCE.md` does not match the paired catalog change
- A consumer PR with a new event and no catalog PR linked → incomplete, not "phase two"
