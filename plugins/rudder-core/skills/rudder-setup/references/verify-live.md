# Live verification

## 1. Record the start time

```bash
# Rounded down to the minute: metrics count in one-minute buckets, and a start inside a minute drops it.
STARTED_AT=$(date -u +%Y-%m-%dT%H:%M:00Z)
```

Every metrics call below passes it as `start_time`. The metrics tools return counts without timestamps, so
without it an old count looks like a new delivery.

## 2. Wait for the write key

A new write key is refused for about two minutes after apply. Probe it without sending an event: an empty
batch is authenticated first and then rejected for being empty, so nothing is ingested. This call reads the key
and the URL from `.env.local`, so neither appears on the command line or in the output. Set `p` to the prefix of
the names step 6 wrote there: `VITE_` in a Vite app, `NEXT_PUBLIC_` in Next.js, `REACT_APP_` in Create React App,
and nothing (`p=`) on the curl path, in a site without a build, in a mobile app and in a server app. It reads both
values under that one prefix, so a pair the file held before step 6, such as a server's `RUDDERSTACK_` values
beside a Vite app's, is never probed in place of the app's, and never mixed with it. It reads only those lines and
never runs the file, which is the app's dotenv file, not a shell script. Like dotenv, it uses the last line that sets
a name, drops a comment after an unquoted value, and keeps a `#` inside quotes. It probes every 20 seconds and stops
5 minutes after it starts, however long each answer takes, so a timeout of 6 minutes covers the call.

```bash
f=.env.local; p=VITE_
val() { sed -n "s/^[[:space:]]*\(export[[:space:]]\{1,\}\)\{0,1\}$1[[:space:]]*[=:][[:space:]]*//p" "$f" | tail -n 1 |
  sed -e "/^[^'\"]/s/[[:space:]]*#.*//" -e 's/[[:space:]]*$//' -e "s/^'\([^']*\)'.*/\1/" -e 's/^"\([^"]*\)".*/\1/'; }
key=$(val "${p}RUDDERSTACK_WRITE_KEY"); dp=$(val "${p}RUDDERSTACK_DATA_PLANE_URL")
[ -n "$key" ] || { echo "no ${p}RUDDERSTACK_WRITE_KEY in $f"; exit 2; }
[ -n "$dp" ] || { echo "no ${p}RUDDERSTACK_DATA_PLANE_URL in $f"; exit 2; }
tmp=$(mktemp); end=$(( $(date +%s) + 300 ))
while :; do
  code=$(curl -s -o "$tmp" --max-time 10 -w '%{http_code}' -H "Authorization: Basic $(printf '%s:' "$key" | base64)" \
    -H 'Content-Type: application/json' -d '{"batch":[]}' "${dp%/}/v1/batch")
  [ "$code" = 401 ] && [ "$(date +%s)" -lt "$end" ] || break
  sleep 20
done
echo "write key probe: $code $(head -n 1 "$tmp" | cut -c 1-200)"
rm -f "$tmp"
case $code in 400|2??) exit 0 ;; 401) exit 1 ;; *) echo "data plane URL: ${dp%/}"; exit 3 ;; esac
```

- Exit 0, status `400` (or a `2xx`): the key is accepted.
- Exit 1, status `401`: still not active after 5 minutes. Report it and stop.
- Exit 3, any other status. The probe prints the status and the first line of the answer. Do not ask the user to
  send events.
  - `404 source is disabled`: the URL is right and the source is turned off. Ask the user to turn it on in the
    RudderStack dashboard, then run the probe again, at most twice. If it still answers `404 source is disabled`,
    report that and stop.
  - `429`, or a `5xx` such as `502` or `503`: the data plane answered but did not take the request. Run the probe
    once more after a minute. If it answers `429` or a `5xx` again, show the status and the answer, say that the
    data plane is not taking requests for now, and stop.
  - Anything else: the data plane URL is wrong, or the network does not reach it. `000` means no answer within 10
    seconds, as with a mistyped host, a proxy or no network; another `404` means something else answered. Show the
    URL and the status, ask the user to compare the URL with the one in the RudderStack dashboard, and stop.
- Exit 2: `.env.local` has no write key or no data plane URL under the names with that prefix. Check `p`.

