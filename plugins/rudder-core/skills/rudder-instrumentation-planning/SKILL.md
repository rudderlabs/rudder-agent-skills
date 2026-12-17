---
name: rudder-instrumentation-planning
description: Designs event taxonomies and instrumentation strategies from business requirements. Use when designing event taxonomy from scratch or restructuring existing instrumentation strategy
allowed-tools: "Bash(rudder-cli *), Read, Write, Edit"
---

# Instrumentation Planning

This skill guides you through designing an **instrumentation strategy** - the systematic approach to deciding what events and properties to track in your application.

LLM chat, AI agents and MCP servers have a standard event set; for those surfaces use `rudder-ai-events-setup` instead of designing custom events.

## Why Planning Matters

Poor instrumentation leads to:
- **Data gaps** - Can't answer business questions
- **Data bloat** - Too many events, high costs, noise
- **Inconsistency** - Same action tracked differently across teams
- **Technical debt** - Constant schema changes breaking dashboards

Good instrumentation provides:
- **Complete funnel visibility** - Every step from acquisition to retention
- **Consistent naming** - Clear conventions everyone follows
- **Maintainable schema** - Easy to extend, hard to break
- **Actionable insights** - Data that drives decisions

## Choose Your Workflow

Different starting points require different approaches:

| Your Situation | Recommended Skill |
|----------------|-------------------|
| Building new feature, events not yet defined | `rudder-design-first-instrumentation` |
| Existing product needs instrumentation | `rudder-code-first-instrumentation` |
| Restructuring existing tracking | `rudder-code-first-instrumentation` |
| General planning guidance | Continue with this skill |

### Design-First vs Code-First

**Design-First:** Start from product requirements → define events → define properties → implement code. Best for new features where events are part of product definition.

**Code-First:** Start from existing code types → derive tracking plan → align with data governance. Best for existing products with domain types already defined.

This skill covers the general planning process. For workflow-specific guidance, see the specialized skills above.

## The Planning Process

```
┌─────────────────────────────────────────────────────────────────────┐
│                     INSTRUMENTATION PLANNING                         │
└─────────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────┐
│ 1. DISCOVERY    │ ← What questions do we need to answer?
└────────┬────────┘
         ▼
┌─────────────────┐
│ 2. TAXONOMY     │ ← What events and properties will answer them?
└────────┬────────┘
         ▼
┌─────────────────┐
│ 3. BUILD        │ ← Create the YAML definitions
└────────┬────────┘
         ▼
┌─────────────────┐
│ 4. ASSEMBLE     │ ← Group into tracking plans
└────────┬────────┘
         ▼
┌─────────────────┐
│ 5. INTEGRATE    │ ← Generate code, implement in apps
└─────────────────┘
```

## Phase 1: Discovery

### Questions to Ask Stakeholders

**Business Questions:**
- What KPIs do we track? (conversion rate, retention, revenue)
- What funnels do we analyze? (signup, checkout, onboarding)
- What experiments will we run? (A/B tests need specific events)
- What attribution do we need? (marketing channels, campaigns)

**Product Questions:**
- What are the key user journeys?
- What features do we want to measure adoption for?
- What errors/failures do we need to monitor?

**Technical Questions:**
- What platforms exist? (web, iOS, Android, server)
- What existing tracking is in place?
- What tools consume this data? (Amplitude, Mixpanel, warehouse)

### Discovery Template

```markdown
## Business Goals
- [ ] Primary KPIs: _______________
- [ ] Key funnels: _______________
- [ ] Attribution needs: _______________

## User Journeys to Track
1. _______________
2. _______________
3. _______________

## Platforms
- [ ] Web
- [ ] iOS
- [ ] Android
- [ ] Server

## Existing Tracking
- Current events: ___ events
- Issues with current: _______________
```

## Phase 2: Taxonomy Design

### Step 1: Define Event Categories

Group events by business domain:

| Category | Purpose | Examples |
|----------|---------|----------|
| `user-lifecycle` | Account actions | Signed Up, Logged In, Profile Updated |
| `ecommerce` | Purchase funnel | Product Viewed, Added to Cart, Order Completed |
| `engagement` | Feature usage | Feature Used, Content Viewed, Search Performed |
| `errors` | Failure tracking | Error Occurred, Checkout Failed |

### Step 2: Map User Journeys to Events

**Example: E-Commerce Funnel**

```
User Journey                    Events
───────────                    ──────
Browse products         →      Product Viewed
Add to cart            →      Product Added to Cart
Start checkout         →      Checkout Started
Complete purchase      →      Order Completed
```

**Example: SaaS Onboarding**

```
User Journey                    Events
───────────                    ──────
Create account         →      Signed Up
Verify email           →      Email Verified
Complete profile       →      Profile Completed
Use first feature      →      Feature Used (first_time: true)
Invite teammate        →      Team Member Invited
```

### Step 3: Identify Properties

For each event, list required context:

**Product Viewed**
- Required: product_id, product_name, product_price, product_category
- Optional: page_url, referrer_url, session_id
- Context: How did they find it? What were they looking at?

