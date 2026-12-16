# E-Commerce Data Catalog Example

Complete example of categories, custom types, properties and events for an e-commerce application, in the `rudder/v1` spec. Every file here passes `rudder-cli validate`. The tracking plans that use these events are in the `rudder-tracking-plans` skill.

Events do not list their properties. A tracking plan rule lists the properties of each event and marks the required ones.

## Custom Types

**ProductType** is reusable across Product Viewed and Product Added to Cart. **AddressType** is reusable for shipping and billing:

```yaml
# data-catalog/custom-types/custom-types.yaml
version: rudder/v1
kind: custom-types
metadata:
  name: ecommerce-custom-types
spec:
  types:
    # Reusable across Product Viewed and Product Added to Cart
    - id: product_type
      name: ProductType
      type: object
      description: Consolidated product information for e-commerce events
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
        - property: "#property:product_msrp"
          required: false

    # Reusable for shipping and billing
    - id: address_type
      name: AddressType
      type: object
      description: US mailing address
      properties:
        - property: "#property:address"
          required: true
        - property: "#property:city"
          required: true
        - property: "#property:state"
          required: true
        - property: "#property:zipcode"
          required: true
```

## Properties

```yaml
# data-catalog/properties/product-properties.yaml
version: rudder/v1
kind: properties
metadata:
  name: product-properties
spec:
  properties:
    - id: product_id
      name: product_id
      type: string
      description: Unique product identifier
      config:
        min_length: 3
        max_length: 50
    - id: product_sku
      name: product_sku
      type: string
      description: Product SKU code
      config:
        min_length: 2
        max_length: 20
    - id: product_name
      name: product_name
      type: string
      description: Product display name
      config:
        min_length: 2
        max_length: 255
    - id: product_category
      name: product_category
      type: string
      description: Product category
      config:
        enum:
          - Footwear
          - Clothing
          - Accessories
    - id: product_price
      name: product_price
      type: number
      description: Current product price in USD
      config:
        minimum: 0
        exclusive_minimum: 0
    - id: product_msrp
      name: product_msrp
      type: number
      description: Manufacturer suggested retail price in USD
      config:
        minimum: 0
    - id: product
      name: product
      type: "#custom-type:product_type"
      description: The product that was viewed or added
    - id: products
      name: products
      type: array
      item_type: "#custom-type:product_type"
      description: Products in the order
      config:
        min_items: 1
    - id: quantity
      name: quantity
      type: integer
      description: Product quantity in cart
      config:
        minimum: 1
        maximum: 100
    - id: cart_total
      name: cart_total
      type: number
      config:
        minimum: 0
    - id: product_count
      name: product_count
      type: integer
```

```yaml
# data-catalog/properties/address-properties.yaml
version: rudder/v1
kind: properties
metadata:
  name: address-properties
spec:
  properties:
    - id: address
      name: address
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
      description: US ZIP code (5 or 9 digit)
      config:
        pattern: "^[0-9]{5}(-[0-9]{4})?$"
    - id: shipping_address
      name: shipping_address
      type: "#custom-type:address_type"
    - id: billing_address
      name: billing_address
      type: "#custom-type:address_type"
```

```yaml
# data-catalog/properties/order-and-context-properties.yaml
version: rudder/v1
kind: properties
metadata:
  name: order-and-context-properties
spec:
  properties:
    - id: order_id
      name: order_id
      type: string
    - id: order_total
      name: order_total
      type: number
      config:
        minimum: 0
    - id: currency
      name: currency
      type: string
      config:
        pattern: "^[A-Z]{3}$"
        enum: ["USD", "EUR", "GBP"]
    - id: customer_email
      name: customer_email
      type: string
      config:
        format: email
    - id: created_at
      name: created_at
      type: string
      config:
        format: date-time
    - id: page_url
      name: page_url
      type: string
    - id: referrer_url
      name: referrer_url
      type: string
    - id: session_id
      name: session_id
      type: string
    - id: device_id
      name: device_id
      type: string
    - id: kiosk_id
      name: kiosk_id
      type: string
    - id: store_id
      name: store_id
      type: string
```

## Categories

```yaml
# data-catalog/categories/categories.yaml
version: rudder/v1
kind: categories
metadata:
  name: categories
spec:
  categories:
    - id: ecommerce
      name: Ecommerce
```

## Events

```yaml
# data-catalog/events/ecommerce.yaml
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
    - id: order_completed
      name: Order Completed
      event_type: track
      description: Customer completed a purchase
      category: "#category:ecommerce"
```

## Why Custom Types Matter

**Without custom types**, the same property groups repeat across events:
```
Product Viewed: product_id, product_sku, product_name, product_category, product_price, product_msrp
Product Added to Cart: product_id, product_sku, product_name, product_category, product_price, product_msrp
Order Completed: shipping_address, shipping_city, shipping_state, shipping_zipcode, billing_address, billing_city, billing_state, billing_zipcode
```

**With custom types**, two reusable types cover them:
```
ProductType: used by Product Viewed and Product Added to Cart (through the product property)
AddressType: used by shipping_address and billing_address in Order Completed
```

Benefits:
- Single source of truth for validation rules
- Change validation in one place, applies everywhere
- Cleaner tracking plan rules
- Better data quality through enforced structure
