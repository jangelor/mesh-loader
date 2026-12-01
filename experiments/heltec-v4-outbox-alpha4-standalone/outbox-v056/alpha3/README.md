# FakeTec MeshCore v0.5.6 Outbox Alpha 3 (experimental source upgrade)

Target: ProMicro_companion_radio_ble, nRF52840, pinned upstream MeshCore 1.18 baseline (81dbae592ffad40b4212bc0b37e82b38da08f4bc) with the v0.5.5 persistence patch and working DM Outbox Alpha 1/2. Source only. No binary is supplied or flashed. Not yet compiled for the target or RF-tested. Native and synthetic installer tests are not a substitute for a PlatformIO build.

## Build on the existing Mac

```
cd "$HOME/Downloads"
unzip -o faketec-v056-outbox-alpha3.zip
cd faketec-v056-outbox-alpha3
export FAKETEC_MESHCORE_ROOT="$HOME/faketec-v055-persistence"
bash build-faketec-alpha3.sh
```

The script detects the Alpha 1 source and applies the bundled Alpha 2 source upgrade first if necessary. It stops on unexpected anchors. Each installer creates a backup before writing. Existing source must be Alpha 1 or Alpha 2; a clean v0.5.5 without Alpha 1 is not supported. Successful rebuilds preserve the previous Alpha 3 UF2 under a timestamped name. The Alpha 1/2 UF2 files remain untouched. Expected output:

`~/Downloads/faketec-v056-release/faketec-meshcore-ui-v0.5.6-outbox-alpha3.uf2`

The source upgrade doesn't modify firmware on the device. Flash only after a successful build; pending DM and group queues are RAM-only and are lost when flashing/rebooting. If a patch fails, do not manually bypass its guards. An Alpha 2 install may already have occurred before the Alpha 3 validation failed; its backup is separate.

## UI

Quick Actions: Quick Msgs, Inbox, Outbox, Link Check, Ad hoc relay, Find repeaters, Advertise, Back. Inbox and Outbox show counts (Outbox = DM + groups). Hold from Home to open Quick Actions. Explicit Back remains. Single-button digital FakeTec input uses a nonblocking decoder: one tap Next, two Back, three reset to Home, four Link Check, five local advert, hold Select. 30 ms debounce, 300 ms burst gap, 1000 ms hold (preserves upstream FakeTec threshold), first 8 seconds hold CLI rescue preserved. Six or more taps ignored; mixed taps/hold cancelled. First burst while OLED asleep wakes it without executing. Four/five tap shortcuts limited to one every 10/30 seconds respectively. Deliberate menu Link Check retains previous behavior. Existing Quick Msg root Back returns Home; not a universal navigation stack. The triple-tap buzzer toggle is replaced; other existing buzzer controls are unchanged. This decoder is for the digital single-button UI branch, not joystick or analog input.

Header: D (downlink), U (uplink) bars; Link Check chooses the best repeater by the weaker direction, paired sample cached 10 minutes. If paired sample absent/expired, a directly heard repeater advert supplies downlink only. Passive forwarding-path advertisements do not qualify. Meter does not actively poll; no additional RF use. Approximate SNR bands >=5, >=0, >=-7, <-7 dB. Signal is a sampled link indication, not continuous coverage or message delivery. Numeric measurements remain on existing Link Check screen. Verify header alignment on the actual OLED.

## Experimental group retry

