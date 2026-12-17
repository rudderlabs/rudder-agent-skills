---
name: rudder-tracking-plans
description: Creates and manages tracking plans that validate events against schema contracts. Use when creating or managing tracking plans that define which events are allowed for a source
allowed-tools: "Bash(rudder-cli *), Read, Write, Edit"
---

# RudderStack Tracking Plans Management

This skill teaches how to assemble events into **tracking plans** - contracts that define which events a source can send and what properties each event must have.

## What is a Tracking Plan?

A tracking plan is a schema that:
- Defines **which events** are allowed from a source
- Specifies **required vs optional properties** for each event
- Enables **validation** at event ingestion time
- Provides **governance** over what data enters your warehouse, through the source that uses the plan

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│     Source      │────▶│  Tracking Plan  │────▶│   Destination   │
│  (Web App SDK)  │     │   (Validator)   │     │   (Warehouse)   │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                               │
                        Validates events
                        against schema
```

## YAML Schema

A tracking plan is a list of rules. Each rule names one event and lists the properties that event carries, with `required` set per property. The plan is the only place where a property becomes required. The event and property definitions live in the data catalog (see `rudder-data-catalog`).

### Basic Tracking Plan

```yaml
version: rudder/v1
kind: tracking-plan
metadata:
  name: web-app
spec:
  id: web_app
  display_name: Web App Tracking Plan
  description: Events for the main e-commerce web application
  rules:
    - id: web_product_viewed
      type: event_rule
      event: "#event:product_viewed"
      properties:
        - property: "#property:product"
          required: true
        - property: "#property:session_id"
    - id: web_product_added_to_cart
      type: event_rule
      event: "#event:product_added_to_cart"
      properties:
        - property: "#property:product"
          required: true
        - property: "#property:quantity"
          required: true
```

`id` and `display_name` are required, and each rule needs an `id`, `type: event_rule` and an `event` reference. The plan `id` must be unique in the project, and so must the `display_name`.

### Rule options

```yaml
version: rudder/v1
kind: tracking-plan
metadata:
  name: profile-plan
spec:
  id: profile_plan
  display_name: Profile Plan
  rules:
    - id: identify_rule
      type: event_rule
      event: "#event:identify_user"
      identity_section: traits      # properties, traits or context.traits
      additional_properties: false  # reject properties that are not planned
      properties:
        - property: "#property:email"
          required: true
        - property: "#property:plan"
        - property: "#property:address"
          additional_properties: false
          properties:               # nested rules for an object property
            - property: "#property:city"
              required: true
            - property: "#property:zipcode"
```

| Option | Where | Description |
|--------|-------|-------------|
| `required` | property | The property must be present. Default `false` |
| `identity_section` | rule | Where the properties sit in the payload: `properties`, `traits` or `context.traits` |
| `additional_properties` | rule, property | Whether properties outside the plan are allowed |
| `properties` | property | Nested rules for an object property |
| `variants` | rule | Properties that depend on a discriminator value, see below |

## Rule Precedence

There is one place for each setting:

```
1. Tracking plan rule   required or optional, per property, per plan
2. Property definition  type and config (enum, min_length, format ...)
```

A property that is optional in one plan can be required in another, because `required` lives on the rule. Events carry no property rules, so nothing overrides anything.

## Real-World Example

See `references/ecommerce-example.md` for a complete e-commerce example showing:
- Shared event catalog used by web, mobile, and kiosk apps
- Web App tracking plan (full funnel with page attribution)
- Mobile App tracking plan (device_id attribution)
- Kiosk tracking plan (limited event set)
- Environment-specific governance (production vs development sources)
- Gradual rollout patterns

## Variants and the discriminator

A variant adds properties to a rule based on the value of one property, the discriminator.

```yaml
version: rudder/v1
kind: tracking-plan
metadata:
  name: signup-plan
spec:
  id: signup_plan
  display_name: Signup Plan
  rules:
    - id: signed_up_rule
      type: event_rule
      event: "#event:signed_up"
      properties:
        - property: "#property:tier"
          required: true            # the discriminator must be required
      variants:
        - type: discriminator
          discriminator: "#property:tier"
          cases:
            - display_name: Paid
              match: [pro, enterprise]
              properties:
                - property: "#property:seats"
                  required: true
          default:                  # a mapping with a properties list, not a bare list
            properties:
              - property: "#property:trial_days"
