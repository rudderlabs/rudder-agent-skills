# Safe Evolution Patterns

Patterns for safely evolving your tracking schema without breaking production SDKs.

Every `apply` below needs the confirmation step. `rudder-cli apply` asks for confirmation by default, and a non-interactive run prints the plan, applies nothing and exits 0. Run `rudder-cli apply --dry-run -l ./`, show it to the user, and run `rudder-cli apply -l ./ --confirm=false` only after an explicit yes. Exit codes: 0 success, 1 unclassified failure, 2 validation failed, 3 not authenticated or no permission, 4 API rejected the request or was unreachable.

## Base project

The patterns change this project. Files are `rudder/v1` specs. A property or event has no `rules`. The tracking plan lists which properties each event carries and which are required.

```yaml
# data-catalog/properties/order-properties.yaml
version: rudder/v1
kind: properties
metadata:
  name: order-properties
spec:
  properties:
    - id: order_id
      name: order_id
      type: string
    - id: order_total
      name: order_total
      type: number
    - id: session_id
      name: session_id
      type: string
    - id: shipping_street
      name: shipping_street
      type: string
    - id: shipping_city
      name: shipping_city
      type: string
```

```yaml
# data-catalog/events/events.yaml
version: rudder/v1
kind: events
metadata:
  name: events
spec:
  events:
    - id: product_view
      name: Product View
      event_type: track
    - id: order_completed
      name: Order Completed
      event_type: track
    - id: legacy_signup
      name: Legacy Signup
      event_type: track
    - id: signed_up
      name: Signed Up
      event_type: track
```

```yaml
# tracking-plans/web-app.yaml
version: rudder/v1
kind: tracking-plan
metadata:
  name: web-app
spec:
  id: web_app
  display_name: Web App Tracking Plan
  rules:
    - id: product_view_rule
      type: event_rule
      event: "#event:product_view"
      properties:
        - property: "#property:order_id"
    - id: order_completed_rule
      type: event_rule
      event: "#event:order_completed"
      properties:
        - property: "#property:order_id"
          required: true
        - property: "#property:order_total"
          required: true
        - property: "#property:shipping_street"
        - property: "#property:shipping_city"
    - id: legacy_signup_rule
      type: event_rule
      event: "#event:legacy_signup"
      properties:
        - property: "#property:session_id"
    - id: signed_up_rule
      type: event_rule
      event: "#event:signed_up"
      properties:
        - property: "#property:session_id"
```

## Pattern 1: Adding a New Property

**Scenario:** Add `discount_code` to Order Completed event.

```yaml
# data-catalog/properties/order-properties.yaml
version: rudder/v1
kind: properties
metadata:
  name: order-properties
spec:
  properties:
    - id: order_id
      name: order_id
      type: string
    - id: order_total
      name: order_total
      type: number
    - id: session_id
      name: session_id
      type: string
    - id: shipping_street
      name: shipping_street
      type: string
    - id: shipping_city
      name: shipping_city
      type: string
    - id: discount_code            # new
      name: discount_code
      type: string
      description: Applied discount code
      config:
        max_length: 50
```

```yaml
# tracking-plans/web-app.yaml: add the property to the Order Completed rule
version: rudder/v1
kind: tracking-plan
metadata:
  name: web-app
spec:
  id: web_app
  display_name: Web App Tracking Plan
  rules:
    - id: product_view_rule
      type: event_rule
      event: "#event:product_view"
      properties:
        - property: "#property:order_id"
    - id: order_completed_rule
      type: event_rule
      event: "#event:order_completed"
      properties:
        - property: "#property:order_id"
          required: true
        - property: "#property:order_total"
          required: true
        - property: "#property:shipping_street"
        - property: "#property:shipping_city"
        - property: "#property:discount_code"   # new. Start optional!
          required: false
    - id: legacy_signup_rule
      type: event_rule
      event: "#event:legacy_signup"
      properties:
        - property: "#property:session_id"
    - id: signed_up_rule
      type: event_rule
      event: "#event:signed_up"
      properties:
        - property: "#property:session_id"
```

