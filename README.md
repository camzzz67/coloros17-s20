# ColorOS 17 for the Galaxy S20 (x1s)

Unofficial port of ColorOS 17 (Android 17, SDK 37) to the Samsung Galaxy S20
(SM-G981B, Exynos 990, device `x1s`), based on the OnePlus 15 EU firmware
`CPH2747_17.0.1.203(EX01)`.

- Branding: **for x1s by tt:@flobrg59**
- Version line: `ColorOS 17.0.1.203(EX01) — ColorOS17-S20 — v1 (2026-12-17)`
- Release **v1** (2026-12-17): `ColorOS17-S20.zip`, **7,287,911,598 bytes**
  (6.79 GiB), hosted on GoFile: <https://gofile.io/d/BjciSkyF>
- SHA-256: `e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495`
- MD5: `ad52dc8a633e540dd13da7a6574a806d`

Status: first flashable package built, verified in streaming mode and published
as v1. **No phone was flashed, no boot was attempted, and nothing here proves
that the port boots. The honest boot probability is about 0–2 % (effectively
zero): a boot-flow audit found a hard blocker before zygote — Android 17
`netbpfload` requires kernel 5.4/5.10, while the v1 boot kernel is 4.19.325**
(see [`reports/VERIF-BOOT-v1.md`](reports/VERIF-BOOT-v1.md)). No v2 was built.
Static checks passed off-device: the v1 SELinux policy compiles with host
`secilc` 3.12 and the Android 17 init arguments (rc 0), VNDK 30/linkerconfig
is statically coherent (APEX signature/key/AVB verified), and `media.c2` gives
no VINTF error. The v1 still fails the VINTF boot check on sepolicy 30.0 and
vendor-ndk 30, which is a non-blocking log/dialog in v1; the fix
`hw/vintf/fix-vintf-check.sh` is ready for the next version, not in v1. VNDK 30
and SELinux mapping 30.0 **are** in v1. See [`docs/ROUTE.md`](docs/ROUTE.md)
for proven / not proven items.
The base package is identified and measured, Miguel's ColorOS 16 zip was
inspected by Range, and the hardware layer is selected (`originos7-s20` route).
The 11 ColorOS partitions were rebuilt in legacy EROFS (`feature_incompat=0`,
EROFS guard OK, `fsck.erofs` OK); the neutralisation was applied to `system`,
`system_ext` and `product` (11 `.rc` renamed, 5 `.rc` edited, 16 packages,
54 permissions and 6 VINTF manifests removed; 13 permissions kept for review)
and recorded in [`reports/neutralize-applied.tsv`](reports/neutralize-applied.tsv).
`my_stock` is trimmed by 5 `del-app` packages. `system` also carries the
prepared fixes: VNDK 30 APEX in `/system/apex`, empty VINTF matrix `level="4"`,
SELinux mapping 30.0 and the branding in `system/build.prop` (all **untested at
boot**). `super.img` was rebuilt with the 13 images (including Samsung `x1s`
`vendor`/`odm`) and verified: 9,382,658,048 bytes, 13 partitions, 491.0 MiB
margin under the cut, SHA-256
`5def862dd71479d667587dae96db4da81d2a0e3e24e14b34cfb49e4e8f3b6c13`. The
ArtisanKRNL boot image with the first-stage fstab injected was built locally
(`out/boot.img`, 44,994,560 bytes, SHA-256
`95934d91d85ee8361b7fa3cf500c3a1e59dca95a32510e3c25704143e40e6115`, not
committed). Details: [`docs/DOWNLOAD.md`](docs/DOWNLOAD.md),
[`docs/STATE.md`](docs/STATE.md), [`reports/VERIFY-v1.md`](reports/VERIFY-v1.md),
[`reports/BUILD-super.md`](reports/BUILD-super.md),
[`releases/RELEASE_NOTES.md`](releases/RELEASE_NOTES.md).

## Download

