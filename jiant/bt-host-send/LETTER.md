Subject: FM-1 as a Bluetooth MIDI host — working BLE-central port (patches + SMK-25 config). Would you want this in an official release?

Hello Juan,

I run your JIANT firmware on my FM-1 (m-bootloader installed, V10.9.28 before this work). The shipped Bluetooth is peripheral-only — the FM-1 shows up as "JIANT FM-1" for a computer or phone to connect to — but I wanted the FM-1 to act as a host so my M-VAVE SMK-25 BT keyboard can play it wirelessly. I got that working on real hardware on a branch off your visual-minimal release line, and I'd like to offer it to you.

What I changed (13 commits, 26 files, squashed diff attached):

1. Central role switch. Your release branch already carries the full BLE stack (Optimist/fm1-base lineage, GPL-clean — no closed JieLi BT libs are linked), and the scanner/GATTC/ble_central.c are already there behind a config level. Setting FELUCCA_BLE_CENTRAL=3 in firmware/bt/bt_seg.c links the whole host role; the glue is small.
2. Pairing as initiator. The SMK-25 refuses plain GATT and sends a Security Request (the stack's BLE_CF_NEED_PAIR path), so I enabled the SMP initiator (BLE_CEN_PAIR=1, Just Works, no bond kept across power-off).
3. Active scan. BLE_SCAN_ACTIVE=1: passive scan saw nothing on real hardware (this path appears never to have been exercised, in JIANT or fm1-base), and the SMK-25 only puts its name in the SCAN_RSP. Active scan costs ~256 B and fixes both.
4. MIDI routing. Received BLE-MIDI feeds the existing MIDI input ring as source 3 (BLE), alongside USB (1) and TRS (2) — so everything downstream (recording, chords, per-track routing) works unchanged.
5. Menu. MENU > SYSTEM > BLUETOOTH now offers OFF / HOST.
6. Fitting it into the segment. The bt.bin budget (73,728 B) has 32 B free at stock, so the host had to pay for itself: PROX and AIR deleted, cold gen/track code moved back to the image slot, LL TX ring 1024→512, scan ring 4→1, LTK_DERIVE off — and finally the whole peripheral role gated out (FELUCCA_BLE_PERIPH=0: ADV machine, CONNECT_IND accept, ATT server, SMP responder, slave bond store). Final bt.bin: 68,376 B, 17 of 19 sectors, 5,352 B under budget; image slot 948 B free, c2.bin 80 B free, RAM/pool within limits. The loader's BTSEG window was widened to 0xFD000 boundary-aware. One hard finding for your tooling: the 0xFC000 sector is SPL-blocked — a 19-sector write hung at exactly the same request twice; never extend BTSEG across it.

Verified on my device: HOST scans, pairs and connects to the SMK-25 as central, connection interval 11.25 ms, latency feels excellent, notes play through all FM-1 features.

One practical lesson worth documenting: pairing only works when the keyboard is very close to the FM-1 (arm's reach). Across the room the SMP handshake fails silently. A short "bring the devices close together while pairing" note in the docs — and maybe a friendlier failure message — would save users a lot of confusion.

Honest caveats about my build: the peripheral/ADV mode is gone (it was the size donor), one link at a time, and no bond persistence — Just Works re-pairing after a power cycle. If you want both roles in an official release, the peripheral role costs back about 8.3 KB and would need that freed elsewhere.

Would you be interested in taking a BLE HOST role into an official release? Attached:
- bt-host-squashed-no-pins.diff — the whole change squashed (tools/audio_*.txt in my branch are REPIN build artifacts, excluded from this diff);
- patches/ — the full 13-commit series if you prefer to see how it evolved;
- JIANT-SMK25.mkc + SMK25-setup-sheet-EN.html — my SMK-25 controller config mapped to JIANT's factory CC map, and a one-page setup sheet; the keyboard-side half that makes the host actually fun to use.

I'm glad to rebase onto main, split the changes (host role / loader window / size donors) the way you like them, or help test against more BT-MIDI keyboards.

Best regards,
Viktor
