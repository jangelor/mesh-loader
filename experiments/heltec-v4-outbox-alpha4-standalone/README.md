# Heltec V4 Outbox Alpha 4 standalone port, source build kit

For Heltec WiFi LoRa 32 V4/V4.3, ESP32-S3, 16 MB flash, OLED, MeshCore BLE companion target `heltec_v4_companion_radio_ble`. This is not a V4-R8/TFT, MeshBot, gateway, repeater, or dual-boot image.

## Provenance

- Latest prior Heltec release: https://github.com/jangelor/mesh-loader/releases/tag/heltec-v4-companion-v055-relay-test1 (2026-11-26), source commit `a7c11620a015adf89a76716e385177130671008d`, branch `custom-companion-relay-cli`. The standalone merged asset was labeled UNTESTED. The earlier v0.5 dual-boot build was tested, but had a different layout and older UI.
- Shared companion feature source: https://github.com/jangelor/faketec-meshcore-ui/releases/tag/v0.5.6-outbox-alpha4 (2026-12-01). Use the user's already compiled Alpha 4 source snapshot `~/faketec-v055-persistence` as donor. The released group-enabled Alpha3Logic and other reference source patches/tests are bundled under `outbox-v056/`.
- Both use MeshCore 1.18, pinned commit `81dbae592ffad40b4212bc0b37e82b38da08f4bc`.

## Build

On the Mac where FakeTec Alpha 4 was built:

```sh
cd "$HOME/Downloads"
unzip -o heltec-v4-outbox-alpha4-standalone.zip
cd heltec-v4-outbox-alpha4-standalone
bash build.sh
```

The build kit selects a compatible local standalone Heltec source tree (checks known directories), verifies Git blob hashes of the pinned board, target, main and native chat APIs, and copies it into `~/heltec-v4-outbox-alpha4-source`. If no previous Heltec tree is found, it uses the complete pinned FakeTec MeshCore source tree as the base, after identical checks of the Heltec target files. It overlays seven shared Alpha 4 companion files, checks that the Outbox headers match the released engine, enables group retry by default, and hides the GPS page on the V4 OLED target by default. It does NOT reapply the older Heltec UI/relay patch, which is superseded by the shared Alpha 4 UI/relay implementation. It leaves other Heltec native firmware files and BLE/Wi-Fi configuration unchanged. No source tree is overwritten. No flash operation is performed.

Optional flags:

- `bash build.sh --prepare-only` prepares and checks source without compiling.
- `bash build.sh --reuse` builds the previously prepared tree after validating its manifest.
- `bash build.sh --heltec-source "$HOME/path/to/standalone/meshcore"` uses an explicit baseline.
- `bash build.sh --gps` keeps the optional GPS menu for a V4 with GPS hardware (new preparation, not `--reuse`).
- `bash build.sh --target "$HOME/another-isolated-tree"` prepares to a different directory.

## Outputs

`~/Downloads/heltec-v4-outbox-alpha4-release/`

- `heltec-v4-companion-v056-outbox-alpha4-standalone-merged-UNTESTED.bin` (full standalone at 0x0)
- `heltec-v4-companion-v056-outbox-alpha4-standalone-app-UNTESTED.bin` (application only, 0x10000 **only after confirming actual standalone partition table**)
- SHA-256 files and BUILD_STATUS.json

The merger verifies bootloader, partition and app magic, and checks the embedded app bytes match the newly compiled app binary. Full standalone installation may overwrite settings, keys and data. Back up first. Never flash these binaries onto a Mesh Loader dual-boot layout or at 0xA0000. This port does not preserve dual-boot-specific BLE MAC or loader return patches. Test on a spare standalone V4, not a working repeater or gateway.

## Feature scope

Same DM and group retry engines as Alpha 4, six DM slots, three group slots, strict repeater echo confirmation, optional heartbeat off by default, RAM-only storage and history, Quick Msgs/Inbox/Outbox, SNR meters, 1-5 tap shortcuts, advert menu, ad hoc relay with optional persistence. Existing native Wi-Fi capability remains; no new Wi-Fi or bridge service. GPS hardware support is retained even when its page is hidden. Full V4 firmware compilation and hardware behavior are unverified. Prior FakeTec testing does not establish V4 compatibility. Verify OLED, button, BLE, voltage, relay, DM ACK and private-channel group retry before distribution.
