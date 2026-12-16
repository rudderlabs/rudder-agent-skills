# Real-World Code-First Instrumentation Examples

These examples demonstrate the full code-first instrumentation workflow applied to common scenarios.

## Example 1: E-Commerce Store Instrumentation

### Starting Point: Existing Code Types

```typescript
// src/types/product.ts
export enum ProductCategory {
  FOOTWEAR = 'footwear',
  CLOTHING = 'clothing',
  ACCESSORIES = 'accessories',
  ELECTRONICS = 'electronics',
}

export enum Currency {
  USD = 'usd',
  EUR = 'eur',
  GBP = 'gbp',
}

export interface Product {
  id: string;
  sku: string;
  name: string;
  category: ProductCategory;
  price: number;
  currency: Currency;
  inStock: boolean;
}
```

### Step 1: Map to Properties

```yaml
# properties/product-properties.yaml
version: rudder/v1
kind: properties
metadata:
  name: product-properties
spec:
  properties:
    - id: product_id
      name: product_id
      type: string
    - id: product_sku
      name: product_sku
      type: string
    - id: product_name
      name: product_name
      type: string
    - id: product_category
      name: product_category
      type: string
      description: Product category
      config:
        enum:
          - footwear
          - clothing
          - accessories
          - electronics
    - id: product_price
      name: product_price
      type: number
    - id: currency
      name: currency
      type: string
      description: Currency code
      config:
        enum:
          - usd
          - eur
          - gbp
    - id: quantity
      name: quantity
      type: integer
    - id: order_id
      name: order_id
      type: string
    - id: order_total
      name: order_total
      type: number
    - id: products
      name: products
      type: array
      item_type: object
```

### Step 2: Identify Events from Code

```typescript
// Found in src/services/cartService.ts
async function addToCart(product: Product, quantity: number): Promise<Cart> {
  // ... add to cart logic
}

async function removeFromCart(productId: string): Promise<Cart> {
  // ... remove logic
}

// Found in src/services/checkoutService.ts
async function completeCheckout(cart: Cart, payment: PaymentMethod): Promise<Order> {
  // ... checkout logic
}
```

Events to track:
- Product Added to Cart
- Product Removed from Cart
- Order Completed

### Step 3: Build Events and the Tracking Plan

Events carry a name and an event type. The tracking plan rules list the properties.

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
# events/ecommerce.yaml
version: rudder/v1
kind: events
metadata:
  name: ecommerce-events
spec:
  events:
    - id: product_added_to_cart
      name: Product Added to Cart
      event_type: track
      description: User added a product to their cart
      category: "#category:ecommerce"
    - id: order_completed
      name: Order Completed
      event_type: track
      description: Customer completed a purchase
      category: "#category:ecommerce"
```

```yaml
# tracking-plans/store.yaml
version: rudder/v1
kind: tracking-plan
metadata:
  name: store
spec:
  id: store
  display_name: Store Tracking Plan
  rules:
    - id: store_product_added_to_cart
      type: event_rule
      event: "#event:product_added_to_cart"
      properties:
        - property: "#property:product_id"
          required: true
        - property: "#property:product_sku"
          required: true
        - property: "#property:product_name"
          required: true
        - property: "#property:product_category"
          required: true
        - property: "#property:product_price"
          required: true
        - property: "#property:currency"
          required: true
        - property: "#property:quantity"
          required: true
    - id: store_order_completed
      type: event_rule
      event: "#event:order_completed"
      properties:
        - property: "#property:order_id"
          required: true
        - property: "#property:order_total"
          required: true
        - property: "#property:currency"
          required: true
        - property: "#property:products"
          required: true
```

### Step 4: Instrument with Type Safety

```typescript
import { Product, ProductCategory, Currency } from './types/product';

function trackProductAddedToCart(product: Product, quantity: number) {
  analytics.track('Product Added to Cart', {
    product_id: product.id,
    product_sku: product.sku,
    product_name: product.name,
    product_category: product.category,  // TypeScript ensures valid ProductCategory
    product_price: product.price,
    currency: product.currency,           // TypeScript ensures valid Currency
    quantity: quantity,
  });
}
```

---

## Example 2: Subscription Billing

### Code Types

```typescript
// src/types/subscription.ts
export enum BillingCycle {
  MONTHLY = 'monthly',
  QUARTERLY = 'quarterly',
  ANNUAL = 'annual',
}

export enum SubscriptionStatus {
  TRIAL = 'trial',
  ACTIVE = 'active',
  PAST_DUE = 'past_due',
  CANCELED = 'canceled',
}

export interface Subscription {
  id: string;
  planName: string;
  cycle: BillingCycle;
  status: SubscriptionStatus;
  startDate: string;
  nextBillingDate: string;
}
```

### Derived Tracking Plan

```yaml
# properties/subscription-properties.yaml
version: rudder/v1
kind: properties
metadata:
  name: subscription-properties
spec:
  properties:
    - id: subscription_id
      name: subscription_id
      type: string
    - id: plan_name
      name: plan_name
      type: string
    - id: billing_cycle
      name: billing_cycle
      type: string
      description: Subscription billing frequency
      config:
        enum:
          - monthly
          - quarterly
          - annual
    - id: subscription_status
      name: subscription_status
      type: string
      description: Current subscription status
      config:
        enum:
          - trial
          - active
          - past_due
          - canceled
    - id: start_date
      name: start_date
      type: string
      config:
        format: date-time
```

```yaml
# events/subscriptions.yaml
version: rudder/v1
kind: events
metadata:
  name: subscription-events
spec:
  events:
    - id: subscription_created
      name: Subscription Created
      event_type: track
      description: A customer started a subscription
```

```yaml
# tracking-plans/billing.yaml
version: rudder/v1
kind: tracking-plan
metadata:
  name: billing
spec:
  id: billing
  display_name: Billing Tracking Plan
  rules:
    - id: billing_subscription_created
      type: event_rule
      event: "#event:subscription_created"
      properties:
        - property: "#property:subscription_id"
          required: true
        - property: "#property:plan_name"
          required: true
        - property: "#property:billing_cycle"
          required: true
        - property: "#property:subscription_status"
          required: true
        - property: "#property:start_date"
```

### Instrumentation

```typescript
function trackSubscriptionCreated(subscription: Subscription) {
  analytics.track('Subscription Created', {
    subscription_id: subscription.id,
    plan_name: subscription.planName,
    billing_cycle: subscription.cycle,           // Valid BillingCycle value
    subscription_status: subscription.status,    // Valid SubscriptionStatus value
    start_date: subscription.startDate,
  });
}
```
