# pnpm lockfile repair

Load when unrelated tarball entries disappear on installation. Restore them keyed by integrity from a copy taken immediately before install, preserving uncommitted changes.

```bash
cp pnpm-lock.yaml "${TMPDIR:-/tmp}/pnpm-lock.before.yaml"   # before pnpm add
# ...pnpm add --save-exact @rudderstack/ai@<VERSION>...
python3 - "${TMPDIR:-/tmp}/pnpm-lock.before.yaml" pnpm-lock.yaml <<'PY'
import re, sys
tarballs = dict(re.findall(r"integrity: (\S+?), tarball: (\S+?)\}", open(sys.argv[1]).read()))
lock = open(sys.argv[2]).read()
restore = lambda m: f"integrity: {m[1]}, tarball: {tarballs[m[1]]}}}" if m[1] in tarballs else m[0]
open(sys.argv[2], "w").write(re.sub(r"integrity: (\S+?)\}", restore, lock))
PY
```

Other unrelated URL/order churn: use the repo's package-manager version; if it persists, stop and show the churn.
