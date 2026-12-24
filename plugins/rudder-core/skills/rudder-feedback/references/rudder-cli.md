# rudder-cli

The command-line tool for RudderStack resources as YAML specs. It includes `rudder-cli typer`.

## A problem to report

- `validate`, `apply`, `import` or another command rejects a spec that matches the documented format.
- A command exits with an error that names no cause the user can fix.
- The spec format or the command set cannot express what the user needs.
- A help text, an error message or a docs page pointed at a command, a flag or a fix that does not exist.
- A command is too slow to use, or a wait for a sync or a release runs out.

## Not a problem to report

- A validation error that the message explains and you can fix in the spec.
- Exit 3 or a 401 before the user ran `rudder-cli auth login`, or with a token that they can replace.
- A dry run that lists `Removed resources:`. This is a warning about the user's project. Stop and tell the user.
- A feature that needs a newer rudder-cli than the installed one: update first.

## Evidence

- Version: `rudder-cli --version`. First line: `rudder-cli <version>: ...`.
- `Tried:` the command and its flags without their values, such as `rudder-cli apply --dry-run`.
- `Result:` the exit code and the error code or kind, such as `exit 1, error[spec-kind-unknown]`.
- `Where:` add `spec kinds <the kinds in the failing spec>`, without names or ids.
- With `submit_feedback`: leave `tool_name` out.

## Public issues

`https://github.com/rudderlabs/rudder-iac/issues/new/choose`