**Order Completed**
- Required: order_id, order_total, products, customer_email
- Optional: discount_code, shipping_method, payment_method
- Context: What did they buy? How much? What discounts?

### Step 4: Identify Shared Patterns

Look for properties used across multiple events:

```
Shared across all events:
- session_id
- user_id (if logged in)
- timestamp (automatic)

Shared across e-commerce events:
- product object (id, name, price, category)

Shared across Order Completed:
- address object (street, city, state, zip)
```

These become **Custom Types**.

## Phase 3: Build the Data Catalog

Every file uses `version: rudder/v1`, a plural `kind` (`properties`, `events`, `categories`, `custom-types`, `tracking-plan`) and a list of items that each have an `id`. Resources reference each other as `#<kind>:<id>`. Config keys are snake_case. See `rudder-data-catalog` for the full syntax.

### Order of Creation

```
1. Properties      ← The vocabulary
2. Custom Types    ← Reusable validation patterns
3. Categories      ← Organization
4. Events          ← The actions (name and event type)
5. Tracking plans  ← Which properties each event carries, per source (Phase 4)
```

An event does not list properties. The tracking plan rule does.

### Real-World Example: E-Commerce Store

**Properties:**

```yaml
# properties/ecommerce-properties.yaml
version: rudder/v1
kind: properties
metadata:
  name: ecommerce-properties
spec:
  properties:
    # Product
    - id: product_id
      name: product_id
      type: string
      description: Unique product identifier
      config:
        min_length: 1
        max_length: 128
    - id: product_name
      name: product_name
      type: string
    - id: product_price
      name: product_price
      type: number
    - id: product_category
      name: product_category
      type: string
      description: Product category
      config:
        enum:
          - Footwear
          - Clothing
          - Accessories
          - Electronics
    - id: product
      name: product
      type: "#custom-type:product_type"
    - id: products
      name: products
      type: array
      item_type: "#custom-type:product_type"
    - id: quantity
      name: quantity
      type: integer
    - id: cart_total
      name: cart_total
      type: number
    # Address, with validation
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
      description: US ZIP code
      config:
        pattern: "^[0-9]{5}(-[0-9]{4})?$"
    - id: shipping_address
      name: shipping_address
      type: "#custom-type:address_type"
    - id: billing_address
      name: billing_address
      type: "#custom-type:address_type"
    # Order and page context
    - id: order_id
      name: order_id
      type: string
    - id: order_total
      name: order_total
      type: number
    - id: customer_email
      name: customer_email
      type: string
    - id: page_url
      name: page_url
      type: string
    - id: referrer_url
      name: referrer_url
      type: string
```

**Custom Types:**

```yaml
# custom-types/ecommerce-types.yaml
version: rudder/v1
kind: custom-types
metadata:
  name: ecommerce-types
spec:
  types:
    # 1. ProductType - used by multiple events
    - id: product_type
      name: ProductType
      type: object
      description: Consolidated product information
      properties:
        - property: "#property:product_id"
          required: true
        - property: "#property:product_name"
          required: true
        - property: "#property:product_price"
          required: true
        - property: "#property:product_category"
          required: true
    # 2. AddressType - used for shipping and billing
    - id: address_type
      name: AddressType
      type: object
      description: US mailing address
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

**Categories and events:**

```yaml
# categories/categories.yaml
version: rudder/v1
kind: categories
metadata:
  name: categories
spec:
  categories:
    - id: ecommerce
      name: Ecommerce
```

```yaml
# events/ecommerce.yaml: the e-commerce funnel
version: rudder/v1
kind: events
metadata:
  name: ecommerce-events
spec:
  events:
    - id: product_viewed
      name: Product Viewed
      event_type: track
      description: User viewed a product detail page
      category: "#category:ecommerce"
    - id: product_added_to_cart
      name: Product Added to Cart
      event_type: track
      description: User added a product to their cart
      category: "#category:ecommerce"
    - id: checkout_started
      name: Checkout Started
      event_type: track
      description: User started the checkout
      category: "#category:ecommerce"
    - id: order_completed
      name: Order Completed
      event_type: track
      description: Customer completed a purchase
      category: "#category:ecommerce"
```

## Naming Conventions

### Events

| Pattern | Example | When to Use |
|---------|---------|-------------|
| Object Action | Product Viewed | Standard user actions |
| Past Tense | Order Completed | Completed actions |
| Title Case | Product Added to Cart | Always |

**Good:**
- `Product Viewed`
- `Order Completed`
- `Feature Used`

**Bad:**
- `productView` (camelCase)
- `PRODUCT_VIEWED` (screaming snake)
- `Click Product` (wrong verb)

### Properties

| Pattern | Example | When to Use |
|---------|---------|-------------|
| snake_case | product_id | Always |
| Descriptive | customer_email | Include context |
| Specific | shipping_address | Not just "address" |

**Good:**
- `product_id`
- `order_total`
- `customer_email`

**Bad:**
- `productId` (camelCase)
- `id` (too generic)
- `total` (ambiguous)

### Categories

| Pattern | Example |
|---------|---------|
| Short Title Case name | Ecommerce |
| Business area | User Lifecycle |

The category `id` is a snake_case identifier, such as `user_lifecycle`. The name needs 3 to 65 characters.

## Common Event Patterns

See `references/event-patterns.md` for standard event taxonomy patterns (e-commerce funnel, user lifecycle, feature engagement, error tracking) and anti-patterns to avoid.

## Phase 4: Assemble Tracking Plans

Group events by source or application. Each rule lists the properties the event carries and which are required:

```yaml
# tracking-plans/web-app.yaml: full funnel
version: rudder/v1
kind: tracking-plan
metadata:
  name: web-app
