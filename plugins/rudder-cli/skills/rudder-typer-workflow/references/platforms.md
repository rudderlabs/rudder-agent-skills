# Platform reference

The TypeScript, Kotlin and Swift shapes below were produced by `rudder-cli 0.25.1` from the
tracking plan in `examples/instrumentation-e2e/catalog/` and re-checked against
`rudder-cli 2.1.0`. The Go shapes and the options table come from a 2.1.0 run on the same
plan. They are what the generator emits, not an illustration of it.

## Options

`rudder-cli typer options --platform <p>` prints the live table. As of 2.1.0:

| Platform | Option | Default |
| --- | --- | --- |
| all | `outputFileName` | `RudderTyper.ts` / `Main.kt` / `RudderTyper.swift` / `ruddertyper.go` |
| kotlin, go | `packageName` | `com.rudderstack.ruddertyper` / `ruddertyper` |
| kotlin | `emit` | `all`. `common` writes the models and an SDK-free `RudderTyper` client that sends events through a `RudderTyperTransport` you implement once per platform, so it compiles in Kotlin Multiplatform common code and in pure JVM modules. `emit` arrived in 1.2.0. |
| kotlin | `composeImmutable` | `false` — adds `@androidx.compose.runtime.Immutable` to generated data classes so Compose treats them as stable. Requires `androidx.compose.runtime` on the consuming module's classpath. |

An option the platform does not have fails the run, for example
`Error: unknown option 'packageName' for platform 'typescript'`. A bad `emit` value fails
too: `invalid emit value "zzz": must be "all" or "common"`.

No platform has an option to filter events or rename methods. If you need a subset of
events, that is a tracking plan concern, not a generation concern.

## What is the same everywhere

