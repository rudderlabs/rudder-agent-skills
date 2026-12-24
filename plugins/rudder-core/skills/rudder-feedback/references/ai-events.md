# AI events SDKs

The SDKs that record AI events from an app: `@rudderstack/ai` (Node), `rudderstack-ai` (Python), `ai-sdk-go` (Go) and `RudderStack.AI` (.NET).

## A problem to report

- A documented call fails, or records an event that differs from what the SDK's docs say.
- The SDK has no way to record what the user needs, such as a provider, a framework or an event kind.
- An integration breaks the app's own model call.
- The docs or a type definition name an option that the SDK refuses.

## Not a problem to report

- A wrong write key or data plane URL in the user's config.
- A version of the app's model library that the SDK's docs do not list as supported: say so to the user instead.
- An event that the SDK sent and a destination dropped: use the `rudder-destination-debugging` skill.

## Evidence

- Version: read it from the project's lockfile or manifest. First line: `<package name> <version>: ...`.
- `Tried:` the SDK function or integration, such as `the OpenAI wrapper, streaming`. No prompt, completion or model input.
- `Result:` the error type, or which field of the event is wrong.
- `Where:` add `<language and runtime version>, provider <name>, framework <name>`.
- With `submit_feedback`: leave `tool_name` out.

## Public issues

- `ai-sdk-go`: `https://github.com/rudderlabs/ai-sdk-go/issues/new/choose`
- The other SDKs: give RudderStack support: `https://www.rudderstack.com/docs/contact-us/`
