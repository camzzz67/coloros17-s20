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
| Base device | Package metadata and updater-script: OnePlus Ace 3 Pro (`PJX110`, codename `corvette`), firmware `UKQ1.231108.001`, ColorOS 16.0.5. Product image build props: OnePlus 15 `ossi`, `BP2A.250605.015` (see inspection below). |
| Base region | **China, confirmed from the zip metadata**: `PJX110` is the China-only Ace 3 Pro model; `post-build=OnePlus/PJX110/OP5D06L1:16/UKQ1.231108.001/U.1ee43a4_5ee930_5044b0`. |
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

### ZIP inspection by Range (2026-12-16)

The file was read only with HTTP Range requests to
`drive.usercontent.google.com`; it was never downloaded. The full entry list
with offsets and CRC32 is in
[`reports/miguel-zip-entries.tsv`](../reports/miguel-zip-entries.tsv).

- **ZIP64 layout**: size 5,897,736,122 bytes; ZIP64 end-of-central-directory
  record at 5,897,736,024; end-of-central-directory at 5,897,736,100;
  central directory at 5,897,733,285, size 2,739 bytes; **26 entries**
  (5 directories, 21 files), all method 0 (stored).
- **Package metadata** (`META-INF/com/android/metadata`): `ota-type=BLOCK`,
  `pre-device=x1s`, `post-build=OnePlus/PJX110/OP5D06L1:16/UKQ1.231108.001/U.1ee43a4_5ee930_5044b0:user/release-keys`,
  `post-sdk-level=36`, `post-security-patch-level=2026-07-01`,
  `post-timestamp=1784517970` (2026-07-20 03:26:10 UTC).
- **updater-script**: banner `v16.0.5`, `By MiguelBarreto7669 @XDAforums`;
  source line is the same `OnePlus/PJX110/OP5D06L1:16/UKQ1.231108.001/...`
  fingerprint; target line is
  `samsung/x1sxxx/essi:13/TP1A.220624.014/G981BXXSNHYB1:user/release-keys`;
  it aborts unless `ro.boot.em.model` is `SM-G980F` or `SM-G981B`.
- **Structure**: block-OTA zip. Only **four dynamic partitions**: `system`,
  `vendor`, `product`, `odm`; no `system_ext`, `my_product`, `my_stock`,
  `my_region`, `my_manifest` partition. Each image is a Brotli stream
  `<name>.new.dat.br` plus `<name>.transfer.list` (block-image v4) and an empty
  `.patch.dat`; `dynamic_partitions_op_list` and `unsparse_super_empty.img`
  (4,688 B liblp empty-super table) define the super table:
  - group `group_basic` maximum **9,432,989,696 B** (S20 `super` minus 4 MiB);
  - `system` 4,365,832,192 B, `vendor` 1,232,957,440 B, `product`
    1,601,945,600 B, `odm` 8,192 B — total 7,200,743,424 B (6,867.21 MiB),
    leaving 2,236,440,576 B in the 9,437,184,000 B S20 `super`.
  - updater-script runs `update_dynamic_partitions`, then `block_image_update`
    for system, vendor, product and odm, then writes `dtbo.img` and `boot.img`
    with `package_extract_file`.
