---
name: rudder-design-first-instrumentation
description: Plans instrumentation for new features starting from product requirements before code exists. Use when building new features and need to define events as part of product definition.
allowed-tools: "Bash(rudder-cli *), Read, Write, Edit"
---

# Design-First Instrumentation

This skill guides instrumentation planning for **new features** where events are defined during product definition, before implementation begins.

## When to Use This Skill

| Scenario | Use This Skill? |
|----------|-----------------|
| Building a new feature, events not yet defined | Yes |
| Product requirements include analytics needs | Yes |
| PM and engineering collaborating on what to track | Yes |
| Existing product needs instrumentation | No — use `rudder-code-first-instrumentation` |
| Restructuring existing tracking | No — use `rudder-code-first-instrumentation` |
| LLM chat, AI agent or MCP server usage | No — use `rudder-ai-events-setup` (standard AI events via the AI SDKs) |

## The Design-First Workflow

```
┌─────────────────────────────────────────────────────────────────────┐
│                    DESIGN-FIRST INSTRUMENTATION                      │
└─────────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────┐
│ 1. REQUIREMENTS │ ← What questions must the data answer?
└────────┬────────┘
         ▼
┌─────────────────┐
│ 2. EVENT DESIGN │ ← Define events (names only, no properties yet)
└────────┬────────┘
         ▼
┌─────────────────┐
│ 3. HUMAN        │ ← PM/Eng review: Are these the right events?
│    CHECKPOINT   │
└────────┬────────┘
         ▼
┌─────────────────┐
│ 4. PROPERTY     │ ← Define properties for approved events
│    DESIGN       │
└────────┬────────┘
         ▼
┌─────────────────┐
│ 5. BUILD YAML   │ ← Create tracking plan definitions
└────────┬────────┘
         ▼
┌─────────────────┐
│ 6. IMPLEMENT    │ ← Code the feature with instrumentation
└─────────────────┘
```

## Phase 1: Requirements Gathering

Start with the questions the data must answer:

### Questions Template

```markdown
## Feature: [Feature Name]

### Business Questions
- [ ] What is the conversion rate through this feature?
- [ ] Where do users drop off?
- [ ] How long does it take users to complete the flow?
- [ ] What variations do users prefer?

### Success Metrics
- Primary: _______________
- Secondary: _______________

### Funnel Stages
1. Entry point: _______________
2. Key action: _______________
3. Completion: _______________

### Stakeholders
- PM: _______________
- Engineering: _______________
- Data/Analytics: _______________
```

## Phase 2: Event Design (Names Only)

Define events as user stories or behavioral descriptions first — **no properties yet**.

### Event Description Format

Use clear, behavioral language:

```markdown
## Events for [Feature Name]

### Event: Feature Opened
- **When:** User opens the feature for the first time in a session
- **Why track:** Measures feature discovery and initial engagement
- **Funnel position:** Entry

### Event: Configuration Started
- **When:** User begins configuring the feature
- **Why track:** Measures intent to use feature
- **Funnel position:** Middle

### Event: Configuration Completed
- **When:** User successfully completes configuration
- **Why track:** Measures successful adoption
- **Funnel position:** Completion

### Event: Configuration Failed
- **When:** User encounters an error during configuration
- **Why track:** Identifies friction points
- **Funnel position:** Error state
```

### Naming Convention

| Pattern | Example | Use For |
|---------|---------|---------|
| Feature + Action (Past Tense) | `Audience Created` | Completed actions |
| Feature + State | `Checkout Started` | State transitions |
| Object + Action | `Product Viewed` | Standard interactions |

## Phase 3: Human Checkpoint

**Critical:** Before defining properties, get alignment on events.

### Review Checklist

- [ ] Do these events answer all the business questions?
- [ ] Is the funnel complete (entry → middle → completion)?
- [ ] Are error states captured?
- [ ] Are there redundant events that can be consolidated?
- [ ] Do event names follow conventions?

### Approval Gate

```markdown
## Event Review Sign-Off

Feature: _______________
Date: _______________

Approved Events:
- [ ] Event 1: _______________
- [ ] Event 2: _______________
- [ ] Event 3: _______________

Rejected/Deferred:
- [ ] _______________

Approved by:
- PM: _______________
- Engineering: _______________
```

## Phase 4: Property Design

After events are approved, define properties for each.

### Property Design Process

For each event, ask:

1. **What context is needed to answer the business questions?**
2. **What attributes describe this action?**
3. **What will we group/filter by in dashboards?**

### Property Template

```markdown
## Event: Audience Created

### Required Properties
| Property | Type | Description | Example |
|----------|------|-------------|---------|
| audience_id | string | Unique identifier | "aud_123" |
| audience_name | string | User-provided name | "High Value Users" |
| condition_count | integer | Number of conditions | 3 |

### Optional Properties
| Property | Type | Description | Example |
|----------|------|-------------|---------|
| template_used | string | If created from template | "ecommerce-buyers" |
| creation_method | string | How it was created | "wizard" \| "manual" |

### Context (Auto-included)
- workspace_id (from session context)
- user_id (from identify)
```

### Identify Shared Patterns

Look for properties used across multiple events — these become **custom types**:

```markdown
## Shared Patterns Identified

### AudienceType (used by: Created, Updated, Deleted)
- audience_id
- audience_name
- audience_type

### ConditionType (used by: Created, Updated)
- condition_id
- condition_type
- condition_operator
```

## Phase 5: Build YAML Definitions

Convert approved designs to tracking plan YAML.

### Order of Creation

```
1. Properties      ← Individual property definitions
2. Custom Types    ← Reusable patterns identified in Phase 4
3. Categories      ← Organize events by feature/domain
4. Events          ← Name and event type
5. Tracking Plan   ← Rules: the properties each event carries, and which are required
```