The ROM is one file, `ColorOS17-S20.zip`, served by GoFile (larger than 2 GiB,
so not a GitHub release asset). The single download link, size, SHA-256, MD5
and contents are in [`docs/DOWNLOAD.md`](docs/DOWNLOAD.md). Read the install
guide before flashing: [`docs/INSTALL.md`](docs/INSTALL.md) (English),
[`docs/INSTALL.fr.md`](docs/INSTALL.fr.md) (French) or
[`docs/INSTALL.es.md`](docs/INSTALL.es.md) (Spanish). The GitHub release `v1`
carries the notes and hashes; the package itself is not split.

## Target and base

| Item | Target | Base |
|---|---|---|
| Device | Samsung Galaxy S20 `x1s` (`SM-G981B`; `SM-G980F` 4G shares the tree) | OnePlus 15 EU `CPH2747` (`OP611FL1`, codename `ossi`, platform `canoe`) |
| SoC | Samsung Exynos 990 | Qualcomm Snapdragon (`SM8850`, from `ro.product.oplus.cpuinfo`) |
| OS | Android 17 port | ColorOS 17.0 / `V17.0.0`, Android 17, SDK 37, security patch 2026-11-01 |
| Build | — | `CPH2747_17.0.1.203(EX01)`, build id `CP2A.260605.016` |
| OTA | — | full A/B OTA, 8,994,489,858 bytes, `payload.bin` format 2, block size 4096 |

Measured package hashes (complete container read in a stream, never stored as
one file):

| Hash | Value |
|---|---|
| MD5 | `a961d71af8960865d29b2c8e1000c98e` (matches the catalog entry) |
| SHA-256 | `d3337d1049163b5876f576e12df41e2b3abb12de52ad59b974aab245efa30dfb` |

See [`manifest/base.json`](manifest/base.json) for the machine-readable
manifest, [`docs/BASE.md`](docs/BASE.md) for URLs and download method, and
[`reports/MEASURE.md`](reports/MEASURE.md) for the complete measurement report.

## Package contents (v1)

| Entry | Size (bytes) | SHA-256 |
|---|---:|---|
| `super.img` | 9,382,658,048 | `5def862dd71479d667587dae96db4da81d2a0e3e24e14b34cfb49e4e8f3b6c13` |
| `boot.img` | 44,994,560 | `95934d91d85ee8361b7fa3cf500c3a1e59dca95a32510e3c25704143e40e6115` |
| `dtbo.img` | 1,115,448 | `7200573f6001679357dce0c96c23714826f84f354ef5f4cd00704db50eebceea` |
| `META-INF/com/google/android/update-binary` | 8,901 | `87ce6223a2a8aa2cf8db0be235e076763e65524cc99adf36575bb8c9fa1cba24` |
| `META-INF/com/google/android/updater-script` | 2,821 | `63ee1ea3792989eeeb9c343d909e09cc91bcf59d25bd24e0949547edcc5e533e` |
| `install-logical.sh` | 17,126 | `53f3171e9b155e98847a1450704cb2b83a0c255b7399e8ec1bcbf83bf6f928cc` |
| `check-super.sh` | 11,049 | `96db209b86198c63f89c2af8682e66d63455288fe3a923c5a5dfb1401c163717` |
| `images.sha256` | 257 | `e1c5429b2f85b7a632b3f39f02506e1832acddff6b71135d46a6f3ac2b25964d` |
| `FLASH-INFO.txt` | 2,502 | `b80fb0325e07f5773c7c8a7949b5e3b7c2385a61709ef9e4539e0221446bd05e` |

Plus the four `META-INF/` directory entries (13 zip entries in total).
`super.img` is stored with deflate and its liblp table lists 13 partitions in
`group_basic`: `system`, `system_ext`, `product`, `vendor`, `odm`,
`my_product`, `my_stock`, `my_region`, `my_manifest`, `my_engineering`,
`my_heytap`, `my_carrier`, `my_bigball`. The installer checks
`SM-G980F` / `SM-G981B` (`x1s`), backs up `boot` and `dtbo` to
`/sdcard/ColorOS17-backup/` before any write, checks the real `super` partition
size and liblp table, writes and reads back `super.img`, then writes and reads
back `boot.img` and `dtbo.img`; every line goes to `/tmp/recovery.log`.
`dtbo.img` is the **ArtisanROM Aether 4.0.2 DTBO table** (1,115,448 bytes), the
same image as `originos7-s20` v10; the first 1,115,448 bytes of the 8 MiB
Artisan base image are used (the header `total_size` is 1,115,448). It is not
a Samsung stock dtbo; the choice is documented in
[`docs/STATE.md`](docs/STATE.md) and [`docs/DOWNLOAD.md`](docs/DOWNLOAD.md).