```bash
rudder-cli validate -l ./
rudder-cli apply --dry-run -l ./
rudder-cli apply -l ./ --confirm=false   # after the user approves the dry run
```

**Safe because:** New optional property doesn't break existing SDKs.

## Pattern 2: Making a Property Required

**Scenario:** `session_id` was optional on Product View, now must be required.

`required` is set only on the tracking plan rule, so the change is one line in the plan. The phased approach is about timing, not about moving the setting.

```yaml
# Phase 1: keep it optional while SDKs roll out, and report violations on the source
# tracking-plans/web-app.yaml, rule product_view_rule
      properties:
        - property: "#property:order_id"
        - property: "#property:session_id"
```

On the source spec, keep `drop_other_violations: false` and `propagate_violations: true`, so a violation is reported and the event still flows. See `rudder-tracking-plans` for the settings.

```yaml
# Phase 2: after the SDKs send it, make it required
# tracking-plans/web-app.yaml, rule product_view_rule
      properties:
        - property: "#property:order_id"
        - property: "#property:session_id"
          required: true  # Required for this plan
```

```bash
# Apply each phase and monitor for violations
rudder-cli apply --dry-run -l ./
rudder-cli apply -l ./ --confirm=false   # after the user approves the dry run
```

**Safe because:** The violation report shows which SDKs still miss the property before it becomes a hard requirement.

## Pattern 3: Renaming an Event (Breaking Change)

**Scenario:** Rename `Product View` to `Product Viewed`.

**Never do this directly!** It breaks existing SDKs. The old and the new event can both exist during the transition, because their names differ.

```yaml
# 1. Create the new event with the correct name
# data-catalog/events/events.yaml (add the event, keep the old one)
version: rudder/v1
kind: events
metadata:
  name: events
spec:
  events:
    - id: product_view
      name: Product View          # Old (deprecated)
      event_type: track
    - id: product_viewed
      name: Product Viewed        # New name
      event_type: track
    - id: order_completed
      name: Order Completed
      event_type: track
    - id: legacy_signup
      name: Legacy Signup
      event_type: track
    - id: signed_up
      name: Signed Up
      event_type: track
```

```yaml
# 2. Add a rule for the new event, with the same properties as the old rule
# tracking-plans/web-app.yaml
version: rudder/v1
kind: tracking-plan
metadata:
  name: web-app
spec:
  id: web_app
  display_name: Web App Tracking Plan
  rules:
    - id: product_view_rule
      type: event_rule
      event: "#event:product_view"          # Old (deprecated)
      properties:
        - property: "#property:order_id"
    - id: product_viewed_rule
      type: event_rule
      event: "#event:product_viewed"        # New
      properties:
        - property: "#property:order_id"
    - id: order_completed_rule
      type: event_rule
      event: "#event:order_completed"
      properties:
        - property: "#property:order_id"
          required: true
        - property: "#property:order_total"
          required: true
        - property: "#property:shipping_street"
        - property: "#property:shipping_city"
    - id: legacy_signup_rule
      type: event_rule
      event: "#event:legacy_signup"
      properties:
        - property: "#property:session_id"
    - id: signed_up_rule
      type: event_rule
      event: "#event:signed_up"
      properties:
        - property: "#property:session_id"
```

```bash
# 3. Update SDKs to use new event name
# 4. Monitor both events in analytics
# 5. After transition period, remove the old rule and the old event
```

