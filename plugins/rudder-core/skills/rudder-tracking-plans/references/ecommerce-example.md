# E-Commerce Tracking Plans Example

Complete example showing how different applications use the same event catalog with different tracking plans. Every file here passes `rudder-cli validate` together with the catalog in `rudder-data-catalog/references/ecommerce-example.md`.

## Scenario

An e-commerce company has:
- **Web App**: full shopping experience
- **Mobile App**: simplified checkout flow
- **Kiosk**: in-store product lookup only

Each needs different tracking rules from the same event catalog.

## Shared Events (Data Catalog)

The three events (Product Viewed, Product Added to Cart, Order Completed), their properties and custom types are defined in `rudder-data-catalog/references/ecommerce-example.md`. Events do not carry property rules. Each plan below lists the properties per event.

## Web App Tracking Plan

Full e-commerce funnel with attribution tracking:

```yaml
# tracking-plans/web-app.yaml
version: rudder/v1
kind: tracking-plan
metadata:
  name: web-app
spec:
  id: web_app
  display_name: Web App Tracking Plan
  description: Full e-commerce experience for web browsers
  rules:
    - id: web_product_viewed
      type: event_rule
      event: "#event:product_viewed"
      properties:
        - property: "#property:product"
          required: true
        # Page context is required for web attribution
        - property: "#property:page_url"
          required: true
        - property: "#property:referrer_url"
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
        - property: "#property:cart_total"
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
        - property: "#property:products"
          required: true
        # Both addresses are required for web orders
        - property: "#property:shipping_address"
          required: true
        - property: "#property:billing_address"
          required: true
```

## Mobile App Tracking Plan

Mobile-specific requirements:

```yaml
# tracking-plans/mobile-app.yaml
version: rudder/v1
kind: tracking-plan
metadata:
  name: mobile-app
spec:
  id: mobile_app
  display_name: Mobile App Tracking Plan
  description: iOS and Android shopping apps
  rules:
    - id: mobile_product_viewed
      type: event_rule
      event: "#event:product_viewed"
      properties:
        - property: "#property:product"
          required: true
        # device_id gives mobile attribution, so page_url is not planned
        - property: "#property:device_id"
          required: true
    - id: mobile_product_added_to_cart
      type: event_rule
      event: "#event:product_added_to_cart"
      properties:
        - property: "#property:product"
          required: true
        - property: "#property:quantity"
          required: true
        - property: "#property:device_id"
          required: true
    - id: mobile_order_completed
      type: event_rule
      event: "#event:order_completed"
      properties:
        - property: "#property:order_id"
          required: true
        - property: "#property:order_total"
          required: true
        - property: "#property:products"
          required: true
        # Mobile uses saved addresses, so only shipping is required
        - property: "#property:shipping_address"
          required: true
        - property: "#property:device_id"
          required: true
```

## Kiosk Tracking Plan

Limited event set for in-store kiosks:

```yaml
# tracking-plans/kiosk.yaml
version: rudder/v1
kind: tracking-plan
metadata:
  name: kiosk
spec:
  id: kiosk
  display_name: Kiosk Tracking Plan
  description: In-store product lookup kiosks
  rules:
    # Only Product Viewed: no cart or checkout on a kiosk
    - id: kiosk_product_viewed
      type: event_rule
      event: "#event:product_viewed"
      properties:
        - property: "#property:product"
          required: true
        - property: "#property:kiosk_id"
          required: true
        - property: "#property:store_id"
          required: true
```

## Linking a plan to a source

The source spec links the plan and sets what happens to violations. See the Governance Settings section of the `rudder-tracking-plans` skill for the meaning of each setting.

```yaml
# sources/web-source.yaml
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
          drop_unplanned_events: true
          drop_unplanned_properties: false
          drop_other_violations: false
          propagate_violations: true
```

## Environment-Specific Governance

One plan, two sources. The production source drops violations. The development source only reports them.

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
```

```yaml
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

## Gradual Rollout Pattern

Start permissive, tighten over time. Change the `track` block of the source:

```
Phase 1: report only
  drop_unplanned_events: false, drop_unplanned_properties: false, drop_other_violations: false, propagate_violations: true
Phase 2: drop unplanned events
  drop_unplanned_events: true,  drop_unplanned_properties: false, drop_other_violations: false, propagate_violations: true
Phase 3: drop every violation
  drop_unplanned_events: true,  drop_unplanned_properties: true,  drop_other_violations: true,  propagate_violations: true
```