- **Image format**: decompressed prefixes (first 1–2 MiB of each Brotli stream,
  read by Range) are raw EROFS images (magic `0xe0f5e1e2` at offset 1024):
  - `system`: compat 0x7, incompat **0x1** (`lz4_0padding`), 4096 B blocks,
    1,065,877 blocks (= 4,365,832,192 B), 11,779 inodes; `dump.erofs` 1.9.4
    says required upstream kernel 5.4; root listing shows the ColorOS mount
    points and `init.environ.rc`.
  - `product`: incompat 0x1, 391,100 blocks; `/etc/build.prop` has
    `ro.product.product.device=ossi`, model/name `ossi`, brand `oplus`,
    `ro.product.build.id=Ported.Using.MysticGSI.Tool`,
    `ro.product.build.fingerprint=oplus/ossi/ossi:16/BP2A.250605.015/1784517970393:user/release-keys`,
    release 16, SDK 36, `ro.product.page_size=4096`,
    `ro.product.cpu.pagesize.max=4096`; product root has its own `my_product`
    directory.
  - `vendor`: incompat 0x1, 301,015 blocks (= 1,232,957,440 B); prefix carries
    Samsung `x1s` props
    `samsung/x1sxxx/x1s:11/RP1A.200720.012/G981BXXSNHYB1:user/release-keys`
    and Samsung APEX names (`com.samsung.android.biometrics.face.signed.apex`,
    `…fingerprint.signed.apex`, `…authfw.ta.preload.apex`).
  - `odm`: 8,192 B (2 blocks), incompat 0x1, 10 inodes; contains Samsung `x1s`
    Android 11 ODM build props.
- **boot.img**: 44,861,440 B, Android boot header v2, page size 2048, kernel
  43,821,072 B, ramdisk 693,602 B (gzip), header name `SRPSI19A018KU`,
  cmdline `androidboot.hardware=exynos990 loop.max_part=7`, `os_version`
  0x20000198. Kernel banner: `Linux version 4.19.325-cip119-st3-gfd38342acfce-dirty (red@Alessandro) ... clang version 14.0.6`.
  Embedded IKCONFIG (183,280 B decompressed, 6,755 lines) includes
  `CONFIG_EROFS_FS=y`, `EROFS_FS_XATTR=y`, `EROFS_FS_POSIX_ACL=y`,
  `EROFS_FS_SECURITY=y`, `EROFS_FS_ZIP=y`, `EROFS_FS_PCPU_KTHREAD=y`,
  `EROFS_FS_PCPU_KTHREAD_HIPRI=y`, `CONFIG_LZ4_DECOMPRESS=y`,
  `CONFIG_ARM64_PAGE_SHIFT=12`, `CONFIG_MODEL_X1S=y`, `CONFIG_KSU=y`,
  `CONFIG_KSU_MANUAL_HOOK=y`. These are the options of the `fs/erofs`
  backport, not of the 4.19 staging driver.
- **dtbo.img**: 1,115,448 B stored, Android DTBO table magic `d7b7ab1e`.
- **update-binary**: 2,392,288 B stored, ELF64 AArch64, statically linked,
  stripped, BuildID md5 `5fd40b86100f651f14d2ecb3c5978f52`. Strings include
  AOSP recovery 15.0.0_r5 (`EXT2FS Library version android-platform-15.0.0_r5-314-ga1f793f6b`),
  `block_image_update`, `update_dynamic_partitions`, `map_partition`,
  `package_extract_file`, a Brotli decompressor and e2fsprogs tools.
- **Base identity and mismatch**: the package metadata and updater-script
  identify **OnePlus Ace 3 Pro CN (`PJX110`, `UKQ1.231108.001`), ColorOS
  16.0.5**. The product image declares **OnePlus 15 `ossi`** (`BP2A.250605.015`,
  same build timestamp 1784517970) and `Ported.Using.MysticGSI.Tool`. The
  origin of this mix was not measured (no full system `build.prop` read).

Measured hashes (Range-read entries; full-file SHA-256 was not computed
because it needs reading all 5,897,736,122 bytes):