```yaml
# tracking-plans/web-app.yaml (after transition): the product_view rule is gone
version: rudder/v1
kind: tracking-plan
metadata:
  name: web-app
spec:
  id: web_app
  display_name: Web App Tracking Plan
  rules:
    - id: product_viewed_rule
      type: event_rule
      event: "#event:product_viewed"
      properties:
        - property: "#property:order_id"
    - id: order_completed_rule
      type: event_rule
      event: "#event:order_completed"
      properties:
        - property: "#property:order_id"
          required: true
        - property: "#property:order_total"
          required: true
        - property: "#property:shipping_street"
        - property: "#property:shipping_city"
    - id: legacy_signup_rule
      type: event_rule
      event: "#event:legacy_signup"
      properties:
        - property: "#property:session_id"
    - id: signed_up_rule
      type: event_rule
      event: "#event:signed_up"
      properties:
        - property: "#property:session_id"
```

```yaml
# data-catalog/events/events.yaml (after transition): the product_view event is gone
version: rudder/v1
kind: events
metadata:
  name: events
spec:
  events:
    - id: product_viewed
      name: Product Viewed
      event_type: track
    - id: order_completed
      name: Order Completed
      event_type: track
    - id: legacy_signup
      name: Legacy Signup
      event_type: track
    - id: signed_up
      name: Signed Up
      event_type: track
```

```bash
# 6. Apply. The dry run lists the old event and its rule under "Removed resources:"
rudder-cli apply --dry-run -l ./
rudder-cli apply -l ./ --confirm=false   # after the user approves the dry run
```

## Pattern 4: Deprecating an Event

**Scenario:** Remove `Legacy Signup` event.

```yaml
# 1. Add a deprecation notice
# data-catalog/events/events.yaml
version: rudder/v1
kind: events
metadata:
  name: events
spec:
  events:
    - id: product_view
      name: Product View
      event_type: track
    - id: order_completed
      name: Order Completed
      event_type: track
    - id: legacy_signup
      name: Legacy Signup
      event_type: track
      description: "DEPRECATED: Use 'Signed Up' instead. Will be removed 2024-06-01."
    - id: signed_up
      name: Signed Up
      event_type: track
```

```yaml
# 2. Remove the rule from the tracking plan
# tracking-plans/web-app.yaml
version: rudder/v1
kind: tracking-plan
metadata:
  name: web-app
spec:
  id: web_app
  display_name: Web App Tracking Plan
  rules:
    - id: product_view_rule
      type: event_rule
      event: "#event:product_view"
      properties:
        - property: "#property:order_id"
    - id: order_completed_rule
      type: event_rule
      event: "#event:order_completed"
      properties:
        - property: "#property:order_id"
          required: true
        - property: "#property:order_total"
          required: true
        - property: "#property:shipping_street"
        - property: "#property:shipping_city"
    # The legacy_signup rule is removed from the plan
    - id: signed_up_rule                       # Use this instead
      type: event_rule
      event: "#event:signed_up"
      properties:
        - property: "#property:session_id"
```

```bash
# 3. Communicate to SDK teams
# 4. After the deadline, delete the event from events.yaml, then:
rudder-cli apply --dry-run -l ./
rudder-cli apply -l ./ --confirm=false   # after the user approves the dry run
```

## Pattern 5: Adding a Custom Type to Existing Properties

**Scenario:** Group shipping properties into AddressType.

```yaml
# 1. Create the custom type
# data-catalog/custom-types/custom-types.yaml
version: rudder/v1
kind: custom-types
metadata:
  name: address-types
spec:
  types:
    - id: address_type
      name: AddressType
      type: object
      properties:
        - property: "#property:street"
          required: true
        - property: "#property:city"
          required: true
        - property: "#property:state"
          required: true
        - property: "#property:zipcode"
          required: true
```

```yaml
# 2. Create the properties the type lists, and the wrapper property.
# The wrapper takes the custom type as its type.
# data-catalog/properties/address-properties.yaml
version: rudder/v1
kind: properties
metadata:
  name: address-properties
spec:
  properties:
    - id: street
      name: street
      type: string
    - id: city
      name: city
      type: string
    - id: state
      name: state
      type: string
    - id: zipcode
      name: zipcode
      type: string
    - id: shipping_address
      name: shipping_address
      type: "#custom-type:address_type"
      description: Customer shipping address
```