## Main measured facts

- The payload contains 66 partitions. 15 are dynamic (super) partitions:
  `system`, `system_ext`, `product`, `vendor`, `system_dlkm`, `vendor_dlkm`,
  `odm`, `my_product`, `my_stock`, `my_region`, `my_engineering`, `my_heytap`,
  `my_carrier`, `my_bigball`, `my_manifest`.
- The 15 dynamic partitions total 11,316,613,120 bytes (10,792.36 MiB). The
  Galaxy S20 `super` partition is 9,437,184,000 bytes. The full base dynamic set
  does not fit: it overflows by 1,879,429,120 bytes (1,792.36 MiB).
- 14 partitions are EROFS: 4096-byte blocks, LZ4 compression, superblock
  `feature_compat=0x7` (`sb_csum`, `mtime`, `xattr_filter`), `feature_incompat=0x3`
  (`lz4_0padding`, `compr_cfgs`; `dump.erofs` 1.9.4 also prints `big_pcluster`).
  `vendor_dlkm` is ext4.
- Userspace: `arm64-v8a` only (`ro.product.cpu.abilist32` is empty,
  `ro.zygote=zygote64`).
- Page size: `ro.product.page_size=4096`, `ro.product.cpu.pagesize.max=16384`,
  `ro.product.build.no_bionic_page_size_macro=true`.
- Display density: `ro.sf.lcd_density=560`, high resolution 1272x2772, low
  resolution 1080x2354.
- GMS is present in `my_product`: `ro.com.google.gmsversion=17_202608`,
  `GmsCore` and `Phonesky` in `/my_product/priv-app`, Google apps in
  `/my_product/app`.
- `system`, `system_ext`, `product` and the hardware-independent parts of the
  base need 1,901,604,864 bytes (1,813.51 MiB) of `super` — 20.15 % of the S20
  `super`.

## Repository layout

```
README.md                     this page
LICENSE                       GPL-3.0-or-later for scripts and documentation
manifest/base.json            base package manifest (URLs, hashes, zip layout)
docs/BASE.md                  base package: download, layout, hashes, Range method
docs/DOWNLOAD.md              v1 download, GoFile link, hashes, contents, short TWRP steps
docs/INSTALL.md               TWRP install guide (English)
docs/INSTALL.fr.md            TWRP install guide (French)
docs/INSTALL.es.md            TWRP install guide (Spanish)
docs/FIRST-BOOT-CHECK.md      log collection and first-boot checks (TWRP / adb)
docs/ROUTE.md                 proven / not proven in v1, honest boot probability ≈0 %
reports/VERIF-BOOT-v1.md      boot-flow audit: netbpfload/kernel blocker, APEX verdict
docs/ZIP.txt                  machine-readable v1 zip fields (size, SHA-256, MD5, URL)
docs/STATE.md                 project state, decisions, risks, next steps (English)
docs/SOURCES.md               provenance: Miguel's ColorOS 16.0.5 x1s port,
                              originos7-s20 reuse, tools and licences
docs/ARCHITECTURE.md          hardware layer decision (originos7-s20 route)
docs/SUPER-PLAN.md            super plan: 15 partitions -> 13, sizes, budget, trim
reports/MEASURE.md            measurement report (English)
reports/BUILD-super.md        super.img layout, extents, hashes, rebuild procedure
reports/VERIFY-v1.md          streaming verification report of ColorOS17-S20.zip
reports/*.tsv / *.txt         measurements, rebuild and neutralisation tables
releases/RELEASE_NOTES.md     GitHub release v1 notes (hashes, risks, limits)
assets/update-binary          shell installer entry point (TWRP)
assets/updater-script         edify metadata script (model check, backup, abort)
assets/install-logical.sh     super route: table checks, write, read-back, backup
assets/check-super.sh         pre-write super size and liblp table check
tools/zip/build-rom-zip.sh    assemble ColorOS17-S20.zip (deflate, 13 entries)
tools/build/make_super.sh     rebuild 13-partition super.img from work/images
tools/build/fill_super.py     fill one super extent and check read-back SHA-256
tools/build/normalize-super-meta.py  rewrite compact lpmake metadata to standard layout
tools/build/verify_super.py   verify super layout, extents, hashes and margin
tools/verify/verify-zip.sh    streaming verification gate (PARTIAL exit 3)
tools/verify/stream_verify.py streaming zip/libplp/script verifier
tools/verify/test-installer.sh white-box bench for the installer scripts
hw/ref/fstab.exynos990.x1s-artisan  ArtisanKRNL first-stage fstab + 8 my_* rows
hw/boot/README.md             boot ramdisk fstab injection and built boot image
out/boot.img                  built ArtisanKRNL boot + fstab (local, gitignored)
tools/stream/                 streaming OTA reader, Range tools, README
tools/build/rebuild_one.py    extract, neutralise, legacy mkfs, verify one image
tools/neutralize/             .rc edits/removals and reference scanner
tools/boot/inject_fstab.py    inject fstab into the ArtisanKRNL boot ramdisk
tools/erofs-compat/           Linux 4.19 EROFS guard copied from originos7-s20
```