| Entry | Bytes | ZIP CRC32 | SHA-256 |
|---|---:|---|---|
| `META-INF/com/android/metadata` | 275 | `011871ee` | `85017c8b7af99567ec8ba14511c7d77ba147b46cb547229601ea3dae439d4519` |
| `META-INF/com/google/android/updater-script` | 2,822 | `27b4f22e` | `ffe41eb1c48f61456e252f24698e4352e72b36d63bfff223fb28b4a5349fa606` |
| `META-INF/com/google/android/update-binary` | 2,392,288 | `45a497aa` | `28378c9dcae8a0e6035e5f90e66c2a128eab3cce2982e43aa33424542507664a` |
| `dynamic_partitions_op_list` | 709 | `73cc98b1` | `05b47c337bb56559a26165d488aacf81892132d269e339cbcf93bc19f4f27a14` |
| `odm.new.dat.br` | 1,909 | `ace42312` | `fa2df7895f77d957c3fe6592c1145c9555429240e71c9ac81826b310fa2962e7` |
| `unsparse_super_empty.img` | 4,688 | `4ed46838` | `4538485489e21fcf4b99a614f620ea5521fa85a73842010b477276b7e6b77f09` |
| `system.transfer.list` | 20,746 | `a6305b54` | `90ad4c541263a9361c0c94566529490a15cfbeb4ea0685711ae8c3de78cad4ea` |
| `product.transfer.list` | 7,436 | `70b1e558` | `927df0484d79473a9088e2f32331b82a6e4a1e007edc7edf8085446bc601bdfa` |
| `vendor.transfer.list` | 5,676 | `19aaf89e` | `bc86ca0d99793e8d1f532b22cf66a8a4acb3484b30e49d54a5abf392ff03fe52` |
| `odm.transfer.list` | 18 | `6a6abd6a` | `8631ed26203bef7becd61b49f6bda8fb0acf4c4d92d9bd1ebe2f135b0f7d081c` |

CRC32 values were verified against the read bytes for these entries and for
`odm.transfer.list`; for the large images (`boot.img`, `dtbo.img`,
`*.new.dat.br`) the CRC32 is the value stored in the central directory.
Derived file: the decompressed `boot` IKCONFIG is 183,280 bytes, SHA-256
`e5259556688c7fd6669c752b4fd3a48cc50b6ffe00ea849fbc773eae39cf74c2`.

### What is reusable

- Reference blueprint: the block-OTA structure (Brotli `.new.dat.br` +
  transfer lists + `update_dynamic_partitions`), the S20 super geometry
  (`group_basic` 9,432,989,696 B), the Samsung `x1s` Android 11 `vendor`/`odm`
  contents (EROFS, `G981BXXSNHYB1` props) and the 4.19.325 kernel with the
  `fs/erofs` backport config.
- Install flow: ArtisanROM Odin pack + TWRP zip + ArtisanKRNL 4.19 base.
- Hardware work described in the thread and already analysed in
  `originos7-s20`: IMS/VoLTE/VoWiFi patches for Exynos 990, face unlock, the
  ColorOS 16 FOD hotfix (`hw/fingerprint/coloros-fod`), 120 Hz video,
  wireless PowerShare, camera setup notes.
- Debloat list (`@Venusidk`) and the list of preloaded apps; the measured
  preload folders in this base (`my_stock/del-app`, `my_product/del-app-pre`).
- Branding lesson: his build showed "Miguel" in About phone as developer name.
  This port must show `camzzz` / `for x1s by tt:@flobrg59` and the repository
  version line instead.
- Credit obligation: credit Miguel Barreto and his thread in our README, docs
  and in the ROM if any of his work or ideas are used.

### What is not reusable as-is

- CN base (ColorOS 16 / Ace 3 Pro, Android 16) while this port targets
  ColorOS 17 EU (Android 17, GMS in `my_product`); the product image is a
  OnePlus 15 `ossi` build marked `Ported.Using.MysticGSI.Tool`.
- His proprietary files cannot be redistributed here; his zip has no licence
  or source. His `update-binary` is AOSP-derived but its modifications and
  licence are not published: keep it as reference only.
- His kernel is a local dirty build (`4.19.325-cip119-st3-gfd38342acfce-dirty`,
  builder `red@Alessandro`); short hash `fd38342acfce` is not found in the
  public Android-Artisan kernel repository, so its exact source is unknown.
- His `vendor` (1,232,957,440 B) and `odm` (8,192 B) differ in size from the
  `originos7-s20` Samsung images (1,072,431,104 B and 540,672 B), though both
  carry Samsung `x1s` Android 11 props. The cause is not measured.