```yaml
# 3. Add the wrapper to the Order Completed rule, and keep the old properties during the transition
# tracking-plans/web-app.yaml
version: rudder/v1
kind: tracking-plan
metadata:
  name: web-app
spec:
  id: web_app
  display_name: Web App Tracking Plan
  rules:
    - id: product_view_rule
      type: event_rule
      event: "#event:product_view"
      properties:
        - property: "#property:order_id"
    - id: order_completed_rule
      type: event_rule
      event: "#event:order_completed"
      properties:
        - property: "#property:order_id"
          required: true
        - property: "#property:order_total"
          required: true
        # Old individual properties (keep during transition)
        - property: "#property:shipping_street"
        - property: "#property:shipping_city"
        # New custom type property
        - property: "#property:shipping_address"
    - id: legacy_signup_rule
      type: event_rule
      event: "#event:legacy_signup"
      properties:
        - property: "#property:session_id"
    - id: signed_up_rule
      type: event_rule
      event: "#event:signed_up"
      properties:
        - property: "#property:session_id"
```

```bash
# 4. After SDKs migrate, remove the old properties from the rule
```

## Multi-Workspace Management

### Scenario: Dev/Staging/Production

```
workspaces/
├── development/
│   └── (imported from dev workspace)
├── staging/
│   └── (imported from staging workspace)
└── production/
    └── (imported from prod workspace)
```

The CLI loads every `.yaml` and `.yml` file under `-l`. Run each command from inside one workspace directory, never from `workspaces/`, or the three projects load as one and their ids collide.

### Switch Workspaces

```bash
# Sign in again as rudder-cli-setup says and pick the other workspace. If
# RUDDERSTACK_ACCESS_TOKEN is set, it wins: unset it first.
rudder-cli auth login

# Verify current workspace
rudder-cli workspace info --json
```

### Promote Changes

`apply` writes to the workspace of the CLI's token, whichever directory you run it in. Switch workspaces (above) before each step, and check that `workspaceID` is the directory's workspace before you apply. Take that workspace's ID from the user, or from the `workspace info --json` output recorded when the directory was imported. Never take it from `metadata.import` in the specs, because the `cp -r` steps below copy another workspace's `workspace_id` along with the files. A spec that carries another workspace's import metadata is treated as new in this workspace, so staging and production create their own resources.

```bash
# 1. Develop and test in dev workspace
cd workspaces/development
rudder-cli workspace info --json   # workspaceID must be the dev workspace
rudder-cli apply --dry-run -l ./
rudder-cli apply -l ./ --confirm=false   # after the user approves the dry run

# 2. Switch to the staging workspace, copy to staging, apply
cp -r data-catalog tracking-plans ../staging/   # overwrites files of the same name
cd ../staging
rudder-cli workspace info --json   # workspaceID must be the staging workspace
rudder-cli apply --dry-run -l ./
rudder-cli apply -l ./ --confirm=false   # after the user approves the dry run

# 3. After testing, switch to the production workspace, copy, apply
cp -r data-catalog tracking-plans ../production/
cd ../production
rudder-cli workspace info --json   # workspaceID must be the production workspace
rudder-cli apply --dry-run -l ./
rudder-cli apply -l ./ --confirm=false   # after the user approves the dry run
```

`cp -r` overwrites files of the same name in the target and keeps the rest. If the staging or production directory was imported earlier, the copy replaces its specs, including their `metadata.import` entries. Read the target's dry run before you approve it: resources that no spec names any more show as removed, and copied specs with new ids show as new.

Import writes into `imported/` (for example `imported/data-catalog/` and `imported/data-catalog/trackingplans/`). Move the files out of `imported/` into your own layout before you copy them between workspaces.