```

What `validate` checks in 2.1.0:

- The discriminator is one of the rule's own `properties`, with type `string`, `integer` or `boolean`.
- Mark the discriminator `required: true`. Without it `validate` still passes but warns: `discriminator property is not marked required: true, so no case or default applies when it is missing (typer-generated types still require it)`. In 2.0.0 this was an error.
- A `match` value outside the discriminator's `enum` or other constraints warns, because no valid event can reach that case.
- Base conflict error: a case or default cannot list a different property that has the same `name` as a base property of the rule. Example: `property '#property:tier_alt' has the same name 'tier' as base property '#property:tier', rename or remove one of them`. Listing the base property itself again, to make it required in one case, is valid.
- With several variants on one rule (allowed since 2.0.0), each needs its own discriminator (`discriminator '#property:tier' is already used by variant 0, each variant needs its own discriminator`), two variants cannot list different properties with the same name, and a variant cannot list another variant's discriminator.

## Governance Settings

Violation handling is not a field of the tracking plan. It is set on the event stream source that uses the plan, under `governance.validations`. The `tracking_plan` field links the source to the plan, and `config` sets the behavior per event type (`track`, `identify`, `group`, `page`, `screen`):

```yaml
version: rudder/v1
kind: event-stream-source
metadata:
  name: web-source
spec:
  id: web_source
  name: Web App
  type: javascript
  governance:
    validations:
      tracking_plan: "#tracking-plan:web_app"
      config:
        track:
          drop_unplanned_events: true       # reject events that have no rule in the plan (track only)
          drop_unplanned_properties: false  # strip properties that are not in the rule
          drop_other_violations: false      # reject events that break any other rule
          propagate_violations: true        # attach the violations to the forwarded event
```

| Setting | Behavior when `true` |
|---------|----------------------|
| `drop_unplanned_events` | Drop track events that no rule plans. Only valid under `track` |
| `drop_unplanned_properties` | Drop properties that the rule does not list |
| `drop_other_violations` | Drop events that violate any other rule (type, enum, required) |
| `propagate_violations` | Send the validation errors along with the forwarded event |

A key left out of `config` is not sent to the API. There is no `log` or `forward` mode. To observe violations without dropping events, set the three `drop_*` settings to `false` and `propagate_violations` to `true`.

## Directory Structure

```
tracking-plans/
├── web-app.yaml
├── mobile-app.yaml
├── kiosk.yaml
└── internal-tools.yaml
```

Each tracking plan in its own file for clear git history and code review. `validate` loads every YAML file under the location, so the layout is a convention. Keep the plan in its own file. If you put several documents in one file, list the events before the plan that references them, because a reference to a later document fails with `looking up event: <id> failed` (DEX-1319).

## Workflow: Creating a New Tracking Plan

### Step 1: Identify the Source

What application/SDK will use this tracking plan?
- Web app (JavaScript SDK)
- Mobile app (iOS/Android SDK)
- Server-side (Node.js SDK)

### Step 2: List Required Events

Which events from your data catalog does this source need?

```
Web App needs:
✓ Product Viewed
✓ Product Added to Cart
✓ Order Completed
✗ App Opened (mobile only)
```

### Step 3: Choose the Required Properties

For each event, what properties should be:
- **Required** for this source specifically?
- **Optional** even if required elsewhere?

### Step 4: Create the YAML

```yaml
version: rudder/v1
kind: tracking-plan
metadata:
  name: checkout-plan
spec:
  id: checkout_plan
  display_name: Checkout Tracking Plan
  description: Clear description of what source uses this
  rules:
    - id: checkout_order_completed
      type: event_rule
      event: "#event:order_completed"   # an event from the data catalog
      properties:
        - property: "#property:order_id"  # a property from the data catalog
          required: true
```

### Step 5: Validate and Apply

```bash
# Validate the whole project (offline, no login needed)
rudder-cli validate -l ./

