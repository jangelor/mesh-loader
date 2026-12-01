# FakeTec v0.5.6 Outbox Alpha 2

Incremental source upgrade for the existing, compiled and tested Alpha 1 snapshot at `~/faketec-v055-persistence`. Target: `ProMicro_companion_radio_ble` (nRF52840). Preserves v0.5.5 relay persistence, Quick Messages, Link Check and the existing channel echo monitor. This package requires Alpha 1; it is not a standalone clean-source installer or a UF2. No device keys, credentials, personal contact names or binaries are included.

## What's new

- Quick Actions > Outbox (home `OB` pending count). H on home is the previous heard-repeater count. Pending DMs show contact, ID, short text preview, scheduler state and estimated earliest retry countdown. Hold to open the selected item's options: Details (original UTC time, age, recent matched activity), Retry now, Retry flood, Cancel DM (separate confirmation), Back. Single click advances, double click goes back, hold selects. Browse past messages to Retry all, Pause/Resume, ACK history and Back. No transmissions on menu navigation. The ACK history is six most recent acknowledged DMs, not read receipts. A delayed ACK after a background retransmission invokes an OLED alert, regardless of app acknowledgment display.
- Manual retries can extend the six automatic attempts by at most two successful additional submissions per item. Native radio queue, pacing, attempt counter and expiry guards remain. Manual actions schedule, not transmit immediately. Native scoped flood remains available explicitly. The underlying retry and ACK mechanism is otherwise unchanged. A fresh advert, DM or path update can accelerate a pending automatic retry but is not proof of receipt or a usable route.
- Local CLI: `outbox retry all` explicitly reports count scheduled. `outbox show ID` adds state, estimated next retry, original epoch and last activity age (negative one = no activity observed since queueing). `outbox history` lists recent ACKs; `outbox receipt 1` shows newest receipt with original timestamp, ACK timestamp, elapsed seconds and retry count. Old CLI commands remain supported, case-sensitive. No Remote CLI control over RF.
- Optional local heartbeat: a regular native zero-hop self-advertisement (not a ping, not a flood, not an ACK). Off on every boot. `outbox heartbeat 900` enables every 15 minutes plus 0–59 seconds of node-dependent staggering after each accepted advert; `outbox heartbeat` shows current seconds and accepted queue count, `outbox heartbeat off` disables. Values 300–3600 seconds accepted. If a retry is ready or outbound packets are queued, heartbeat waits. An allocation failure defers it 30 seconds. It cannot establish distant recipient presence through repeaters; passive authenticated recipient activity and paced retry remain the main recovery mechanisms. Advertisements expose the node's normal public identity/name and any configured advertised location. Use sparingly; avoid frequent flood advertisements. No exact RF airtime or battery measurements yet.

## Build on the Mac

Download and extract, then:

```sh
cd "$HOME/Downloads"
unzip -o faketec-v056-outbox-alpha2.zip
cd faketec-v056-outbox-alpha2
export FAKETEC_MESHCORE_ROOT="$HOME/faketec-v055-persistence"
bash build-faketec-alpha2.sh
```

No Git metadata required on the snapshot. The installer requires Alpha 1's exact queue header and v0.5.5 source markers, checks all replacement anchors before writing, and backs up five source files into `outbox-alpha2-backup-YYYYMMDD-HHMMSS/` under the source root. An unchanged Alpha 2 installation can be rebuilt. If an anchor fails, stop and capture the exact error. Do not reapply older patches or remove checks. On successful target compilation the script produces `~/Downloads/faketec-v056-release/faketec-meshcore-ui-v0.5.6-outbox-alpha2.uf2` and its SHA-256 checksum; Alpha 1 UF2 is untouched. It does not flash automatically. Preserve a known-good firmware and configuration backup, and flash only one compatible device with the established UF2 procedure.

## Bench tests

1. Confirm Home OB counter, existing voltage/BLE display, Link Check, Quick Msgs, Relay settings, channel echo and normal DMs. In Quick Actions select Outbox. Check short/double/hold navigation and Back. With no pending DMs, Retry all should report no eligible DMs.
2. Power off the intended recipient. Send a normal DM from the app to the correct contact and check OB count, recipient, preview, scheduler state and Details. Verify hold + Cancel confirmation never cancels a different item if the displayed message has already cleared.
3. Turn recipient on, send a native advert or incoming DM. Check actual delivery, original timestamp, pending count drops, delayed ACK alert, and history. Check CLI `outbox receipt 1` for both timestamps. Repeat with phone disconnected, keeping the radio powered. The app may still show Failed, even if the receipt shows ACK.
4. Test manual retries/flood and pause/resume on a quiet controlled mesh. Confirm `outbox retry all` gives a count. With exhausted items, two additional manual submissions are allowed at most; expiration remains 24 hours. No guarantee of actual RF transmission or human reading merely from scheduler state.
5. On the recipient enable `outbox heartbeat 300` for a short controlled two-radio test. Check the sender receives a zero-hop advertisement and the receiver's heartbeat queue counter increments. Then `outbox heartbeat 900` for normal local tests, or `outbox heartbeat off`. Verify reboot disables heartbeat. No flood heartbeat.

## Limitations and validation

Alpha 1 demonstrated delayed DM reception on the user's FakeTec, with firmware queue clearance; the stock app did not recognize the delayed ACK and original timestamp preservation was reported provisionally. Alpha 2's host-side regression and new engine tests pass. Anchor fixtures validate fail-closed, backup, and idempotent rebuild behavior, not full patched source compilation. No complete nRF target build, OLED layout, app interoperability, or RF validation of Alpha 2 here. Pending messages, ACK history, settings and heartbeat remain RAM-only. No group retries, synthetic local contact, persistent mailbox or flash migration in this release. The virtual Outbox chat contact is deferred to a dedicated compatibility test because existing applications may reject synthetic identities and offline queue frames. No Internet dependency. Experimental, not for critical communications.
