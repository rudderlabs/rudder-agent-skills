# Sign-in, regions, telemetry and upgrades for rudder-cli 2.x

Read this when a sign-in fails, the workspace is in the EU region, the user asks what the CLI sends, or the user is on rudder-cli below 2.0.0. Checked against rudder-cli 2.1.0.

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Unclassified failure. Unknown flags, a bad `-l` path and a token read error also exit 1 |
| 2 | Validation failed |
| 3 | Not authenticated, or the token lacks permission |
| 4 | The API rejected the request, could not serve it, or was unreachable |

`rudder-cli workspace info --json` with no token exits 3 and prints `access token is required`. A rejected token exits 3 as well. Use the code, not the message text, to tell a sign-in problem from an API outage (4). `rudder-cli --help` lists the codes.

## `auth login --json`

`rudder-cli auth login --json` prints one line on stdout when the sign-in succeeds:

```json
{"status":"authenticated","workspaceID":"2iKXWU4QnqclkpPIfXfsbBqrAVa","workspaceName":"My Workspace","tokenName":"rudder-cli on my-host","tokenStore":"keychain","expiresAt":"2027-03-01T00:00:00Z"}
```

`expiresAt` is present only when the sign-in page returns an expiry. The `Confirmation code:` and URL lines go to stderr, with or without `--json`. A background capture that keeps only stdout shows nothing until the sign-in ends, so capture stderr as well (for example `rudder-cli auth login 2>&1`, or `--json 2>login.err`).

`--json` cannot be combined with `--with-token`.

`RUDDERSTACK_CLI_DEVICE_NAME` replaces the host name in the token name (`rudder-cli on <name>`). Set it on shared or generically named machines so the user can tell the tokens apart in the dashboard.

## Time limit and token expiry

`auth login` waits 5 minutes for the user to approve. After that it fails with `no sign-in within 5m0s` and names `--no-browser` and `--with-token` as the ways out. Start it again, and give the user the new code.

A browser sign-in token can expire. rudder-cli records the date and, on every later command, prints a warning on stderr when the token has expired or expires within 7 days:

- `The stored access token expired on <date>. Run rudder-cli auth login to sign in again.`
- `The stored access token expires on <date>. Run rudder-cli auth login to renew it.`

Commands still run while the token is valid, and `--json` output on stdout stays clean. Tokens from `RUDDERSTACK_ACCESS_TOKEN` or from `--with-token` get no warning, so a CI job learns about an expired token from exit 3.

## Hosts with no keychain

On Linux, the keychain is the Secret Service. A container, a CI image or a bare server usually has none. Browser sign-in then fails after the user approves, with `storing token in keychain (use rudder-cli auth login --with-token where no keychain exists)`, and rudder-cli revokes the token it just created. Do not retry the browser flow. Use `rudder-cli auth login --with-token` or `RUDDERSTACK_ACCESS_TOKEN`.

`auth login --with-token` reads the first line of stdin and writes the token in plain text to the config file, `~/.rudder/config.json` by default (mode 0600). It also deletes the keychain token for that API host, if there is one. rudder-cli refuses a config file that other users can read: `config file ... is readable by other users (mode ...): run chmod 600 on it, then log in again`. `-c <path>` picks another config file.

## Regions and API URLs

`RUDDERSTACK_API_URL` (default `https://api.rudderstack.com`) and `RUDDERSTACK_APP_URL` (default `https://app.rudderstack.com`) override the `apiURL` and `appURL` keys of the config file. The app URL is the sign-in page. The API URL is where the browser sign-in redeems its code.

With the default API URL, rudder-cli reads the workspace on its first API call and switches to `https://api.eu.rudderstack.com` when the workspace region is EU. An EU user needs no variable. A custom `RUDDERSTACK_API_URL` is used as given and never switched. `workspace info --json` shows `region`, and `apply` prints `Region:` before its plan, plus an `API:` line whenever the API URL is not the US default, which includes the EU one.

## Telemetry

Telemetry is on until the user turns it off. The first run prints a notice. The CLI sends:

- the command, its flags and whether it failed
- the CLI version and a random installation id
- the CI service, the coding agent and the agent skill that run it, if any
- the workspace id, on commands that sign in
- a session id (new after 30 minutes without a command) and a project id (a keyed hash of the project directory; the directory is not sent)

It never sends spec contents, the access token or var-file values. The agent name comes from `RUDDERSTACK_CLI_AGENT`, `AI_AGENT` or the variables an agent sets, such as `CLAUDECODE` and `CODEX_SANDBOX`. `RUDDERSTACK_CLI_SKILL=<name>` names a skill, in the telemetry and in the `User-Agent` of API calls. Builds from source send nothing.

Opt out with one of these:

```bash
rudder-cli telemetry disable            # saved in the config file
export RUDDERSTACK_CLI_TELEMETRY_DISABLED=true
export DO_NOT_TRACK=1
rudder-cli telemetry status             # shows the current setting
```

Turning telemetry off is the user's choice. Tell them it is on and how to turn it off, and do not disable it for them.

## Finding spec fields

`rudder-cli docs destination` lists the destination types. `rudder-cli docs destination <type> --source <source type> --id <spec id>` prints the config keys, defaults, secret keys with their variable names and a starter spec. `rudder-cli docs source` lists the event stream source types. Both run offline, need no sign-in, and match the installed version. Add `--json` for machine-readable output.

## What 2.x changed

Upgrading from below 2.0.0 changes these behaviours. See `BREAKING_CHANGES.md` in rudder-iac for the full list.

- 2.0.0: `auth login` always signs in through the browser. A script that piped a token into `auth login` must add `--with-token`.
- 2.0.0: a variant whose discriminator is not `required: true` failed validation. 2.1.0 reports a warning instead.
- 2.1.0: failures exit 2, 3 or 4, not 1. A script that tests for exactly `1` no longer matches.
- 2.1.0: two new spec errors. A variant property with the same name as a base property, and a variant property that a closed custom type (`additionalProperties: false`) does not declare.
- 2.1.0: `sources listen` and `sources events` are generally available. `rudder-cli experimental enable sourcesListen` now fails.

Below 2.0.0, `auth login` prompts for a token on a terminal and reads stdin otherwise, so an agent gets a read error and no confirmation code.