ON by default in the revised Alpha 4 release package (original Alpha 3 used OFF). Toggle by CLI (`outbox group on` / `outbox group off`) or Outbox > Group Outbox. Policy defaults to RPT (strict known dedicated repeater). Any mode accepts any nonempty matching forwarding path. A group message from either smartphone or Quick Msg uses the same native group format. Store up to three pending groups, separately from six pending DMs. Preserve original timestamp and text (including sender prefix). Low two bits in the group text type field allow attempts 0..3; pinned receiver explicitly accepts these values. The packet hash changes on retry, allowing repeaters to forward it instead of dropping the original hash. Recipients/stock apps may show duplicate messages: test on a private channel before enabling on Public. No retry after the third distinct retry, 15-minute expiry. Successful actual TX starts echo window; retry delays 90/120/150 seconds before the first/second/third retry (60-second echo window plus pacing); failed TX waits 30 seconds; global DM cooldown may extend it. DMs have priority and heartbeat yields. No new ACK traffic; the echo matcher uses packet hashes before dedup, retains all attempt hashes, and requires prior TX callback. Strict policy scans the entire path, accepts a known repeater prefix only if exactly one known identity matches that prefix; known companion relays alone do not complete items, ambiguous and unknown hops cannot count as a repeater. Unknown collisions outside the contact database are possible. Prefixes are not authenticated per-hop receipts, and even a known repeater echo is not proof of delivery to any subscriber. Add the dedicated repeaters to contacts to use strict mode. A relay-only echo can still mean delivery occurred elsewhere; retries may be redundant. Channel secret is retained only in RAM to guard against accidentally retrying to a changed channel. Removing/rekeying channel cancels pending retry when serviced. No trusted allowlist or activity-triggered group retry in this build; these require additional verification. No persistence or virtual Outbox app contact.

Group CLI (local only):
```
outbox group on
outbox group
outbox group list
outbox group show G1
outbox group retry G1
outbox group retry all
outbox group cancel G1
outbox group confirm repeater
outbox group confirm any
outbox group off
outbox group clear confirm
```
Group IDs use G prefix and channel slot number. Group subpage has three slots, per-item Retry/Cancel, ON/OFF, RPT/ANY policy and Back. Existing DM list/history unchanged. DM `outbox retry all` is DM-only; group `outbox group retry all` is separate. Global Outbox pause/off stops group retry scheduling too. Group ACK count is echo confirmation count, not subscriber ACKs. Group-specific receipts/history not included. After reboot, pending messages are lost; group retry returns to its compiled default ON in the revised Alpha 4 release. Group off stops future retries, not already queued RF transmissions. All policies RAM-only; relay persistence still works as before. Heartbeat retains Alpha 2 zero-hop opt-in behavior.

## Testing order

1. Build and flash one radio, retain old UF2. Ensure ordinary DM, BLE and relay boot settings still work.
2. Verify home, single/double/triple/4/5 taps, long hold, OLED sleep, startup CLI rescue and no accidental transmissions when backing out of Quick Msg confirmation. Check signal bars and numeric values against two-way Link Check; ensure U is blank for passive-only sample and stale readings expire.
3. With a private test channel, group retry OFF initially; send normal channel messages from app and Quick Msg. Enable group retry, strict RPT. With only a known companion relay, send; check `outbox group list` shows pending `RELAY ONLY`. With known dedicated repeater reachable and matching echo, queue clears. Check app and receiver for duplicates and timestamp preservation. Confirm unknown/ambiguous prefixes remain pending. Then disable group retries again if unnecessary.
4. Confirm DM retry and delayed ACK history still work. Test any mode only in a controlled off-grid network. Do not enable on all community radios until tested.

## Rollback

The `outbox-alpha3-backup-YYYYMMDD-HHMMSS` directory in source root contains the original `MyMesh.h`, `MyMesh.cpp`, `UITask.h`, `UITask.cpp`. Restore each to its original location under `examples/companion_radio` (UI files under `ui-new`), remove `examples/companion_radio/Alpha3Logic.h`, rebuild Alpha 2. Alternatively flash previous known-good UF2. Neither firmware nor queued RAM messages are preserved through a reboot.

## Installer fix 1
Matches the actual v0.5.1 ACK/voltage header anchor and keeps 54 pixels for voltage, charging and mute indicators. The node name is shortened further to fit both SNR meters. Native tests and synthetic installer checks pass; full target build remains unverified.