- Track methods are `track`-prefixed (`TrackCheckoutStarted` in Go); non-track calls are
  not. (*Which* non-track types exist differs per platform — see
  [Event type support](#event-type-support).)
- Custom types become a shared named enum/union; a property-level `enum` becomes a
  type scoped to that property (`PropertyPaymentMethod`). **A custom type no event
  rule references is omitted entirely** — exit 0, no warning. If a type you defined is
  missing from the client, that is the reason.
- Plan-optional properties become optional fields.
- Every call is stamped with a `ruddertyper` context block — `platform`,
  `rudderCLIVersion`, `trackingPlanId`, `trackingPlanVersion` — merged into whatever
  options the caller passed. This is how typed traffic is identified downstream, and
  it is why the generated file changes when you change CLI version.
- With `--local`, `trackingPlanVersion` is always `0`: a spec on disk has no workspace
  version. Real versions appear only when you generate from the remote workspace or from
  a snapshot.

## Event type support

`track`, `identify` and `group` generate on all four platforms. The two impression
types split along web/mobile lines, except on Go:

| Event type | TypeScript | Kotlin | Swift | Go |
| --- | :-: | :-: | :-: | :-: |
| `page` | ✅ | — | — | ✅ |
| `screen` | — | ✅ | ✅ | ✅ |

A screen impression on web is a `page` call; the same impression on mobile is a
`screen` call. The TypeScript, Kotlin and Swift generators follow their SDKs:
`analytics-js` has no `screen()` API (the TypeScript generator says so in a comment), and
neither mobile generator emits `page` — Kotlin's event-type switch handles
track/identify/group/screen and its `default` arm reads `// Skip page events`. The Go
generator emits both: a plan with `page` and `screen` rules produced `Page(identity,
name, opts...)` and `Screen(identity, name, opts...)` with no warning.

**One plan, both source types.** A tracking plan attached to a web *and* a mobile
source will legitimately carry both `page` and `screen` rules; each client generates
the half that applies. The failure to watch for is the asymmetric one — a plan with
only `page` rules generating a mobile client, which drops the impression event.

**Two greps that will mislead you** if you try to verify this from the source:

- Kotlin emits a `PageProperties` typealias that no method uses, so grepping a
  generated Kotlin client for `Page` returns a hit.
- `naming.go` and the rule-validation switch both have `case plan.EventTypePage`
  branches — validation, not emission.

Only the emitter settles it (`kotlin/rudderanalytics.go`), or generating a page rule
and looking for the method.

**An unsupported rule is skipped, and `--strict` turns the skip into an error.** Generating
a plan containing a `screen` rule for TypeScript, without `--strict`:

```
Warning: unsupported event type "screen", skipping
✅ Successfully generated typescript bindings in ./out
$ echo $?
0
```

The warning goes to **stdout** and the exit code is 0, so a cross-platform plan produces
a client with a silently missing method. Since rudder-cli 2.0.0, pass `--strict`:

```
Warning: unsupported event type "screen", skipping
Error: --strict: 1 event(s) skipped, no files written; see the warnings above
$ echo $?
1
```

Nothing is written, not even the output directory. The warning text differs per
generator (Kotlin prints `unsupported event type: "page"`), so a wrapper for CLIs older
than 2.0.0 must grep for the bare `Warning:` prefix and fail on it.

## The one thing that is not the same: construction

**TypeScript takes a resolver. Kotlin, Swift and Go take an instance.**

```ts
// TypeScript — resolver-only since 0.22.0, re-invoked per call
export const storefront = new RudderTyper(() => window.rudderanalytics);
```
```kotlin
// Kotlin — captured once
val storefront = RudderAnalytics(analytics)
```
```swift
// Swift — captured once. The plan ID and version are optional arguments
let storefront = RudderTyperAnalytics(analytics: analytics)
```
```go
// Go — captured once; the caller keeps ownership of the client and closes it
client := analytics.New(writeKey, dataPlaneURL) // github.com/rudderlabs/analytics-go/v4
defer client.Close()
storefront := ruddertyper.New(client)
```

This asymmetry is deliberate, not an oversight. The hazard the resolver exists for is
browser-specific: the JS snippet installs a buffering preloader on
`window.rudderanalytics` and swaps in the real SDK asynchronously, so anything holding
the instance from before the swap is holding a dead queue. Mobile apps construct the
SDK themselves and hand it over, so there is nothing to re-resolve.

Do not "fix" the mobile clients to take a lambda, and do not carry a TypeScript
resolver pattern into Kotlin, Swift or Go.

## TypeScript

```ts
import type { RudderAnalytics } from "@rudderstack/analytics-js";

export type CustomTypeCurrencyType = "usd" | "eur" | "gbp";
export type PropertyPaymentMethod = "card" | "paypal" | "apple_pay";

export interface CheckoutStarted {
  cartId: string;
  cartTotal: number;
  couponCode?: string;
  currency: CustomTypeCurrencyType;
  itemCount: number;
}

export class RudderTyper {
  constructor(resolveAnalytics: () => RudderAnalytics);
  public identify(userId: string, traits?: IdentifyTraits, options?, callback?): void;
  public trackCheckoutStarted(props: CheckoutStarted, options?, callback?): void;
}
```

- Payload interfaces are named after the event (`CheckoutStarted`).
- Wiring: the client is a plain class; export one instance from one module. Re-export
  the payload types under a separate name — a value and a type namespace cannot share
  one:
  ```ts
  export { storefront } from './client';
  export type * as storefrontTypes from './generated';
  ```
- `identify` is overloaded — `(userId, traits?)` or `(traits?)`.
- SDK: [`@rudderstack/analytics-js`](https://github.com/rudderlabs/rudder-sdk-js).

## Kotlin

```kotlin
package com.example.storefront.analytics

import com.rudderstack.sdk.kotlin.core.Analytics
import com.rudderstack.sdk.kotlin.core.internals.models.RudderOption

enum class CustomTypeCurrencyType { USD, EUR, GBP }

data class TrackCheckoutStartedProperties(
    val cartId: String,
    val cartTotal: Double,
    val currency: CustomTypeCurrencyType,
    val itemCount: Long,
    val couponCode: String? = null,
)

class RudderAnalytics(private val analytics: Analytics) {
    fun trackCheckoutStarted(
        properties: TrackCheckoutStartedProperties,
        options: RudderOption? = null,
    )
}
```

- Payload classes are named `Track<Event>Properties`, not after the event alone.
- Integers become `Long`, numbers become `Double`.
- Serialization goes through `kotlinx.serialization`; the file emits its own private
  `rudderSerialize()` extensions, so the consuming module needs
  `org.jetbrains.kotlinx:kotlinx-serialization-json` on the classpath.
- **Name collision to watch:** the generated class is called `RudderAnalytics`, while
  the SDK type it wraps is `Analytics`. In a file that imports both, alias the import
  or fully qualify. Set `packageName` to something app-specific so this stays local.
- SDK: [`rudder-sdk-kotlin`](https://github.com/rudderlabs/rudder-sdk-kotlin).

## Swift

```swift
public enum CustomTypeCurrencyType: String, CaseIterable {
    case usd = "usd"
}

public struct TrackCheckoutStartedProperties {
    public init(cartId: String, cartTotal: Double, currency: CustomTypeCurrencyType,
                itemCount: Int, couponCode: String? = nil)
}

public class RudderTyperAnalytics {
    public init(analytics: Analytics,
                trackingPlanId: String = "storefront",
                trackingPlanVersion: Int = 0)
    public func trackCheckoutStarted(properties: TrackCheckoutStartedProperties,
                                     options: RudderOption? = nil)
}
```

- The class is `RudderTyperAnalytics` — different from both the TypeScript
  (`RudderTyper`) and Kotlin (`RudderAnalytics`) names. Do not assume one name across
  platforms in shared docs or scripts.
- `init(analytics:trackingPlanId:trackingPlanVersion:)` has taken the plan ID and version
  since rudder-cli 2.0.0 ([rudder-iac#1062](https://github.com/rudderlabs/rudder-iac/pull/1062)).
  Both default to the values the client was generated with, so
  `RudderTyperAnalytics(analytics: analytics)` still compiles. Pass both or neither. The
  ID must be the plan connected to the source that receives the events, or RudderStack
  ignores both values and uses that source's plan version. Use this to send events to a
  second workspace, such as staging, whose plan has a different ID and version.
- Enums are `String`-raw-valued and `CaseIterable`.
- Structs get a memberwise `public init` with optionals defaulted to `nil`.
- SDK: [`rudder-sdk-swift`](https://github.com/rudderlabs/rudder-sdk-swift).

## Go

Generated by rudder-cli 1.4.0 and later. The default output file is `ruddertyper.go` in
package `ruddertyper`; `packageName` and `outputFileName` change them.

```go
import analytics "github.com/rudderlabs/analytics-go/v4"

type CustomTypeCurrencyType string

const (
    CustomTypeCurrencyTypeUsd CustomTypeCurrencyType = "usd"
    CustomTypeCurrencyTypeEur CustomTypeCurrencyType = "eur"
    CustomTypeCurrencyTypeGbp CustomTypeCurrencyType = "gbp"
)

type TrackCheckoutStartedProperties struct {
    CartID     PropertyCartID      // required
    CartTotal  PropertyCartTotal   // required
    CouponCode *PropertyCouponCode // optional
    Currency   PropertyCurrency    // required
    ItemCount  PropertyItemCount   // required
}

type Identity struct {
    UserID      string
    AnonymousID string
}

func New(client analytics.Client) *RudderTyperAnalytics
func (r *RudderTyperAnalytics) TrackCheckoutStarted(identity Identity, props TrackCheckoutStartedProperties, opts ...Option) error
```

- The class is `RudderTyperAnalytics`, the same name as Swift, in package `ruddertyper`.
  Build it with `ruddertyper.New(client)`. It panics on a nil client.
- Every method returns an `error`. Check it.
- Pass who acted as an `Identity`: set `UserID`, `AnonymousID` or both. The SDK rejects a
  call that sets neither.
- Optional plan properties are pointers, and the file has a generic `Ptr[T any](v T) *T`
  helper for them.
- Each enum gets constants, a `<Type>Values()` function that lists every allowed value, and
  an `IsValid()` method.
- Per-call options: `WithCategory`, `WithIntegrations`, `WithMessageID`, `WithTimestamp`
  and `WithAnalyticsContext`.
- `page` and `screen` rules generate `Page` and `Screen` methods.
- SDK: [`analytics-go`](https://github.com/rudderlabs/analytics-go).

## Generating for several platforms from one plan

One plan, one command per platform, different output directories:

```bash
for p in typescript kotlin swift go; do
  rudder-cli typer generate --local --location ../catalog \
    --tracking-plan-id storefront --platform "$p" --output "clients/$p"
done
```

Regenerate every consumer from the same catalog commit, and record that commit beside
each generated client. A plan change that lands in one platform's client and not
another's is the mobile/web version of the drift problem — same cause, same fix.