Properties and custom types can reference each other, because a property can have a custom type as its type and a custom type lists properties. The CLI resolves the references in any file order. An event does not list properties. The tracking plan rule does.

### Example: Properties and custom type

```yaml
# properties/audience-properties.yaml
version: rudder/v1
kind: properties
metadata:
  name: audience-properties
spec:
  properties:
    - id: audience_id
      name: audience_id
      type: string
    - id: audience_name
      name: audience_name
      type: string
    - id: audience_type
      name: audience_type
      type: string
    - id: audience
      name: audience
      type: "#custom-type:audience_type"
    - id: condition_count
      name: condition_count
      type: integer
    - id: template_used
      name: template_used
      type: string
    - id: creation_method
      name: creation_method
      type: string
      config:
        enum:
          - wizard
          - manual
```

```yaml
# custom-types/audience-types.yaml
version: rudder/v1
kind: custom-types
metadata:
  name: audience-types
spec:
  types:
    - id: audience_type
      name: AudienceType
      type: object
      description: Core audience information
      properties:
        - property: "#property:audience_id"
          required: true
        - property: "#property:audience_name"
          required: true
        - property: "#property:audience_type"
          required: true
```

The property `audience_type` and the custom type `audience_type` share an id. That is allowed, because references carry the kind (`#property:` and `#custom-type:`).

### Example: Category, event and tracking plan

```yaml
# categories/categories.yaml
version: rudder/v1
kind: categories
metadata:
  name: categories
spec:
  categories:
    - id: audiences
      name: Audiences
```

```yaml
# events/audiences.yaml
version: rudder/v1
kind: events
metadata:
  name: audience-events
spec:
  events:
    - id: audience_created
      name: Audience Created
      event_type: track
      description: User successfully created a new audience
      category: "#category:audiences"
```

```yaml
# tracking-plans/app.yaml
version: rudder/v1
kind: tracking-plan
metadata:
  name: app
spec:
  id: app
  display_name: App Tracking Plan
  rules:
    - id: audience_created_rule
      type: event_rule
      event: "#event:audience_created"
      properties:
        - property: "#property:audience"
          required: true
        - property: "#property:condition_count"
          required: true
        - property: "#property:template_used"
        - property: "#property:creation_method"
```

### Validate and Apply

`apply` asks for confirmation by default. In a non-interactive shell it prints the plan, applies nothing and exits 0. Run the dry run, show it to the user, then apply with `--confirm=false`.

```bash
# Validate the project root (offline, no login). A subfolder cannot resolve
# references to files outside it.
rudder-cli validate -l ./

# Preview changes (needs a login)
rudder-cli apply --dry-run -l ./

# Apply to workspace, after the user approves the dry run
rudder-cli apply -l ./ --confirm=false
```

Exit codes: 0 success, 1 unclassified failure, 2 validation failed, 3 not authenticated or no permission, 4 API rejected the request or was unreachable.

## Phase 6: Implementation

With the specs validated, implement the feature with instrumentation. Apply the plan to the dev workspace before you check that events pass the source's validation. Generating a typed client with `rudder-cli typer generate --local` reads the YAML on disk and needs no apply.

### Implementation Checklist

- [ ] Tracking plan validated, and applied to the dev workspace
- [ ] Events documented for developers
- [ ] Instrumentation added at correct points in code
- [ ] Context middleware configured (workspace_id)
- [ ] Events verified locally with `rudder-cli sources listen` (`rudder-cli-sources-listen` skill)
- [ ] Tested in dev environment
- [ ] Verified events reach destination

### Code Pattern

```typescript
// Feature implementation with instrumentation
async function createAudience(config: AudienceConfig): Promise<Audience> {
  const audience = await audienceService.create(config);

  // Instrumentation
  analytics.track('Audience Created', {
    audience: {
      audience_id: audience.id,
      audience_name: audience.name,
      audience_type: audience.type,
    },
    condition_count: config.conditions.length,
    template_used: config.templateId ?? undefined,
    creation_method: config.method,
  });

  return audience;
}
```

## Collaboration Patterns

### PM-Led Event Design

```
PM writes event descriptions (Phase 2)
    ↓
Engineering reviews for feasibility
    ↓
Joint checkpoint (Phase 3)
    ↓
Engineering leads property design (Phase 4)
    ↓
PM validates properties answer questions
    ↓
Engineering implements
```

### Engineering-Led with PM Input

```
Engineering drafts events based on feature spec
    ↓
PM reviews for analytics completeness
    ↓
Joint refinement
    ↓
Engineering completes properties + implementation
```

## Real-World Examples

For complete end-to-end examples including RudderStack Audiences and Transformations features, see `references/real-world-examples.md`.

---

## Common Mistakes

| Mistake | Problem | Fix |
|---------|---------|-----|
| Skipping human checkpoint | Events don't answer business questions | Always get sign-off before properties |
| Properties before events | Scope creep, over-instrumentation | Define event names first, properties second |
| Too granular events | Data bloat, high costs | Use properties for variations, not separate events |
| Missing error states | Can't diagnose failures | Always include failure/error events |
| No shared patterns | Duplicate properties, inconsistency | Identify custom types early |
| Enum values don't match code | Type mismatches, glue code needed | Check existing code types before defining properties |

## Checklist

Before implementation:

- [ ] Business questions documented
- [ ] Events designed with behavioral descriptions
- [ ] Human checkpoint completed (events approved)
- [ ] Properties designed for each event
- [ ] Shared patterns extracted as custom types
- [ ] YAML definitions created
- [ ] `rudder-cli validate` passes
- [ ] Tracking plan applied to dev workspace (after the user approved the dry run)
- [ ] Implementation plan includes instrumentation points