spec:
  id: web_app
  display_name: Web App Tracking Plan
  rules:
    - id: web_product_viewed
      type: event_rule
      event: "#event:product_viewed"
      properties:
        - property: "#property:product"
          required: true
        - property: "#property:page_url"
        - property: "#property:referrer_url"
    - id: web_product_added_to_cart
      type: event_rule
      event: "#event:product_added_to_cart"
      properties:
        - property: "#property:product"
          required: true
        - property: "#property:quantity"
          required: true
        - property: "#property:cart_total"
    - id: web_checkout_started
      type: event_rule
      event: "#event:checkout_started"
      properties:
        - property: "#property:cart_total"
          required: true
        - property: "#property:products"
          required: true
    - id: web_order_completed
      type: event_rule
      event: "#event:order_completed"
      properties:
        - property: "#property:order_id"
          required: true
        - property: "#property:order_total"
          required: true
        - property: "#property:customer_email"
          required: true
        - property: "#property:shipping_address"
          required: true
        - property: "#property:billing_address"
          required: true
        - property: "#property:products"
          required: true
```

```yaml
# tracking-plans/mobile-app.yaml: simplified
version: rudder/v1
kind: tracking-plan
metadata:
  name: mobile-app
spec:
  id: mobile_app
  display_name: Mobile App Tracking Plan
  rules:
    - id: mobile_product_viewed
      type: event_rule
      event: "#event:product_viewed"
      properties:
        - property: "#property:product"
          required: true
    - id: mobile_order_completed
      type: event_rule
      event: "#event:order_completed"
      properties:
        - property: "#property:order_id"
          required: true
        - property: "#property:order_total"
          required: true
```

## Phase 5: Integrate

### Validate and Apply

`apply` asks for confirmation by default. In a non-interactive shell it prints the plan, applies nothing and exits 0. Run the dry run, show it to the user, then apply with `--confirm=false`.

```bash
# Validate all definitions (offline, no login). Use the project root, because a
# subfolder cannot resolve references to files outside it.
rudder-cli validate -l ./

# Preview changes (needs a login)
rudder-cli apply --dry-run -l ./

# Apply to workspace, after the user approves the dry run
rudder-cli apply -l ./ --confirm=false
```

Exit codes: 0 success, 1 unclassified failure, 2 validation failed, 3 not authenticated or no permission, 4 API rejected the request or was unreachable.

### Generate Type-Safe Code

There is no `typer init` and no config file — code generation is all flags. Use
`--local` to generate straight from the specs on disk, with no workspace, apply or
auth involved:

```bash
rudder-cli typer generate \
    --local --location ./ \
    --platform typescript \
    --output ./src/analytics/generated
```

`--platform` is required (`typescript`, `kotlin`, `swift` or `go`). With several tracking plans in the project, add `--tracking-plan-id <plan id>`. Requires rudder-cli
>= 0.25.0, where `--local` went GA; on 0.24.0 and earlier it needs two feature flags.
See the `rudder-typer-workflow` skill for those, the generated client's shape, and the
provenance/CI discipline a committed client needs.

### Implement in Applications

Use generated code for type-safe tracking:

```kotlin
// Track methods are track-prefixed, and payloads are Track<Event>Properties.
val analytics = RudderAnalytics(sdk)   // Kotlin takes the SDK instance

analytics.trackProductViewed(
    TrackProductViewedProperties(
        productId = "shoes-001",
        productName = "Running Shoes",
        productPrice = 89.99,
        productCategory = CustomTypeProductCategory.FOOTWEAR
    )
)
```

## Credential Security

When planning instrumentation that involves authentication or sensitive data:

- **Never track passwords or tokens** - exclude sensitive fields from event properties
- **Hash or anonymize PII** - user emails, phone numbers should be hashed if tracked
- **Use RudderStack's PII masking** - configure masking rules for sensitive properties
- **Store workspace tokens securely** - use environment variables, never commit to git
- **Add `.env` to `.gitignore`** - protect local development credentials

## Checklist

Before finalizing your instrumentation plan:

- [ ] All business questions can be answered with planned events
- [ ] Naming conventions are documented and consistent
- [ ] Custom types created for repeated property groups
- [ ] Required vs optional clearly defined for each property
- [ ] Categories organize events logically
- [ ] Tracking plans exist for each source/platform
- [ ] Validation passes: `rudder-cli validate -l ./`

## References

- `references/event-patterns.md` - Standard event taxonomy patterns and anti-patterns
- `references/session-lifecycle-patterns.md` - When to use identify, group, and track calls
