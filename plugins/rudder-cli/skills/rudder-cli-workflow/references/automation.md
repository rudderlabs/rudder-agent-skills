# Automation reference for rudder-cli

Read this when a script or agent parses `validate` or `apply` output, branches on the exit code, or tears down a workspace. Checked against rudder-cli 2.1.0.

`--json` on `apply` needs `--dry-run` or `--confirm=false`. Without one of them the command fails at once with `--json needs --dry-run to preview the plan, or --confirm=false to apply it`. With `--json`, stdout holds one document and human output goes to stderr. If the project fails to load, stdout holds the `validate --json` document. `apply --json` has this shape:

```json
{
  "dryRun": true,
  "plan": {
    "operations": [{"type": "update", "urn": "transformation:my-transform", "properties": ["code"], "secretOnly": false}],
    "summary": {"create": 0, "update": 1, "delete": 0, "import": 0}
  },
  "results": []
}
```

`properties` names the changed fields and never their values. `plan` is `null` and an `error` string appears when the run failed before a plan existed. `results` is `[{"urn", "status": "ok" | "failed", "error"}]` after a real apply. `validate --json` prints `{"diagnostics": [{"ruleId", "severity", "message", "file", "line", "column"}], "summary": {"errors", "warnings"}}`.

### `destroy`

`rudder-cli destroy` deletes every CLI-managed resource in the workspace, whatever the local specs say. It has no `-l` flag, takes `--dry-run` and `--confirm=false`, and prints no workspace banner. Run `rudder-cli workspace info --json` first, run `destroy --dry-run`, and run `destroy --confirm=false` only when the user asks for it by name.

### Exit codes

| Code | Meaning | What to do |
|------|---------|------------|
| 0 | Success | Go on |
| 1 | Unclassified failure. Unknown flag, a bad `-l` path, a var file with the wrong suffix or a non-scalar value, and failed `transformations test` runs also exit 1 | Read the message |
| 2 | Validation failed | Fix the specs and run `validate` again |
| 3 | Not authenticated, or the token lacks permission | Sign in again (`rudder-cli-setup`) or ask for a token with Read-Write access |
| 4 | The API rejected the request, could not serve it, or was unreachable | Report the message. Waiting does not fix a rejected request |

Branch on the specific code or on non-zero. A check for exactly `1` no longer catches validation, auth or API failures.

## Error categories

### Syntax errors (validate catches)
- Invalid YAML structure
- Missing required fields
- Invalid field values
- File path issues
- A code file whose extension does not match `language`
- `import_name` not matching `name` in camelCase

### Semantic errors (validate catches)
- Duplicate library `import_name` values
- A transformation that imports a library the project does not define (`'<name>' imported library not found`)
- Code that the import parser cannot read (`failed to extract imports from transformation code`)

`validate` does not run the transformation code and does not check that a Python or JavaScript entry point has the right name.

### Runtime errors (apply catches)
- API authentication failures
- Permission issues
- Resource conflicts in workspace

`validate` needs no token and makes no API call, so it passes offline. `apply` fetches the workspace before it loads the project, so with no token it exits 3 before validation runs.