When the app is in a subfolder, set `f` to its `.env.local`. When step 6 wrote the two values to
`rudder/first-event.vars.yaml`, because the user kept an app's RudderStack SDK on its old source, set `f` to that
file and `p=`, here, and `f` in the send below. `val` reads its `NAME: value` lines the same way.

## 3. Send real events

Start the app against `.env.local` (no overrides) and ask the user to go through the flow once.

A mobile app runs with its real values, not the listener's from step 7, on an emulator, a simulator or a device:

- Android: `./gradlew :app:installDebug`, with the application module's name in place of `app`, and no `-P`
  values, so the build reads `.env.local` again.
- iOS: Run in Xcode, or `xcrun simctl launch --terminate-running-process booted '<bundle id>'` with no
  `SIMCTL_CHILD_` values, so the app reads `RudderStack.local.xcconfig` through `Info.plist`.

The SDK sends in batches, every 10 seconds or every 30 events, so ask the user to wait 15 seconds after the last
action before saying done.

### No app here: send the first planned event with curl

When `sender` is `curl`, send the first event in `rudder/plan.events.json` yourself, once the probe above
exits 0. Run this command as written. It builds the body from the plan, so the event name and property names
match it exactly, and gives each property a sample value of its agreed type: `"sample"` for `string`,
`42.5` for `number`, `42` for `integer` and `true` for `boolean`. The key and the URL come from `.env.local`, read
as in section 2, so neither appears on the command line:

```bash
f=.env.local
val() { sed -n "s/^[[:space:]]*\(export[[:space:]]\{1,\}\)\{0,1\}$1[[:space:]]*[=:][[:space:]]*//p" "$f" | tail -n 1 |
  sed -e "/^[^'\"]/s/[[:space:]]*#.*//" -e 's/[[:space:]]*$//' -e "s/^'\([^']*\)'.*/\1/" -e 's/^"\([^"]*\)".*/\1/'; }
key=$(val RUDDERSTACK_WRITE_KEY); dp=$(val RUDDERSTACK_DATA_PLANE_URL)
[ -n "$key" ] && [ -n "$dp" ] || { echo "no write key or data plane URL in $f"; exit 2; }
body=$(jq -c 'to_entries[0] | {type: "track", event: .key, anonymousId: "rudderstack-first-event",
  properties: (.value | with_entries(.value |= {string: "sample", number: 42.5, integer: 42, boolean: true}[.]))}' \
  rudder/plan.events.json) || exit 2
echo "$body"
curl -sS -o /dev/null --max-time 10 -w '%{http_code}\n' \
  -H "Authorization: Basic $(printf '%s:' "$key" | base64)" \
  -H 'Content-Type: application/json' -d "$body" "${dp%/}/v1/track"
```

`200` means RudderStack accepted the event. `401` means the key is not active yet: probe again as in section 2.
Send it once; every send is a real event at the destination.

## 4. Confirm delivery

Call the MCP tool:

```text
get_destination_event_metrics(destination_id=<remote destination id>, start_time=<STARTED_AT>)
```

When the destination is one the user can read, check the payload (section 5) first; it arrives within seconds.
When every event is there and matches the plan, call the tool once and finish: do not wait for the counts.

Otherwise poll every 30 seconds for up to 10 minutes, until each agreed event has `deliveredCount >= 1` and
`failedCount == 0`. Metrics lag delivery, and unevenly by event: on 15 Oct one event showed after 2 minutes
and another after 4 to 8. Some agents refuse a long foreground `sleep`; use a background timer only if the agent
resumes on its own when it ends. If it can neither wait nor resume, report the counts so far and finish with
delivery marked unconfirmed.

- `failedCount > 0`: call `get_destinations_errors` for the destination and show the error.
- Nothing at all after 10 minutes: call `get_source_event_metrics(source_id=..., start_time=<STARTED_AT>)`.
  Source metrics lag the same way, so wait the full 10 minutes before reading anything into them. If the source
  saw nothing, the app is not sending (check the browser console and the network tab for the data plane
  request). If the source saw events and the destination did not, check the connection is enabled.

## 5. Check the payload

MCP hashes property values, so it cannot show `total: 128.5`. The destination's own copy can. For a webhook
the user can read (a request bin, or an endpoint the user runs), check the event names, the values and their
JSON types there.
