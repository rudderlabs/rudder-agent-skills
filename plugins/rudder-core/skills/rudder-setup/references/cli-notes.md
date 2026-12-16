# rudder-cli notes

Behaviour of rudder-cli 2.1.0 that the steps in SKILL.md branch on. Each item says which release added it. A
rudder-cli built from source reports version `0.0.0`, so never decide by the version string. Decide by what the
command does or lists in `--help`.

## Exit codes

From 2.1.0 a failed command exits with a code that says what failed. `rudder-cli --help` lists them.

| Exit | Meaning | What to do |
|---|---|---|
| 0 | success | Go on |
| 1 | unclassified failure | Read the message. A variable file with an empty `NAME:` line exits 1 |
| 2 | validation failed | Fix the specs and run validate again |
| 3 | not authenticated, or the token lacks permission | Sign in again, or use a token with read-write access to the workspace |
| 4 | the API rejected the request, could not serve it, or was unreachable | Read the message. Waiting does not fix a rejected request |

- Branch on the code first. Match message text only as the fallback for a rudder-cli older than 2.1.0, where every
  failure exits 1.
- A script that tests for exactly 1 no longer matches validation, auth or API failures. Test for non-zero, or for
  the specific code.
- `workspace info` with no token exits 3 before it calls the API. A 401 from the API exits 3, and so does a 403
  whose message names a missing permission. Any other 4xx exits 4, and so does a connection failure.
- The listener recipe in `verify-local.md` has its own exit codes. Its exit 4 is the recipe's guard, not
  rudder-cli's exit 4.

## Machine-readable output

- `rudder-cli apply --json` prints the plan and the results as one JSON document on stdout, and the diagnostics
  as JSON when the project fails to load. It needs `--dry-run` or `--confirm=false`, and fails at once with
  neither. All other output goes to stderr. Use it where the text filter in SKILL.md is awkward, and still show
  the user the plan in words.
- `rudder-cli workspace event-stream-sources list --json` includes each source's write key. Treat it as a secret
  in output: select the one source you need, print at most 6 characters of its key, and never write the whole
  list to a log, a file in the repository or the chat. It is a way to the write key when the MCP server is not
  connected.
- `rudder-cli auth login --json` prints one JSON line on stdout when it succeeds, with `status`
  (`authenticated`), `workspaceID`, `workspaceName`, `tokenName`, `tokenStore` and, when the token expires,
  `expiresAt`. It cannot be combined with `--with-token`. Without `--json`, the success line begins
  `Signed in to workspace`.

## Signing in

- `auth login` writes the `Confirmation code:` line and the sign-in URL to stderr, not stdout. When you start it
  in the background, capture both streams into the file you read, for example `rudder-cli auth login >log 2>&1 &`.
- It stops waiting after 5 minutes with an error that begins `no sign-in within 5m0s` and names `--no-browser` and
  `--with-token`. Start a new login then. Do not start one before that, because each run has its own code.
- The browser sign-in stores the token in the OS keychain. On Linux that is the Secret Service. A host without
  one, such as a container or a CI image, fails after the user approves with an error that begins
  `storing token in keychain`, and rudder-cli revokes the new token. Use `rudder-cli auth login --with-token`
  there, or a token in `RUDDERSTACK_ACCESS_TOKEN`.
- `auth login --with-token` reads the token from the first line of stdin, or prompts without echo on a terminal.
  It stores the token in plain text in the config file, `~/.rudder/config.json`, and deletes the keychain token.
  Say so before the user chooses it. The user pipes the token in their own terminal. Never put it in a command you
  run.
- `RUDDERSTACK_CLI_DEVICE_NAME` sets the name of the token the browser sign-in creates, `rudder-cli on <name>`.
  The default is the host name. Set it on a shared machine or one with a generic host name, so the user can tell
  the token apart under Settings, Access tokens.
- A set `RUDDERSTACK_ACCESS_TOKEN` wins over a keychain login, and a keychain login wins over the config file.

## Region

From 2.0.0, when the API URL is the default `https://api.rudderstack.com`, rudder-cli asks the workspace for its
region and sends a workspace in the EU region to `https://api.eu.rudderstack.com`. `RUDDERSTACK_API_URL`
overrides the API URL, and a non-default value turns the discovery off. The apply banner and `workspace info`
print the region.

## Telemetry

rudder-cli sends usage telemetry until the user turns it off. It names the command and its flags, the CLI version,
the workspace when the command signs in, the coding agent or CI service that runs it, and a session and a project
identifier. It never sends spec contents, tokens or secrets. Turn it off with `rudder-cli telemetry disable`, or
set `RUDDERSTACK_CLI_TELEMETRY_DISABLED=true` or `DO_NOT_TRACK=1` for one shell. `rudder-cli telemetry status`
says which applies. The probes in this skill set the first variable, so they do not count as a use.

## What an upgrade changes

Tell the user this before an upgrade from below 2.0.0 to the latest release, and install only on a yes. The
breaking changes are listed in rudder-iac's `BREAKING_CHANGES.md`.

- 2.0.0 and later. A variant's discriminator property must be `required: true`, or validate and apply fail.
  `auth login` without `--with-token` signs in through the browser and no longer reads a token from stdin.
- 2.1.0 and later. A variant property cannot conflict with a base property of the same name, and a closed custom
  type cannot declare a property only in a variant. Failures exit 2, 3 or 4 instead of 1. The `sourcesListen`
  experimental flag is gone: `experimental enable sourcesListen` fails with `unknown experimental flag`, and the
  variables for it are ignored. `sources listen` needs no variable.

The two data-catalog items matter only to a project that already has tracking plans with variants. The rest
matters to the user's scripts.