## 3. Reuse from `camzzz67/originos7-s20` (read-only)

Source: <https://github.com/camzzz67/originos7-s20> (public, GPL-3.0-or-later
for scripts and docs). Same author, same target phone (`x1s`), same base
family (Android 17, OriginOS 7 from vivo X500 `PD2609`), same TWRP/Odin
installer and `super` build method.

| Area in `originos7-s20` | Content | Use in `coloros17-s20` |
|---|---|---|
| `hw/base/README.md`, `docs/BASE.md` | ArtisanROM Aether 4.0.2 base zip (`OriginOS7-base-x1s.zip`), Samsung `x1s` vendor/odm from Android 11 `G981BXXSNHYB1`, TWRP pack, Odin pack | **Chosen hardware layer** (Samsung vendor/odm + ArtisanKRNL 4.19 route; see `docs/ARCHITECTURE.md`) |
| `ci/make-super.sh`, `ci/images-fit.sh`, `ci/layout-check.sh`, `ci/measure.sh` | `lpmake` `super.img` build with group budget `9437184000` bytes and 52 MiB margin; fit checks; measurement method | To copy and adapt; budget figures reused in `reports/MEASURE.md` and `docs/SUPER-PLAN.md` |
| `ci/kernel-boot.sh`, `kernel/`, `.github/workflows/kernel.yml` | ArtisanKRNL build (`Android-Artisan/android_kernel_samsung_exynos990`, branch `bpf111`, commit `0fc53c9a554ec990732c0cdf9cc9e434a15139dd`), boot image checks | **Chosen kernel** for `x1s` (Exynos 990); its `fs/erofs` backport was checked in `docs/ARCHITECTURE.md` |
| `assets/install-logical.sh`, `assets/check-super.sh`, `assets/update-binary` | TWRP installer with model check, partition presence and SHA-256 checks, backup, read-back | Candidate installer base (to adapt for ColorOS) |
| `docs/AFFICHAGE-HIDL.md`, hardware/VINTF notes | Fingerprint 2.1 HIDL lib, VINTF and sepolicy experience on `x1s` | Reference for camera/fingerprint hardware support |
| `docs/SOURCES.md`, `CREDITS.md`, `THIRD-PARTY.md` | Provenance and licence format | Template for this repository's documentation |
| `LICENSE` | GPL-3.0-or-later notice for scripts/docs | Adapted as this repository's `LICENSE` |

Reused in this round: the `super` budget (`9,437,184,000` bytes), the
reference vendor/odm sizes (`1,072,431,104` and `540,672` bytes from Samsung
`x1s`), the ArtisanKRNL and ArtisanROM links, the TWRP/lpmake method, the
documentation structure and the GPL-3.0-or-later licence wording.

Files copied from `originos7-s20` (read-only reference, `main` branch read on
2026-12-16; source note kept in each file header):

| File in `coloros17-s20` | Source in `originos7-s20` | Licence | Change |
|---|---|---|---|
| `tools/erofs-compat/check-system-erofs.sh` | `tools/erofs-compat/check-system-erofs.sh` | GPL-2.0 | none |
| `tools/erofs-compat/erofs_check_419.py` | `tools/erofs-compat/erofs_check_419.py` | GPL-2.0 | `mmap` the image instead of reading it into RAM; checks unchanged |
| `tools/erofs-compat/kernel-4.19-erofs.config` | `kernel/config/erofs.config` | GPL-2.0 | none |
| `hw/ref/fstab.exynos990.x1s-artisan` | `hw/ref/fstab.exynos990.x1s-artisan` | GPL-3.0-or-later | added `system_ext` and the eight ColorOS `my_*` rows |

