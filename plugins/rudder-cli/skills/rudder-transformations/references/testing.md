# Testing transformations with rudder-cli 2.1.0

`rudder-cli transformations test` is a remote test. It needs sign-in and network, and it changes the workspace:

- It loads the workspace state, then stages each new or changed transformation and library there as an unpublished version. A transformation or library that does not exist yet is created, unpublished, with its spec `id` as external ID. It then runs the tests through the batch test API. Nothing is published.
- It writes `test-results.json` in the current directory, not in `-l`. A second run fails with `output file already exists: test-results.json (use --force to overwrite)`. Pass `--force`, or pick a path with `-o <file>`. The directory of `-o` must exist. Add the file to `.gitignore`.
- It exits 1 when any test fails or errors, not 2. With nothing to test it prints `No resources to test` and exits 0. A sign-in problem exits 3 and an API failure exits 4.
- `--verbose` shows the diff for each failure.

Fixtures run only when the spec has a `tests:` entry with `input` and `output` directories. Without one, the run uses the built-in default events and logs a warning. `rudder-cli transformations show-default-events` prints them: a Track, an Identify, a Page and a Screen event. A fixture checks its output only when a file of the same name sits in the output directory. Otherwise the test only checks that the code runs.

`apply` also sends each transformation's tests with the publish request. If the API rejects them, apply fails with `batch publish validation failed` and the staged versions stay unpublished.

