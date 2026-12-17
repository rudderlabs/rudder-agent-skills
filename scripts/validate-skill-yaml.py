#!/usr/bin/env python3
"""Validate the rudder/v1 YAML blocks in the skills with `rudder-cli validate`.

Each ```yaml block containing `version: rudder/v1` is validated on its own, offline.
Blocks are examples and fragments, so a diagnostic that only says "this reference, file
or variable is not defined here" is ignored. Everything else fails: a wrong kind, a
misspelled or camelCase key, a bad reference form, an unsupported destination type. A
deliberately wrong example opts out with <!-- skip-validate --> on the line before its
fence.

Usage: validate-skill-yaml.py [--cli rudder-cli] [root ...]   (default root: plugins)
"""
import argparse, json, os, pathlib, re, subprocess, sys, tempfile

VERSION = re.compile(r"^\s*version:\s*[\"']?rudder/v1[\"']?\s*$", re.M)
FENCE = re.compile(r"(<!-- skip-validate -->\n)?^```ya?ml\n(.*?)^```", re.S | re.M)


def blocks(text):
    return [b for skip, b in FENCE.findall(text) if not skip and VERSION.search(b)]


# Some skill examples use destination types that register only behind these flags.
ENV = {**os.environ, "RUDDERSTACK_CLI_EXPERIMENTAL": "true",
       "RUDDERSTACK_X_UNVERIFIED_DESTINATIONS": "true"}
IGNORED = re.compile(r"not found in (the project|resource graph)|looking up|no such file|path does not exist")


def validate(cli, block):
    with tempfile.TemporaryDirectory() as d:
        spec = pathlib.Path(d, "spec.yaml")
        spec.write_text(block)
        # Placeholders like {{ .API_KEY }} are real usage, so give each one a value.
        names = set(re.findall(r"\{\{\s*\.(\w+)\s*\}\}", block))
        vars_ = pathlib.Path(d, "x.vars.yaml")
        vars_.write_text("".join(f"{n}: placeholder\n" for n in names) or "{}\n")
        r = subprocess.run([cli, "validate", "--json", "--location", str(spec),
                            "--var-file", str(vars_)], capture_output=True, text=True, env=ENV)
    try:
        diags = json.loads(r.stdout)["diagnostics"]
    except (ValueError, KeyError):
        return ["validate printed no JSON diagnostics: " + (r.stdout + r.stderr).strip()]
    return [f"{x['ruleId']}: {x['message']} (line {x.get('line', 0)})" for x in diags
            if x["severity"] == "error" and not IGNORED.search(x["message"])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cli", default="rudder-cli")
    ap.add_argument("roots", nargs="*", default=["plugins"])
    args = ap.parse_args()
    checked = failed = 0
    for root in args.roots:
        for md in sorted(pathlib.Path(root).rglob("*.md")):
            for n, b in enumerate(blocks(md.read_text()), 1):
                checked += 1
                errs = validate(args.cli, b)
                if errs:
                    failed += 1
                    print(f"FAIL {md} block {n}: " + "; ".join(errs) + "\n")
    print(f"{checked} blocks checked, {failed} failed")
    sys.exit(1 if failed else 0)


main()