# Preview (needs a login)
rudder-cli apply --dry-run -l ./

# Apply, after the user approves the dry run
rudder-cli apply -l ./ --confirm=false
```

Without `--confirm=false`, `apply` in a non-interactive shell prints the plan, applies nothing and exits 0.

Exit codes: 0 success, 1 unclassified failure, 2 validation failed, 3 not authenticated or no permission, 4 API rejected the request or was unreachable.

### Step 6: Connect to Source

Link the plan to the source in the source spec, as shown under Governance Settings (`governance.validations.tracking_plan`). Apply creates the source and the link together. A source that is not managed by `rudder-cli` can also be linked in the RudderStack UI: Sources, the source, Tracking Plan.

## Common Patterns

### Pattern: Environment-Specific Governance

One plan, two sources. The production source drops violations. The development source only reports them:

```yaml
# sources/web-source-production.yaml
version: rudder/v1
kind: event-stream-source
metadata:
  name: web-source-production
spec:
  id: web_source_production
  name: Web App Production
  type: javascript
  governance:
    validations:
      tracking_plan: "#tracking-plan:web_app"
      config:
        track:
          drop_unplanned_events: true
          drop_unplanned_properties: false
          drop_other_violations: true
          propagate_violations: true
---
# sources/web-source-development.yaml
version: rudder/v1
kind: event-stream-source
metadata:
  name: web-source-development
spec:
  id: web_source_development
  name: Web App Development
  type: javascript
  governance:
    validations:
      tracking_plan: "#tracking-plan:web_app"
      config:
        track:
          drop_unplanned_events: false
          drop_unplanned_properties: false
          drop_other_violations: false
          propagate_violations: true
```

### Pattern: Shared Base + Plans per source

Create a comprehensive event catalog, then each tracking plan includes only the events it needs:

```
Data Catalog: 50 events defined
├── Web App Plan: 30 events
├── Mobile Plan: 25 events
└── Kiosk Plan: 5 events
```

### Pattern: Gradual Rollout

Start permissive, tighten over time. Change the `track` block of the source:

```yaml
# Phase 1: report only
track:
  drop_unplanned_events: false
  drop_unplanned_properties: false
  drop_other_violations: false
  propagate_violations: true

# Phase 2: drop unplanned events
track:
  drop_unplanned_events: true
  drop_unplanned_properties: false
  drop_other_violations: false
  propagate_violations: true

# Phase 3: drop every violation
track:
  drop_unplanned_events: true
  drop_unplanned_properties: true
  drop_other_violations: true
  propagate_violations: true
```

## Validation Commands

```bash
# Validate the whole project. A subfolder cannot resolve references to files outside it.
rudder-cli validate -l ./

# Preview what will change (needs a login)
rudder-cli apply --dry-run -l ./

# Apply to workspace, after the user approves the dry run
rudder-cli apply -l ./ --confirm=false
```

## Common Mistakes

| Mistake | Problem | Fix |
|---------|---------|-----|
| `spec.name`, `spec.events` on the plan | `'display_name' is required`, `unknown field "events"` | Use `id`, `display_name` and `rules` |
| `urn:rudder:...` references | `'event' is not valid: must be of pattern #event:<id>` | Use `#event:<id>` and `#property:<id>` |
| Event does not exist | `looking up event: <id> failed` | Create the event in the data catalog first |
| `governance:` on the plan | `unknown field "governance"` | Set `governance.validations` on the event stream source |
| Property rules on the event | Events have no rules | Put them on the tracking plan rule |
| Duplicate plan id | `duplicate URN 'tracking-plan:<id>'` | Give each plan a unique `id` |
| Duplicate display name | `duplicate display_name '<name>' within kind 'tracking-plan'` | Give each plan a unique `display_name` |
| Too strict too fast | Breaking production SDKs | Start with report-only settings, analyze, then tighten |

## Linking to Sources

After creating and applying a tracking plan:

1. **Link the source** with `governance.validations.tracking_plan: "#tracking-plan:<id>"` in the source spec.
2. **Apply** the project.
3. **Test** by sending events and checking validation.

Events from the source will now be validated against your tracking plan schema.
