# Sources and provenance

This page lists where each input comes from, what licence applies, what is
reused and what is not. Rule of the project (Matt): publish all source code
used here — including code, kernel, tools, bridges, data and scripts taken from
other public repositories — with provenance, credits and licences. Never state
that the ROM boots without proof.

Read-only references: `camzzz67/originos7-s20` and `camzzz67/hyperos4-s20` are
never modified by this project. They are read at most.

## 1. Base OTA: OnePlus 15 EU `CPH2747_17.0.1.203(EX01)`

| Item | Value |
|---|---|
| Provenance | OnePlus official full OTA, EU region, model `CPH2747` (OnePlus 15), catalogued by [roms.danielspringer.at](https://roms.danielspringer.at/index.php?title=OnePlus_15), release id `59f4f83c738c9d0d84033768`, API `https://roms.danielspringer.at/api/ota.php?model=CPH2747` |
| Licence | Proprietary (OnePlus/OPPO). Not redistributed here. |
| Size / hashes | 8,994,489,858 bytes; MD5 `a961d71af8960865d29b2c8e1000c98e`; SHA-256 `d3337d1049163b5876f576e12df41e2b3abb12de52ad59b974aab245efa30dfb` |
| Zip layout | see [`docs/BASE.md`](BASE.md) and [`manifest/base.json`](../manifest/base.json) |
| Status | Measured; used as the planned system base (Android 17 / SDK 37, GMS in `my_product`, EU/GDPR region) |

Mirrors (not verified in this round): daxiaamu, archive oneplus. The
`downloadCheck`/CDN links and their limits are in [`docs/BASE.md`](BASE.md).

## 2. Miguel's ColorOS 16.0.5 port for the Galaxy S20 (`x1s`)

The earlier repository of this port is not accessible; the work is published
on XDA and Google Drive. Facts below come from the XDA thread and the Drive
folder listing on 2026-12-16.

| Item | Value |
|---|---|
| Author | Miguel Barreto, XDA `MiguelBarreto7669` (<https://xdaforums.com/m/miguelbarreto7669.13225346/>) |
| Thread | <https://xdaforums.com/t/rom-port-16-coloros-16-0-5-port-for-galaxy-s20-series.4805175/> (posted 2026-10-15; 16.0.5 update later) |
| Devices | S20 series: `x1s` (SM-G981B, tester = Miguel), `y2s` (S20+, tester `@risk_b`), `z3s` (S20 Ultra, tester SamsungS8Hype) |
| Base device | OnePlus Ace 3 Pro (`corvette`), firmware `UKQ1.231108.001`, ColorOS 16.0.5 |
| Base region | Likely China: the Ace 3 Pro (`PJX110`) is a China-market OnePlus model and the build id is a `UKQ1` build. **Not verified** from the zip contents yet (the zip was not downloaded). |
| Source code | None published: the thread says "ROM is manual port, so no source". Only the kernel is linked: <https://github.com/Android-Artisan/android_kernel_samsung_exynos990.git> |
| License | None stated for the zip; community manual port. Not redistributed here. |

### Distribution and how to retrieve

- 16.0.5 builds, Google Drive folder (public, shared):
  <https://drive.google.com/drive/folders/1Zr0BQ1SWKsDrtxJR1eZh8JWvTAorm_Ri>
  - `ColorOS-16.0.5-x1s-@miguelbarretoo.zip`, Drive file id
    `1jGcqsYH_vxp0Wv_YBqR7t9fyXmdXGz7B`, **5,897,736,122 bytes** (measured with
    a `Range: bytes=0-99` request to `drive.usercontent.google.com`); the
    Drive listing shows "5.49 Go".
  - `ColorOS-16.0.5-y2s-@miguelbarretoo.zip` (id
    `1LrL7vPkKEGTElkD8W0iUTWPyyasuVoco`) and
    `ColorOS-16.0.5-z3s-@miguelbarretoo.zip` (id
    `1UzNT_IDgspAZu-Eu22bEQVkEvxZ4rWQR`), both shown as "5.47 Go".
  - Download by Range: `https://drive.usercontent.google.com/download?id=<id>&export=download&confirm=t`
    (returns `206 Partial Content` with `Content-Range`).
- 16.0.1 builds (GoFile): <https://gofile.io/d/8T3JRqVm>
- Fingerprint-circle hotfix (pixeldrain, works on all three devices):
  <https://pixeldrain.com/u/uMXN9Vgp>. A community fix named
  `ColorOS-16.0.5-z3s-rinusho-enforcing-full-v2.zip` (5.4 GB) also exists in
  page 6 of the thread.
- Install method of his zip: flash ArtisanROM Odin pack first, wipe
  data/cache/Dalvik/metadata, flash his zip in TWRP, factory reset, reboot.

### Reported state in his thread (his claims, not verified here)

What works per author/thread: boot, SMS/data/calls, IMS VoLTE and VoWiFi,
Oppo/OPPO camera app (with Oplus/Qualcomm stack), NFC, Bluetooth, fingerprint
(with the circle hotfix), hotspot, brightness, mobile data, Wi-Fi, wireless
PowerShare, face unlock (preview freezes), 120 Hz video, setup wizard,
un-nuked Breeno, preloaded Play Store, Gboard and KernelSU-Next 3.4.1.
Reported bugs: SD card and OTG. Thread credits: `@MysticGSI` (boot patches
and build tools), `@Android Artisan` (base vendor and kernel),
`@Alessandro_guamp` (KSU fixes), `@komori` and `@phhusson` (IMS fixes for
Exynos), `@Venusidk` (debloat list).

### What can be reused (planned, not yet extracted)

- Install flow: ArtisanROM Odin pack + TWRP zip + ArtisanKRNL 4.19 base.
- Hardware fixes: IMS/VoLTE/VoWiFi patches for Exynos 990, face unlock,
  fingerprint circle/FOD overlay, 120 Hz video, wireless PowerShare, camera
  setup notes.
- Debloat list (`@Venusidk`) and the list of preloaded apps.
- Structure of his flashable zip (updater-script, symlinks, product/my_product
  separation) — to inspect by ZIP central directory Range request next.
- Branding lesson: his build showed "Miguel" in About phone as developer name.
  This port must show `camzzz` / `for x1s by tt:@flobrg59` and the repository
  version line instead.
- Credit obligation: credit Miguel Barreto and his thread in our README,
  docs and in the ROM if any of his work or ideas is used.

Not reusable as-is: his base is ColorOS 16 (Android 16, OnePlus Ace 3 Pro,
probably CN) while this port targets ColorOS 17 EU; his proprietary files
cannot be redistributed here; his zip has no licence or source.

## 3. Reuse from `camzzz67/originos7-s20` (read-only)

Source: <https://github.com/camzzz67/originos7-s20> (public, GPL-3.0-or-later
for scripts and docs). Same author, same target phone (`x1s`), same base
family (Android 17, OriginOS 7 from vivo X500 `PD2609`), same TWRP/Odin
installer and `super` build method.

| Area in `originos7-s20` | Content | Use in `coloros17-s20` |
|---|---|---|
| `hw/base/README.md`, `docs/BASE.md` | ArtisanROM Aether 4.0.2 base zip (`OriginOS7-base-x1s.zip`), Samsung `x1s` vendor/odm from Android 11 `G981BXXSNHYB1`, TWRP pack, Odin pack | Candidate hardware layer (Samsung vendor/odm + ArtisanKRNL 4.19 route) |
| `ci/make-super.sh`, `ci/images-fit.sh`, `ci/layout-check.sh`, `ci/measure.sh` | `lpmake` `super.img` build with group budget `9437184000` bytes and 52 MiB margin; fit checks; measurement method | To copy and adapt once the hardware layer is chosen; budget figures reused in `reports/MEASURE.md` |
| `ci/kernel-boot.sh`, `kernel/`, `.github/workflows/kernel.yml` | ArtisanKRNL build (`Android-Artisan/android_kernel_samsung_exynos990`, branch `bpf111`, commit `0fc53c9a554ec990732c0cdf9cc9e434a15139dd`), boot image checks | Candidate kernel for `x1s` (Exynos 990) |
| `assets/install-logical.sh`, `assets/check-super.sh`, `assets/update-binary` | TWRP installer with model check, partition presence and SHA-256 checks, backup, read-back | Candidate installer base (to adapt for ColorOS) |
| `docs/AFFICHAGE-HIDL.md`, hardware/VINTF notes | Fingerprint 2.1 HIDL lib, VINTF and sepolicy experience on `x1s` | Reference for camera/fingerprint hardware support |
| `docs/SOURCES.md`, `CREDITS.md`, `THIRD-PARTY.md` | Provenance and licence format | Template for this repository's documentation |
| `LICENSE` | GPL-3.0-or-later notice for scripts/docs | Adapted as this repository's `LICENSE` |

Already reused in this round (documented, no files copied yet): the `super`
budget (`9,437,184,000` bytes), the reference vendor/odm sizes
(`1,072,431,104` and `540,672` bytes from Samsung `x1s`), the ArtisanKRNL
and ArtisanROM links, the TWRP/lpmake method, the documentation structure and
the GPL-3.0-or-later licence wording. The measurement tools in
`tools/stream/` are new for this repository.

When scripts or data from `originos7-s20` are copied, they will keep their
GPL-3.0-or-later licence and a "source: camzzz67/originos7-s20, commit ..."
note in the file header, and the copied list will be kept in this file.

## 4. `camzzz67/hyperos4-s20` (read-only)

Second candidate hardware layer: LineageOS 24 base + HyOS990. Read-only
reference; not copied in this round. The comparison between the two hardware
routes is an open decision (see `reports/MEASURE.md` §8).

## 5. Tools and licences

| Tool | Version | Licence | Use |
|---|---|---|---|
| erofs-utils (`dump.erofs`, `fsck.erofs`, `mkfs.erofs`) | 1.9.4 (from Debian packages in the container; 1.8.10 also present) | GPL-2.0-or-later | EROFS inspection (`dump.erofs -s`, `--ls`, `--cat`) |
| libdeflate | 1.19 (`libdeflate0` package) | MIT | Shared library needed by erofs-utils 1.9.4 |
| zstd | system `/usr/bin/zstd` | BSD-3-Clause / GPL-2.0 dual | Decompress payload `REPLACE_ZSTD` operations |
| `update_engine` payload format (`update_metadata.proto`) | AOSP | Apache-2.0 | Manifest structure reference |
| roms.danielspringer.at catalog | — | site data, not redistributed | Finding the EU OTA and its MD5/size |
| Google Drive / XDA thread of Miguel | — | third-party site data | Finding his 16.0.5 zip and facts |

No binary from third parties is stored in this repository.

## 6. Missing provenance (to fill)

| Item | Why it matters |
|---|---|
| SHA-256 of Miguel's `ColorOS-16.0.5-x1s-@miguelbarretoo.zip` | Not computed; needs streaming over the Drive file (5.9 GB) |
| Contents of Miguel's zip | Unknown until the ZIP central directory is read by Range |
| Confirmation of Miguel's base region (CN/EU) | `UKQ1.231108.001` and Ace 3 Pro point to CN; not verified |
| Exact commit/version of tools used by Miguel | No source or tool list published |
| Licence of MindTheGapps (only if used) | Base already has GMS in `my_product`; MindTheGapps may not be needed |
| `vendor_dlkm` filesystem details | ext4 magic seen; not extracted |
| GKI 6.12 kernel claim | The framing mentions GKI 6.12 and pages 4K; kernel version was not measured in this round (boot image not extracted) |
