# CI/CD integration

The generated client is a build artifact of the catalog's state. Committing it is
right — consumers should not need the CLI to build — but a committed artifact drifts,
and a drifted client is valid code that compiles, passes tests and emits the wrong
shape. CI is the only thing that notices.

A working version of everything here is `examples/instrumentation-e2e/` in this repo.

## The one check worth having

Regenerate against the catalog's **default branch** and fail if the committed client
differs.

**The workflow is [`typed-client-drift.yml`](typed-client-drift.yml), which ships beside
this file — copy that rather than retyping it.** One job: check out the consumer, check
out the catalog's *default branch*, install a pinned rudder-cli, run `npm run tp:check`.

Four things are load-bearing, and each has bitten someone. The first three are in
that file; the fourth is not, because this workflow reaches the generator only
through `npm run tp:check`, which carries the guard itself:

- **No `paths:` filter.** A call-site-only PR touches nothing under `generated/`, and a
  catalog-only change touches nothing in the consumer repo at all — exactly the two cases
  where the committed client goes stale. A path filter skips the job when it is needed
  most.
- **The catalog's default branch**, not a ref derived from the PR. The question is "is
  this client reproducible from catalog main?", which is what makes the merge order
  mechanical rather than advisory.
- **A pinned CLI version.** Generator output can change between releases, so an unpinned
  CLI can turn a release into a diff that looks like drift and isn't.
- **`--strict`** wherever a workflow calls the generator *directly* rather than through
  `tp-sync.sh` (rudder-cli 2.0.0 and later). An unsupported event type is skipped with a
  warning on stdout, and without `--strict` the exit code is 0, so an unguarded step goes
  green with a method missing. With `--strict` the run exits 1 and writes no files. On a
  CLI older than 2.0.0, grep the output for the bare `Warning:` prefix and fail on it. Do not
  match the whole sentence, because Kotlin spells the message differently from TypeScript
  and Swift and a tighter pattern stops catching one of them.


`tp:check` regenerates into a temp directory and diffs. The whole implementation:

```bash
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
rudder-cli typer generate --local --strict --location "$CATALOG_PATH" \
    --tracking-plan-id "$TRACKING_PLAN_ID" --platform typescript \
    --output "$tmp" --option outputFileName=index.ts
diff -u src/analytics/generated/index.ts "$tmp/index.ts" \
  || { echo "run 'npm run tp:sync' and commit the result" >&2; exit 1; }
```

The snippet assumes rudder-cli 2.0.0 or later for `--strict`, and it compares the version
stamp in the header too, so it needs the release that generated the committed client.
`tp-sync.sh` blanks the stamp first. See
`examples/instrumentation-e2e/app/scripts/tp-sync.sh` for the version floor, the
fallback for older CLIs, and the provenance-writing around it.

### What it catches

- a call-site PR merged without regenerating
- a client generated from a wrong-branch or dirty catalog checkout
- a catalog change merged without the consumer being regenerated
- the merge order being violated — a consumer PR ahead of its catalog change cannot
  pass, so the ordering stops depending on reviewer memory

### Three things that make it flaky if you skip them

1. **Pin the CLI version.** The `ruddertyper` context block in every generated file
   carries `rudderCLIVersion`, and the header names the CLI too. `tp-sync.sh --check`
   blanks both before it compares, so the stamp alone never reports drift, but generated
   code can differ between releases. Bump the pin in the same PR that commits a client
   regenerated with the newer CLI.
2. **Check out the catalog's default branch**, not a ref derived from the PR.
3. **Set `TMPDIR` beside the repo** on CLIs older than 0.22.0, or the temp-file rename
   fails across volumes. Fixed upstream in 0.22.0; harmless to keep.

## Pre-commit hook

Cheaper feedback than CI, and it uses the same script:

```bash
#!/usr/bin/env bash
# .githooks/pre-commit
git diff --cached --name-only | grep -q '^src/analytics/generated/' || exit 0
npm run tp:check
```

Do not make this a *sync* hook that regenerates and stages. A hook that rewrites files
mid-commit surprises people, and regenerating from whatever branch the catalog checkout
happens to be on is exactly the failure the provenance record exists to catch.

## Multi-platform projects

One command per platform, one output directory each, all from the same catalog commit:

```bash
for p in typescript kotlin swift go; do
  rudder-cli typer generate --local --strict --location "$CATALOG_PATH" \
    --tracking-plan-id storefront --platform "$p" --output "clients/$p"
done
```

Run the drift check for every platform in one job. A plan change that reaches the web
client but not the Android one is the same drift problem wearing a different hat.

## Monorepo with the catalog in-repo

Simplest case: `--location` is a relative path and there is no second checkout, no
token, and no default-branch question.

```
repo/
├── catalog/              # data-catalog/ + tracking-plans/
└── apps/web/
    └── src/analytics/generated/
```

```yaml
on:
  pull_request:
    paths: ['catalog/**', 'apps/web/src/analytics/generated/**']
```

A `paths:` filter **is** right here, unlike the two-repo case above: both the catalog and
the client are in this PR's diff, so the paths that would make the client stale are
exactly the ones listed. The check becomes "does the committed client match the catalog
*in this PR*", which also removes the merge-order problem — both sides land in one
commit.

## Catalog not in the repo: use a snapshot

If the repo that builds the client does not hold the catalog, and you would rather not
check out a second repo in every job, save the plan once and generate from the file.
`typer snapshot` (rudder-cli 1.1.0 and later) writes a remote tracking plan to a file. It
is the only step that needs credentials.

```bash
rudder-cli typer snapshot --tracking-plan-id <id> -o tracking-plan.snapshot.json
rudder-cli typer generate --snapshot tracking-plan.snapshot.json --platform typescript -o src/analytics/generated
```

Run the first command where a token is available, commit or publish the file, and run the
second anywhere. It needs no token and makes no API calls. `--snapshot` cannot combine
with `--local` or `--tracking-plan-id`.

## Do not

- Generate at build time instead of committing. It puts the CLI, the catalog checkout
  and (for the remote flow) credentials on the critical path of every build, and hides
  catalog changes from code review — the diff in the generated client is the most
  reviewable artifact in the whole workflow.
- Run `rudder-cli apply` from the drift job. Applying mutates a workspace; a PR check
  must not. Applying belongs in a deploy job on the catalog repo, after merge.
