# FakeTec MeshCore UI v0.5.6 Outbox Alpha 4

Experimental community firmware for compatible nRF52840 FakeTec/ProMicro companions, based on MeshCore 1.18 (`81dbae592ffad40b4212bc0b37e82b38da08f4bc`) and the project's v0.5.5 relay-persistence release. This directory contains the source upgrades, host tests and build helper, not a firmware binary. Follow the parent project's license and attribution.

## Release status (2026-12-01)

The author compiled and tested Alpha 4 on FakeTec hardware, including a subsequent successful group recovery test. Earlier testing demonstrated delayed DM delivery and radio-side ACK clearance; the phone app did not always recognize a delayed ACK. This revised package enables group retry at boot with strict known-repeater confirmation. The changed boot default requires a fresh target build and reboot test. Stock-app duplicate suppression and companion-only relay filtering still need separate RF verification. See `RELEASE_NOTES.md`.

## Install the prebuilt firmware (when supplied separately)

Use only on a compatible FakeTec/ProMicro nRF52840 board with the appropriate existing bootloader. Keep your previous UF2 and back up settings/contacts using the supported app or device procedure. Verify the downloaded UF2 against its SHA-256 file (`shasum -a 256 -c filename.uf2.sha256` on macOS). Enter the UF2 bootloader by the device's established procedure, then copy the UF2 to its mounted bootloader volume. Do not erase the entire flash. Firmware upgrades and reboots clear RAM-only pending messages, receipts and heartbeat settings. Not for emergency-critical use without an independently tested fallback.

## Build from source

Install Python/PlatformIO in a virtual environment, or use your existing `~/meshcore-flash` environment. Prepare the pinned MeshCore v0.5.5 source using the parent project's v0.5.5 build instructions. The wrapper accepts the prepared v0.5.5 source tree or an existing Alpha 1/2/3 Fix 1/4 installation. It is not intended for arbitrary upstream source or other hardware. A fresh-source full-chain embedded build has not been tested by this packaging environment; each upgrade validates its anchors and stops on mismatch.

From the parent repository directory:

```sh
export FAKETEC_MESHCORE_ROOT="$HOME/faketec-v055-persistence"
export FAKETEC_PYTHON="$HOME/meshcore-flash/bin/python"
bash outbox-v056/build.sh
```

The default output is `~/Downloads/faketec-v056-release/faketec-meshcore-ui-v0.5.6-outbox-alpha4.uf2` plus `.sha256`. Set `FAKETEC_RELEASE_DIR` to override. The build does not flash a device. Prior UF2s and per-stage source backups are preserved; stop and report any anchor error instead of bypassing validation.

Run host tests (C++ compiler and Python 3 required):

```sh
bash outbox-v056/test.sh
```

## Single-button controls

| Gesture | Action |
|---|---|
| One tap | Next |
| Two taps | Back |
| Three taps | Home |
| Four taps | Link Check |
| Five taps | Open Advertise menu, no RF until selected |
| Hold | Select / confirm |

The first gesture when asleep wakes the screen. Startup CLI rescue remains available. Quick Actions is ordered Quick Msgs, Inbox, Outbox, Link Check, Ad hoc relay, Find repeaters, Advertise, Back. The relay row toggles in place. Advertise offers zero-hop and scoped flood. The Tap Guide precedes Hibernate. GPS UI is hidden on ProMicro by default, not removed from the common codebase. The top stacked bars indicate sampled uplink (upper) and downlink (lower) SNR; unknown/stale samples are marked, with a ten-minute expiry. A passive direct repeater advert provides downlink only. Link Check gives measured numeric values.

## DM Outbox and heartbeat

The RAM-only Outbox holds up to six pending DMs, preserves original timestamps, paces retries, and retains recent ACK receipts. Radio-side acknowledgment does not guarantee that the stock app updates its display or that a person has read the message. Use Outbox and its local history to verify radio ACKs. Heartbeat is a native zero-hop self-advertisement, opt-in and off after reboot; no extra flood or Internet dependency. It may expose the normal advertised identity and configured location. `outbox heartbeat 900` sets a roughly 15-minute local interval; `outbox heartbeat off` disables it.

## Group retry (experimental, enabled by default)

Enabled at boot with strict repeater confirmation. Turn it off if unnecessary or if testing reveals duplicate traffic. `outbox group off` stops future group retries (already queued RF transmissions cannot be recalled). Standard channel messages can be sent without enabling retry. The experimental mode is designed to accept a matching forwarded packet with at least one uniquely known dedicated repeater prefix in its path; a companion-only relay echo does not satisfy strict RPT policy. This is evidence of forwarding only, not a subscriber acknowledgment. Group retry may produce duplicate messages in stock clients. If testing on a private channel, see `alpha3/README.md` for commands and details. Use private channels for further interoperability testing; be mindful of unnecessary traffic on public channels.

## Safety and limitations

Use ad hoc relay only where useful in sparse or isolated deployments; avoid unnecessary forwarding in established meshes. Relay boot persistence is retained from v0.5.5. No persistent Outbox, virtual app Outbox contact, guaranteed delivery, or verified support for other boards. All four stage READMEs are retained as historical implementation documentation; the release status in this README supersedes older pre-build status statements.