## Decisions already made

- Base: OnePlus 15 EU `CPH2747_17.0.1.203(EX01)`, GMS already present. Keep a
  light GApps set and a light debloat. No CN base.
- Hardware layer: **`originos7-s20` route chosen** (Samsung `x1s` vendor/odm
  + ArtisanKRNL 4.19 + the `originos7-s20` build/install tooling); the
  `hyperos4-s20` route (LineageOS 24 + HyOS990) is the reserve. Both 4.19
  kernels carry the same `fs/erofs` backport (layouts 0–3, feature mask
  `0x3`); the first build still rebuilds ColorOS images in legacy EROFS
  layout. See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) and
  [`docs/SUPER-PLAN.md`](docs/SUPER-PLAN.md).
- `dtbo`: **Artisan** table (ArtisanROM Aether 4.0.2, 1,115,448 bytes, SHA-256
  `7200573f…ceea`), not Samsung stock. It matches the boot (ArtisanKRNL) and
  the `originos7-s20` v10 hardware layer; the 8 MiB Artisan base image starts
  with a DT table header whose `total_size` is 1,115,448 bytes, and the file
  was cut to that size. Argument: boot from ArtisanKRNL + hardware layer from
  `originos7-s20`; the Samsung stock dtbo is not shipped.
- Camera: target GCam + Open Camera (the native ColorOS camera depends on
  Oplus/Qualcomm and is not reachable), but keep the maximum camera support:
  sensors, VINTF, missing HIDL libraries, sepolicy.
- Fingerprint: target the real in-display sensor (FOD) of `x1s` as early as
  possible, ideally before the first real boot.
- Branding: **for x1s by tt:@flobrg59** must appear in About phone in place of
  the developer name, with the repository version line.
- Source rule: publish all source used here, including code from other public
  repositories (kernel, tools, bridges, data, scripts), with provenance,
  credits and licences. Never state that the ROM boots without proof.
- Build outputs: the v1 zip `ColorOS17-S20.zip` is at the repository root
  (gitignored) and published on GoFile; `work/super/super.img` was deleted
  after the zip was verified (rebuild with `tools/build/make_super.sh`, see
  [`reports/BUILD-super.md`](reports/BUILD-super.md)); `out/boot.img` is kept
  locally and is not committed. See [`hw/boot/README.md`](hw/boot/README.md).