The measurement tools in `tools/stream/` (`feed.py`, `analyze.py`,
`gms_vintf.py`, `extract.py`, `http_extract.py`), the build tools in
`tools/build/` (`rebuild_one.py`, `fill_super.py`, `verify_super.py`), the
neutralisation tools in `tools/neutralize/` (`apply.py`, `scan_refs.py`) and
`tools/boot/inject_fstab.py` are new for this repository
(GPL-3.0-or-later). The ArtisanKRNL v5.0.0 boot source image used for the
local build (`44,994,560` B, SHA-256 `3521f615…13652`) comes from the
`originos7-s20` hardware layer; it is not committed, only the derived local
`out/boot.img` (`44,994,560` B, SHA-256 `95934d91…06115`) is kept in the
workspace and both are gitignored. `hw/boot/README.md` is new; the
`originos7-s20` boot editor was not copied because it is vivo-specific.

## 4. `camzzz67/hyperos4-s20` (read-only)

Second candidate hardware layer: LineageOS 24 base + HyOS990. Read-only
reference; not copied. The hardware-layer comparison is now decided in
[`docs/ARCHITECTURE.md`](ARCHITECTURE.md): the `originos7-s20` route is chosen
for the first boot, `hyperos4-s20` stays as the reserve. Its HyOS990 kernel
was checked in the read-only `At30c/HyOS990-kernel` repository: its
`fs/erofs` files are byte-identical to the ArtisanKRNL 4.19 `fs/erofs`
backport.

## 5. Tools and licences

| Tool | Version | Licence | Use |
|---|---|---|---|
| erofs-utils (`dump.erofs`, `fsck.erofs`, `mkfs.erofs`) | 1.9.4 (inspection) and 1.8.10 (legacy rebuild: `mkfs.erofs -zlz4hc -E legacy-compress`, `fsck.erofs`) | GPL-2.0-or-later | EROFS inspection and rebuild |
| util-linux `unshare` | container version | GPL-2.0 | User namespace for `mkfs.erofs` so `security.capability` xattrs are readable |
| Python | 3.12 (container) | PSF-2.0 | Streaming extraction, metadata restore, reports |
| libdeflate | 1.19 (`libdeflate0` package) | MIT | Shared library needed by erofs-utils 1.9.4 |
| zstd | system `/usr/bin/zstd` | BSD-3-Clause / GPL-2.0 dual | Decompress payload `REPLACE_ZSTD` operations |
| `update_engine` payload format (`update_metadata.proto`) | AOSP | Apache-2.0 | Manifest structure reference |
| roms.danielspringer.at catalog | — | site data, not redistributed | Finding the EU OTA and its MD5/size |
| Google Drive / XDA thread of Miguel | — | third-party site data | Finding his 16.0.5 zip and facts |
| Node.js `zlib` Brotli decoder | node v24.22.1 (container) | Node.js (MIT-style) | Prefix decode of his `.new.dat.br` streams |

No binary from third parties is stored in this repository. The erofs-utils
1.8.10 binaries and libraries used for the rebuild were taken from the
container/scratch directory and are not committed.

## 6. Missing provenance (to fill)

| Item | Why it matters |
|---|---|
| Full-file SHA-256 of Miguel's zip and of the four large image streams | Not computed: needs reading all 5.9 GB; only ZIP entry CRC32 and Range-read entry SHA-256 are recorded |
| Exact kernel commit of Miguel's `boot.img` | Banner `4.19.325-cip119-st3-gfd38342acfce-dirty (red@Alessandro)`; `fd38342acfce` is not in the public Android-Artisan repository; no source published |
| Origin of the product-image mismatch (`ossi` + `MysticGSI` tool vs `PJX110` package metadata) | Only product prefix read; no full system `build.prop` extraction |
| Source and licence of `update-binary` and `MysticGSI` tool | No source or tool list published; AOSP recovery 15.0.0_r5 strings only |
| Licence of MindTheGapps (only if used) | Base already has GMS in `my_product`; MindTheGapps may not be needed |
| `vendor_dlkm` filesystem details | ext4 magic seen; not extracted |
| OnePlus 15 base kernel (`boot`/`vendor_boot`, 96 MiB each) | The framing mentions GKI 6.12; this base boot image was not extracted in this round (only Miguel's x1s `boot.img` was read) |
