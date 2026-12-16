# Billing model catalogue

Load when exhaustive billing coverage is requested.

List every model ID constant the app can send (grep the source and config; include each Bedrock geo-prefixed form it builds) and call the SDK's estimator after `configure()` with the plan's `prices`. No prices ship with the SDKs. For each ID in `unpriced_models` (known limit `prices_missing`), register a dummy price first (`inputPerMtok: 1, outputPerMtok: 1`), so the cost path is checked without real rates; never fail it for the missing rate. Use `verification.md` §4 for calculation APIs. Catalogue checks supplement exercised-pair tests.
