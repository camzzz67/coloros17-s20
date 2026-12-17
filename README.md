# ColorOS 17 for the Galaxy S20 (x1s)

Unofficial port of ColorOS 17 (Android 17, SDK 37) to the Samsung Galaxy S20
(SM-G981B, Exynos 990, device `x1s`), based on the OnePlus 15 EU firmware
`CPH2747_17.0.1.203(EX01)`.

- Branding: **camzzz** — for x1s by tt:@flobrg59
- Version line: `ColorOS 17.0.1.203(EX01) — ColorOS17-S20 — port v0.1.0-dev (2026-12-16)`
- Final package (planned): `ColorOS17-S20.zip`, hosted on GoFile like the other
  ports. It does not exist yet.

Status: build and verification stage. The base package is identified and
measured, Miguel's ColorOS 16 zip was inspected by Range, the hardware layer
is selected (`originos7-s20` route). The 11 ColorOS partitions were rebuilt in
legacy EROFS (`feature_incompat=0`, EROFS guard OK, `fsck.erofs` OK); the
neutralisation was applied to `system`, `system_ext` and `product` (11 `.rc`
renamed, 5 `.rc` edited, 16 packages, 54 permissions and 6 VINTF manifests
removed; 13 permissions kept for review) and recorded in
[`reports/neutralize-applied.tsv`](reports/neutralize-applied.tsv). `my_stock`
is trimmed by 5 `del-app` packages. `super.img` was built with the 13 images
(including Samsung `x1s` `vendor`/`odm`) and verified: 9,382,658,048 bytes,
13 partitions, 533.996 MiB margin under the cut, SHA-256
`0e483239…7ecf4a`; it was then deleted because `/` cannot keep it with 2 GiB
free (see [`reports/BUILD-super.md`](reports/BUILD-super.md)). The ArtisanKRNL
boot image with the first-stage fstab injected was built locally
(`out/boot.img`, SHA-256 `95934d91…6115`, not committed). No ROM zip or
release exists, and no boot on a phone is recorded. Nothing in this repository
proves that the port boots.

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
docs/SOURCES.md               provenance: Miguel's ColorOS 16.0.5 x1s port (zip
                              entries, hashes, base identity), reuse from
                              originos7-s20, tools and licences
docs/ARCHITECTURE.md          hardware layer decision (originos7-s20 route) and
                              EROFS reading on the 4.19 kernels
docs/SUPER-PLAN.md            super plan: 15 partitions -> 13, sizes, budget,
                              trim and Qualcomm/Oplus neutralisation
reports/MEASURE.md            measurement report (English)
reports/measure-partitions.tsv  all 66 partitions, sizes, operations
reports/measure-erofs.tsv     EROFS superblocks per partition
reports/measure-props.txt     selected properties with the file they come from
reports/miguel-zip-entries.tsv  Miguel zip central directory (26 entries)
reports/rebuild-erofs.tsv     rebuilt legacy EROFS sizes, checks and SHA-256
reports/rebuild-my_stock.tsv  my_stock directory/package sizes, trim and refs
reports/neutralize-rc.tsv     .rc files/services launching absent QTI/Oplus HALs
reports/neutralize-remove.tsv packages, permissions and VINTF to remove/review
reports/neutralize-applied.tsv applied edits/removals + 13 kept permissions
reports/BUILD-super.md        super.img layout, extents, hashes, margins, space
hw/ref/fstab.exynos990.x1s-artisan  ArtisanKRNL first-stage fstab + 8 my_* rows
hw/boot/README.md             boot ramdisk fstab injection and built boot image
out/boot.img                  built ArtisanKRNL boot + fstab (local, gitignored)
tools/stream/feed.py          streaming OTA reader: ZIP, payload manifest,
                              partition prefixes (no full zip on disk)
tools/stream/analyze.py       EROFS sparse-prefix measurement
tools/stream/gms_vintf.py     directory listing for GMS/VINTF facts
tools/stream/extract.py       full partition extraction from the OTA payload
tools/stream/http_extract.py  HTTP Range partition extraction with SHA-256
tools/stream/README.md        method and commands
tools/build/rebuild_one.py    extract, neutralise, legacy mkfs, verify one image
tools/build/fill_super.py     fill one super extent and check read-back SHA-256
tools/build/verify_super.py   verify super layout, extents, hashes and margin
tools/neutralize/apply.py     apply .rc edits/removals to an extracted tree
tools/neutralize/scan_refs.py scan references to removal candidates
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
- Camera: target GCam + Open Camera (the native ColorOS camera depends on
  Oplus/Qualcomm and is not reachable), but keep the maximum camera support:
  sensors, VINTF, missing HIDL libraries, sepolicy.
- Fingerprint: target the real in-display sensor (FOD) of `x1s` as early as
  possible, ideally before the first real boot.
- Branding: `camzzz` / `for x1s by tt:@flobrg59` must appear in About phone in
  place of the developer name, with the repository version line.
- Source rule: publish all source used here, including code from other public
  repositories (kernel, tools, bridges, data, scripts), with provenance,
  credits and licences. Never state that the ROM boots without proof.
- Build outputs: the 13-partition `super.img` was verified then removed
  (`/` cannot hold it with 2 GiB free); the boot image `out/boot.img` is kept
  locally and is not committed. See
  [`reports/BUILD-super.md`](reports/BUILD-super.md) and
  [`hw/boot/README.md`](hw/boot/README.md).
- Read-only references: `camzzz67/originos7-s20` and `camzzz67/hyperos4-s20`
  are never modified.

## Provenance and credits

Base: OnePlus 15 EU OTA, catalogued by
[roms.danielspringer.at](https://roms.danielspringer.at/index.php?title=OnePlus_15)
(release id `59f4f83c738c9d0d84033768`). Reference port: Miguel Barreto
(`MiguelBarreto7669`), ColorOS 16.0.5 for the S20 series (zip inspected by
Range: [`docs/SOURCES.md`](docs/SOURCES.md) §2). Hardware and tooling
references: `camzzz67/originos7-s20` (ArtisanKRNL, ArtisanROM base, TWRP,
lpmake method). Full list with links and licences:
[`docs/SOURCES.md`](docs/SOURCES.md).

## Licence

The scripts and documentation written for this project are under GPL-3.0 or
later; see [`LICENSE`](LICENSE). OnePlus, OPPO, Google, Samsung and ArtisanROM
files are proprietary, are not redistributed here, and are not covered by that
licence.

## Disclaimer

Unofficial project, not linked to OnePlus, OPPO, Google or Samsung. You flash
at your own risk. A bad flash can make the phone unusable.
