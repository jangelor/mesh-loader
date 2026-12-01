# FakeTec v0.5.6 Outbox alpha 1

Experimental **source upgrade**, based on the tested FakeTec v0.5.5 relay-persistence branch (`release-v055`) and upstream MeshCore 1.18 at `81dbae592ffad40b4212bc0b37e82b38da08f4bc`. Target `ProMicro_companion_radio_ble`, nRF52840 FakeTec with matching UF2 bootloader. This kit does not change NodePrefs, relay settings, UI files, partition layout, bootloader or keys. The source anchors are checked against the known upstream functions and the v0.5.5 marker; whole-firmware compilation is still required.

## Scope

Six RAM-only pending ordinary companion-to-companion DMs, up to 158 bytes (subject to native limits). Normal initial send and app response are unchanged. Successful queue submission registers a candidate until matching native ACK, cancellation or 24 hours of powered operation. A failed initial native allocation is not captured. Full queue does not block normal sends; `full` counts untracked sends. No queue persistence or automatic storage migration. Power cycling clears pending items. Normal app retries with identical recipient, timestamp and body are merged; new timestamps are different messages. The engine remembers native attempt ACK tokens, maintains the original timestamp, and tries the latest contact path. After two unconfirmed background retries, the next uses native scoped flood; manual flood is available. It does not replay CLI, room messages, or arbitrary encrypted packets. Ordinary app ACK push is used with the latest app token; a disconnected app may miss the push. No promise of app status compatibility or read receipts.

Six background retries per item, progressively spaced (1, 2, 5, 15, 30, 60 minutes after estimated timeout); recipient activity can bring a retry forward. Global pacing and native outbound-queue check apply. A matching ACK cancels retries. Attempt-limited records remain visible until expiry/cancellation. Activity hooks: discovered known contact, incoming ordinary DM, path update. Stock app still controls its own retries, which may create extra traffic or duplicate displays. Test on a quiet private mesh. Outbox OFF suspends new tracking and background sends; PAUSE suspends sends but still tracks new eligible messages. Retry/cancel only affect this radio, not copies already sent or independently cached by MeshBot.

## Build on the existing Mac

Extract into Downloads, then:

```sh
cd "$HOME/Downloads/faketec-v056-outbox"
export FAKETEC_MESHCORE_ROOT="$HOME/faketec-v055-persistence"
bash build-faketec-v056.sh
```

Uses the confirmed `~/faketec-v055-persistence` v0.5.5 source snapshot and `~/meshcore-flash/bin/python`. Git checkouts must match the pinned HEAD. For snapshots without .git, v0.5.5 preference and relay signatures and native DM API signatures are checked, followed by the exact patch anchors. The upstream SHA cannot be authenticated from a snapshot alone. Missing or incompatible anchors stop the installer without editing. Do not reset your source to satisfy this guard. Inspect version first. It saves the original `MyMesh.h` and `MyMesh.cpp` under `outbox-v056-backup/`. A previous compiled UF2 is not removed. Only after a successful `create_uf2` build and nonempty output, the script moves the newly generated file to `~/Downloads/faketec-v056-release/faketec-meshcore-ui-v0.5.6-outbox-alpha1.uf2` and writes its SHA-256. It does not flash anything. Preserve your known-good v0.5.5 UF2.

## Local CLI (no RF transmission)

Use only a compatible local companion CLI or USB rescue CLI; app support varies. Commands are intentionally blocked over remote LoRa CLI.

- `outbox` or `outbox status` — queue count and counters
- `outbox list` — ID, contact and retry count; response may truncate for long lists
- `outbox show 1` — age, retry count, original timestamp (epoch)
- `outbox retry 1` / `outbox retry all` — paced scheduling
- `outbox flood 1` — schedule using native scoped flood
- `outbox cancel 1` / `outbox clear confirm` — local cancellation
- `outbox pause` / `outbox resume` / `outbox off` / `outbox on`

## First RF test

Flash only one matching FakeTec after the target compile succeeds and firmware/identity backup is confirmed. Leave the other devices on known-good firmware. Verify existing UI, Link Check, Quick Msgs, relay controls and BLE. Turn the other companion off, send a short ordinary DM, check `outbox list`, then turn recipient on and advertise or send a DM to the test node. Observe native ACK and disappearance from outbox. Check original sender timestamp on recipient. Test manual retry, cancellation, pause and reboot (RAM queue clears). Test app-connected and disconnected paths. Compare idle power and check duplicates. Do not use for safety-critical messaging.

## Validation and deferred work

Native C++ queue tests passed; Python syntax and shell syntax checked. The full patched firmware has NOT been compiled, flashed, or tested over RF. No UF2 is included. This alpha intentionally defers group retry and repeater echo integration, persistent filesystem storage, OLED Outbox menu, local virtual contact/notifications, history and additional nRF/ESP32 targets. It is a small integration trial rather than the full promised outbox feature set.

To roll back source, restore the two files from `outbox-v056-backup/` and remove the new `OutboxV056.h` only after checking for subsequent changes; rebuild the known-good v0.5.5. No erase is necessary for a normal matching UF2 update.
