# v0.5.6-outbox-alpha4

**Experimental pre-release | FakeTec/ProMicro nRF52840 companion | December 1, 2026**

## Highlights

- DM Outbox for delayed retransmission, original timestamp preservation, manual retry/flood/cancel, pending count and radio ACK history.
- Standalone OLED messaging-first menu, Quick Messages, Inbox and Outbox, multi-tap shortcuts, inline ad hoc relay toggle and zero-hop/flood advertisement selection.
- Link Check and stacked uplink/downlink SNR meters, sampled without additional polling traffic; restored node name and voltage display.
- Tap Guide and GPS menu hidden by default on ProMicro; GPS-capable variants retain native support.
- Optional zero-hop heartbeat, off by default; retained relay startup persistence.
- Experimental group queue with known-repeater echo filtering (enabled by default, strict repeater policy).

## Testing and known issues

Alpha 4 was compiled and tested by the project author on FakeTec hardware, with a subsequent successful group recovery test. Earlier delayed DM delivery and firmware ACK clearance were observed; a stock app did not recognize a delayed acknowledgment. The revised boot default still requires a target rebuild and reboot test. Companion-only echo filtering and stock-app duplicate handling need separate RF verification. Host-side tests pass for the queue, gestures, signal readings, heartbeat, path classification and installer fixtures. No claim of complete RF or stock-app compatibility, persistent Outbox storage, support for other devices, or subscriber delivery confirmation for group traffic. Pending queues and history are RAM-only. This is a community modification, not an official MeshCore release.

## Assets

The repository contains the source upgrades and build/test helpers under `outbox-v056/`. If a prebuilt UF2 is attached, verify it with the accompanying SHA-256 checksum. Use only the compatible target, keep a fallback firmware, and do not flash unrelated devices. Source and release notes are provided under the parent project's license and attribution.
