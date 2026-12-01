# FakeTec v0.5.6 Outbox Alpha 4

Incremental UI-only upgrade (plus native flood advertisement selection). Requires the working Alpha 3 Fix 1 source snapshot at `~/faketec-v055-persistence`. No firmware binary included; the actual nRF52840 PlatformIO build is not verified in this environment.

## Build

```
cd "$HOME/Downloads"
unzip -o faketec-v056-outbox-alpha4.zip
cd faketec-v056-outbox-alpha4
export FAKETEC_MESHCORE_ROOT="$HOME/faketec-v055-persistence"
bash build-faketec-alpha4.sh
```

The script validates anchors before writing and backs up the four affected source files. It is idempotent and leaves existing Alpha 3 UF2 untouched. A successful compile produces `~/Downloads/faketec-v056-release/faketec-meshcore-ui-v0.5.6-outbox-alpha4.uf2` and SHA-256 file. No flash is performed. Reboot/flash clears RAM-only pending queues and history, as in Alpha 3.

## Changes

- Restore node name on the first line; calculate available width from battery voltage, charging and mute icons. Ellipsize only as needed.
- Two stacked horizontal, one-pixel SNR meters at the right of the second header row; upper arrow is uplink, lower arrow is downlink. Unknown or stale directions show four dots. Exact SNR still appears in Link Check. No additional discovery or advertisement traffic for the meter.
- Compact one-pixel page ticks. Existing relay status at left retained.
- Quick Actions relay toggles in place (hold on selected row); honors persistence and reports save failure as before.
- Advertise opens a three-entry overlay: Zero-hop (local), Flood (mesh), Back. Select with hold. Five taps opens the same menu without transmitting. On successful selection the UI exits the overlay and shows a queued status. Manual UI advertisements share a 30-second cooldown; phone and existing heartbeat behavior unchanged. Flood uses the same default transport scope as the native smartphone command, not an unrestricted special flood.
- Tap Guide page is immediately before Hibernate, or last if hibernation is unavailable. Tap 1 Next, 2 Back, 3 Home, 4 Link Check, 5 Advert menu; hold Select. This guide describes the digital single-button firmware. Multi-input devices still use their inherited input handling; a future port should adapt the guide to their controls.
- Hide the GPS page on ProMicro (the stock target includes GPS support even when no module is fitted). This only changes UI visibility and prevents the inherited sensor-page hold action from toggling GPS. No removal of GPS code, module drivers, or app settings. Other variants retain their normal ENV_INCLUDE_GPS behavior. For a ProMicro with a physical GPS module, add `-DFAKETEC_UI_NO_GPS=0` to the target's PlatformIO build flags and rebuild. This restores the GPS page if ENV_INCLUDE_GPS is enabled. The UI override defaults to off on non-ProMicro targets; they may explicitly define it to 1 to hide their GPS page too.
- DM/group Outbox scheduling, strict repeater policy, heartbeat, BLE and ad hoc relay persistence retained. The revised release package changes only the group enable-at-boot default; strict repeater policy is unchanged.

## Validation

Host-side Alpha 1, Alpha 2 and Alpha 3 logic tests passed again. Alpha 3 and Alpha 4 installer synthetic anchor tests passed, including dry run, failure without modifications, backup and idempotent rebuild. Full source compilation and OLED/RF behavior must be tested on the actual target. The installer compares exact known source anchors; if a guard stops it, retain the error and do not force installation.

Test: 1) home name, voltage, meter and stale/unknown indications; 2) guide before Hibernate, no GPS page; 3) relay row toggles in place and persists if configured; 4) five taps opens advert overlay without RF, hold Zero-hop queues a local advert, then verify Flood on a controlled network after cooldown; 5) verify DM/group retry and BLE still work. Confirm meter fit and legibility on actual 128x64 OLED.

## Rollback

Flash the previous known-good Alpha 3 UF2. To roll back source changes, restore `MyMesh.h` and `MyMesh.cpp` from `outbox-alpha4-backup-...` to `examples/companion_radio`, and `UITask.h` and `UITask.cpp` to `examples/companion_radio/ui-new`. Alpha 3 headers and other source files are untouched.
