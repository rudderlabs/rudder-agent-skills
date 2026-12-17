# Error Reference

Detailed error codes, causes, and fixes for instrumentation debugging.

## RudderTyper Issues

### Generated Code Has Compile Errors

**Cause:** Schema changes not regenerated.

```bash
# 1. Validate the specs (offline)
rudder-cli validate -l ./

# 2. Regenerate the code from the local specs. No apply, login or network needed.
rudder-cli typer generate --local --location ./ --platform <go|kotlin|swift|typescript> --output generated/

# 3. Check for changes
git diff generated/
```

`--platform` is required. With several tracking plans in the project, add `--tracking-plan-id <plan id>`. To generate from the plan applied in the workspace, drop `--local` and pass `--tracking-plan-id`, after `apply` has run. Add `--strict` to fail without writing files when an event cannot be generated.

**Cause:** Type mismatch between schema and usage. The call passes a string where the schema says number. The compiler reports the mismatch on the generated method.

Fix: Update schema or fix code:
```yaml
# If price should be string
- id: product_price
  name: product_price
  type: string

# If price should be number (preferred)
- id: product_price
  name: product_price
  type: number
```

### Missing Properties in Generated Code

**Cause:** Property not added to the tracking plan rule for the event.

```yaml
# Property exists but not in the rule
rules:
  - id: product_viewed_rule
    type: event_rule
    event: "#event:product_viewed"
    properties:
      - property: "#property:product_id"
      # Missing: product_category won't appear in generated code
```

Fix: Add to the rule:
```yaml
properties:
  - property: "#property:product_id"
  - property: "#property:product_category"  # Add it
```

### Custom Types Not in Generated Code

**Cause:** Custom type not used by any property that a rule references.

```bash
# Check if custom type is used
grep -rn "#custom-type:product_type" .
```

Fix: Give a property the custom type, and add the property to a rule:
```yaml
- id: product
  name: product
  type: "#custom-type:product_type"   # Reference it
```

## Live Event Debugging

Reproduce with `rudder-cli sources listen` (the `rudder-cli-sources-listen` skill) before checking a workspace. The checks below apply to the captured `properties`.

Events failing validation at runtime:

### Check Event Name

Event names are **case-sensitive**:

```json
// Wrong
{ "event": "product viewed" }  // lowercase

// Right
{ "event": "Product Viewed" }  // Title Case
```

### Check Required Properties

```json
// Missing required property
{
  "event": "Order Completed",
  "properties": {
    "order_id": "123"
    // Missing: order_total, customer_email
  }
}
```

Debug: Check the tracking plan rule for the required properties:
```bash
grep -rn -A 20 "event: \"#event:order_completed\"" tracking-plans/
```

### Check Property Types

```json
// Wrong type
{
  "properties": {
    "product_price": "89.99"  // String, should be number
  }
}
```

### Check Tracking Plan Connection

Ensure source is connected to the correct tracking plan:
1. Check source configuration in RudderStack UI
2. Verify tracking plan includes the event
3. Check the governance settings on the source spec (`governance.validations.config`): `drop_unplanned_events`, `drop_unplanned_properties`, `drop_other_violations` and `propagate_violations`

## Config Options by Type

| Type | Valid Config |
|------|--------------|
| `string` | min_length, max_length, pattern, format, enum |
| `number` | minimum, maximum, exclusive_minimum, exclusive_maximum, multiple_of |
| `integer` | minimum, maximum, exclusive_minimum, exclusive_maximum, multiple_of |
| `array` | min_items, max_items, unique_items (the item type is `item_type` or `item_types` on the property) |
| `object` | additional_properties (the property list is `properties` on the custom type) |
| `boolean` | (none) |

A key that does not fit the type fails validation with `'<key>' is not applicable for type(s)`.

## Quick Reference: Error → Fix

| Error | Likely Cause | Quick Fix |
|-------|--------------|-----------|
| `looking up ... failed`, `not found in resource graph` | Typo in a reference id | Check spelling, grep for the `id:` |
| `duplicate name`, `duplicate URN` | Same name or id twice | Remove or rename one |
| `is not applicable for type(s)` | Wrong config for the property type | Match config to type, use snake_case keys |
| `cycle detected in resource graph` | Types reference each other | Restructure to avoid loops |
| `failed to parse spec` | Bad YAML | Check indentation, use YAML linter |
| Unexpected `Removed resources` | Missing file | Restore from git |
| `No changes to apply` | Files not saved | Save files, check directory |

`rudder-cli` exits 0 on success, 1 on an unclassified failure, 2 when validation fails, 3 when not authenticated or without permission, and 4 when the API rejects the request or is unreachable.