- Flashable package format follows `camzzz67/originos7-s20`: `super.img`
  deflate, `boot.img`, `dtbo.img`, shell installer (`update-binary`,
  `install-logical.sh`, `check-super.sh`), `images.sha256`, `FLASH-INFO.txt`,
  `updater-script` and four `META-INF/` directory entries (13 entries).
- Read-only reference: `camzzz67/originos7-s20` was cloned in `work/` for
  reference during the build and removed after publication; it is not part of
  this repository.

## Provenance and credits

Base: OnePlus 15 EU OTA, catalogued by
[roms.danielspringer.at](https://roms.danielspringer.at/index.php?title=OnePlus_15)
(release id `59f4f83c738c9d0d84033768`). Reference port: Miguel Barreto
(`MiguelBarreto7669`), ColorOS 16.0.5 for the S20 series (zip inspected by
Range: [`docs/SOURCES.md`](docs/SOURCES.md) §2). Hardware and tooling
references: `camzzz67/originos7-s20` (ArtisanKRNL, ArtisanROM base, TWRP,
lpmake method). Full list with links and licences:
[`docs/SOURCES.md`](docs/SOURCES.md).

## Verification and limits

- `tools/verify/verify-zip.sh --streaming ColorOS17-S20.zip`:
  **VERDICT: PARTIAL, exit code 3** — 92 streaming checks passed (13 entries,
  sizes, CRC-32, decompressed SHA-256 of every entry, `images.sha256`,
  `FLASH-INFO.txt`, standard liblp table of `super.img`, boot/dtbo headers,
  `sh -n` and installer markers). The EROFS trees inside `super.img` are not
  mounted or checked file by file in streaming mode; they are covered by the
  build-time per-partition SHA-256 checks (`work/super/verify.json`). Report:
  [`reports/VERIFY-v1.md`](reports/VERIFY-v1.md).
- `tools/verify/test-installer.sh ColorOS17-S20.zip`: **41 passed, 0 failed**
  (check-super accepts the real zip and refuses wrong size/missing device/missing
  zip; update-binary refuses a wrong model with E3004 and a missing zip with
  E3003 before any write; install-logical backs up then refuses a missing
  super device with code 42; full super route on a 1 MiB fixture zip backs up,
  writes, reads back and exits 0).
- Static checks done off-device: host `secilc` 3.12 compiles the v1 policy with
  the Android 17 init arguments (rc 0, `reports/secilc-v1.log`); VNDK 30 APEX
  and `ro.vndk.version=30` match `linkerconfig` 17; `media.c2` gives no VINTF
  error. See [`reports/VERIF-STATIQUE-v1.md`](reports/VERIF-STATIQUE-v1.md).
- Known risks: **hard kernel/BPF blocker** — `netbpfload` (Android 17) needs
  kernel ≥ 5.4/5.10 but v1 boots 4.19.325, so it should stop at
  `bpfloader-failed` / `bpf.progs_loaded` before zygote; on-device ARM64
  `secilc` and runtime SELinux denials are unproven; VNDK 30 APEX signature,
  key and AVB are verified statically but runtime mount `/apex/com.android.vndk.v30`
  is unproven; v1 fails `verifyBuildAtBoot` on sepolicy 30.0 and vendor-ndk 30
  (cosmetic logcat and non-blocking “internal problem” dialog; fix
  `hw/vintf/fix-vintf-check.sh` is not in v1 and will be in the next version);
  IMS/radio stack is not integrated; CarrierConfig and fingerprint RROs are not
  compiled; FOD, display, touch, Wi-Fi, Bluetooth, data, calls, sound and
  cameras have never been tested. Boot probability is honestly **≈0 % (0–2 %)**, not
  a measurement. No flash and no boot test were done.
- Flash at your own risk. A bad flash can make the phone unusable.

## Licence

The scripts and documentation written for this project are under GPL-3.0 or
later; see [`LICENSE`](LICENSE). OnePlus, OPPO, Google, Samsung and ArtisanROM
files are proprietary, are not redistributed in the repository, and are not
covered by that licence.

## Disclaimer

Unofficial project, not linked to OnePlus, OPPO, Google or Samsung. You flash
at your own risk. A bad flash can make the phone unusable.
