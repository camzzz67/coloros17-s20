# Measurement report — OnePlus 15 EU base for the Galaxy S20 (x1s) port

Date: 2026-12-16. No phone was connected, nothing was flashed. All numbers come
from the OTA container bytes, read by streaming; no full zip was stored.

## 1. Method and limits

- Container: 8,994,489,858 bytes. It was read from four contiguous read-only
  parts left in `/tmp` by the failed framing session (2,248,622,465 +
  2,248,622,465 + 2,248,622,465 + 2,248,622,463 bytes = 8,994,489,858).
  The parts could not be deleted (owned by another container user, no write
  permission on the directory); they were read only.
- Hashes: MD5 and SHA-256 computed by streaming the concatenated parts through
  `md5sum` and `sha256sum`.
- ZIP: central directory parsed from the last 128 KiB (Python `zipfile` on a
  virtual seekable part file).
- Payload: `CrAU` header and 330,742-byte protobuf manifest decoded by hand
  (`tools/stream/feed.py`); all 66 partitions, sizes and operation lists.
- EROFS: for each EROFS partition the first 4 KiB were rebuilt from the payload
  operations and read with `dump.erofs -s` (erofs-utils 1.9.4). Partition
  properties and directory listings were read from sparse prefix images
  (160 MiB, 400 MiB for `my_product`/`my_stock`, full image for `product`
  165 MiB and `system_ext` 921 MiB) extended to full size with `truncate` and
  queried with `dump.erofs --ls/--cat`. Temporary images were deleted after
  each test; peak workspace use stayed far below 1 GiB.
- Not done in this round: full extraction of every partition, file content
  checks other than build.prop, kernel/boot image analysis, SELinux policy
  analysis, camera/VINTF detail extraction, APK analysis.

## 2. Base identity and package hashes

| Field | Value |
|---|---|
| Device / region | OnePlus 15 (`CPH2747`, `CPH2747EEA`, `OP611FL1`, codename `ossi`, platform `canoe`), EU / GDPR (`EUEX`, `XEU0000`) |
| Version | `CPH2747_17.0.1.203(EX01)`, OTA `CPH2747_11.C.82_1820_202611171020` |
| OS / Android / SDK | ColorOS 17.0, `V17.0.0` (display `17.0.1`), Android 17, SDK 37 |
| Build | `CP2A.260605.016`, incremental `B.R4T3.13ebdb6_12c69f3_12baa91`, type `user`, tags `release-keys` |
| Security patch | 2026-11-01 (system and vendor) |
| Package size | 8,994,489,858 bytes |
| MD5 | `a961d71af8960865d29b2c8e1000c98e` (matches catalog) |
| SHA-256 | `d3337d1049163b5876f576e12df41e2b3abb12de52ad59b974aab245efa30dfb` |
| ZIP entries | `payload.bin` 8,994,483,583 B at data offset 61; `payload_properties.txt` 457 B at 8,994,483,696; `care_map.pb` 503 B at 8,994,484,194; `metadata.pb` 1,010 B at 8,994,484,759; `metadata` 1,198 B at 8,994,485,828 |
| Payload | `CrAU` version 2, manifest 330,742 B, metadata signature 523 B, block size 4096, manifest minor version 9, `ota-type=AB` |
| Dynamic partitions declared | 15 (see table): `my_bigball`, `my_carrier`, `my_engineering`, `my_heytap`, `my_manifest`, `my_product`, `my_region`, `my_stock`, `odm`, `product`, `system`, `system_dlkm`, `system_ext`, `vendor`, `vendor_dlkm` |

`payload_properties.txt`: `FILE_HASH=73gRzyhB9uj8P6Tyly82scRj1XD18cED0+MLVFuB7d0=`,
`METADATA_HASH=2U00V724+YVuKrZj92I1klWhHq19ijpDJBow0Rl7XIQ=`, `mainline_version=371559000`,
`oplus_separate_soft=24863`. Full details: [`docs/BASE.md`](../docs/BASE.md).

## 3. Payload partitions (66)

Machine-readable: [`measure-partitions.tsv`](measure-partitions.tsv). "In super"
marks the 15 logical partitions declared by the device definition; the 51
others are physical partitions or firmware images of the OnePlus 15.

| Partition | Size (bytes) | Size (MiB) | Operations | Operation types | In super |
|---|---:|---:|---:|---|---|
| `system` | 814,927,872 | 777.18 | 389 | REPLACE:4,REPLACE_BZ:1,REPLACE_ZSTD:384 | yes |
| `system_ext` | 921,280,512 | 878.60 | 440 | REPLACE:9,REPLACE_BZ:6,ZERO:1,REPLACE_ZSTD:424 | yes |
| `product` | 165,396,480 | 157.73 | 79 | REPLACE:2,REPLACE_ZSTD:77 | yes |
| `vbmeta_system` | 4,096 | 0.00 | 1 | REPLACE_ZSTD:1 | no |
| `boot` | 100,663,296 | 96.00 | 48 | REPLACE_BZ:1,ZERO:26,REPLACE_ZSTD:21 | no |
| `init_boot` | 8,388,608 | 8.00 | 4 | REPLACE_BZ:1,ZERO:1,REPLACE_ZSTD:2 | no |
| `vendor_boot` | 100,663,296 | 96.00 | 48 | REPLACE_BZ:1,ZERO:33,REPLACE_ZSTD:14 | no |
| `recovery` | 104,857,600 | 100.00 | 50 | REPLACE_BZ:1,ZERO:27,REPLACE_ZSTD:22 | no |
| `vendor` | 385,245,184 | 367.40 | 184 | REPLACE_ZSTD:184 | yes |
| `vendor_dlkm` | 155,230,208 | 148.04 | 75 | REPLACE_BZ:1,REPLACE_ZSTD:74 | yes |
| `system_dlkm` | 14,503,936 | 13.83 | 7 | REPLACE:1,REPLACE_ZSTD:6 | yes |
| `odm` | 2,955,120,640 | 2818.22 | 1410 | REPLACE:14,REPLACE_BZ:72,ZERO:4,REPLACE_ZSTD:1320 | yes |
| `dtbo` | 25,165,824 | 24.00 | 12 | REPLACE_BZ:1,REPLACE_ZSTD:11 | no |
| `vbmeta` | 12,288 | 0.01 | 1 | REPLACE_ZSTD:1 | no |
| `vbmeta_vendor` | 4,096 | 0.00 | 1 | REPLACE_ZSTD:1 | no |
| `xbl` | 1,183,744 | 1.13 | 1 | REPLACE_ZSTD:1 | no |
| `xbl_config` | 409,600 | 0.39 | 1 | REPLACE_ZSTD:1 | no |
| `engineering_cdt` | 1,048,576 | 1.00 | 1 | REPLACE_BZ:1 | no |
| `uefi` | 2,797,568 | 2.67 | 2 | REPLACE_ZSTD:2 | no |
| `aop` | 393,216 | 0.38 | 1 | REPLACE_ZSTD:1 | no |
| `aop_config` | 28,672 | 0.03 | 1 | REPLACE_ZSTD:1 | no |
| `tz` | 4,227,072 | 4.03 | 3 | REPLACE_ZSTD:3 | no |
| `hyp` | 1,658,880 | 1.58 | 1 | REPLACE_ZSTD:1 | no |
| `modem` | 367,001,600 | 350.00 | 175 | REPLACE:26,REPLACE_BZ:8,ZERO:23,REPLACE_ZSTD:118 | no |
| `bluetooth` | 8,388,608 | 8.00 | 4 | ZERO:2,REPLACE_ZSTD:2 | no |
| `abl` | 278,528 | 0.27 | 1 | REPLACE_ZSTD:1 | no |
| `dsp` | 77,594,624 | 74.00 | 37 | REPLACE:1,REPLACE_BZ:1,ZERO:4,REPLACE_ZSTD:31 | no |
| `keymaster` | 3,354,624 | 3.20 | 2 | REPLACE_ZSTD:2 | no |
| `spuservice` | 94,208 | 0.09 | 1 | REPLACE_ZSTD:1 | no |
| `devcfg` | 61,440 | 0.06 | 1 | REPLACE_ZSTD:1 | no |
| `qupfw` | 69,632 | 0.07 | 1 | REPLACE_ZSTD:1 | no |
| `uefisecapp` | 208,896 | 0.20 | 1 | REPLACE_ZSTD:1 | no |
| `imagefv` | 114,688 | 0.11 | 1 | REPLACE_ZSTD:1 | no |
| `shrm` | 184,320 | 0.18 | 1 | REPLACE_ZSTD:1 | no |
| `cpucp` | 446,464 | 0.43 | 1 | REPLACE_ZSTD:1 | no |
| `featenabler` | 106,496 | 0.10 | 1 | REPLACE_ZSTD:1 | no |
| `oplus_sec` | 1,040,384 | 0.99 | 1 | REPLACE_ZSTD:1 | no |
| `splash` | 15,507,456 | 14.79 | 8 | REPLACE:5,REPLACE_ZSTD:3 | no |
| `xbl_ramdump` | 1,040,384 | 0.99 | 1 | REPLACE_ZSTD:1 | no |
| `cpucp_dtb` | 16,384 | 0.02 | 1 | REPLACE_ZSTD:1 | no |
| `soccp_debug` | 73,728 | 0.07 | 1 | REPLACE_ZSTD:1 | no |
| `soccp_dcd` | 16,384 | 0.02 | 1 | REPLACE_ZSTD:1 | no |
| `pdp` | 356,352 | 0.34 | 1 | REPLACE_ZSTD:1 | no |
| `pdp_cdb` | 16,384 | 0.02 | 1 | REPLACE_ZSTD:1 | no |
| `my_product` | 2,890,846,208 | 2756.93 | 1379 | REPLACE:194,REPLACE_BZ:1,ZERO:3,REPLACE_ZSTD:1181 | yes |
| `my_engineering` | 335,872 | 0.32 | 1 | REPLACE_ZSTD:1 | yes |
| `my_stock` | 2,945,126,400 | 2808.69 | 1405 | REPLACE:149,REPLACE_BZ:3,ZERO:3,REPLACE_ZSTD:1250 | yes |
| `my_heytap` | 335,872 | 0.32 | 1 | REPLACE_ZSTD:1 | yes |
| `my_carrier` | 335,872 | 0.32 | 1 | REPLACE_ZSTD:1 | yes |
| `my_region` | 67,158,016 | 64.05 | 33 | REPLACE_BZ:1,REPLACE_ZSTD:32 | yes |
| `my_bigball` | 335,872 | 0.32 | 1 | REPLACE_ZSTD:1 | yes |
| `my_manifest` | 434,176 | 0.41 | 1 | REPLACE_ZSTD:1 | yes |
| `tme_seq_patch` | 8,192 | 0.01 | 1 | REPLACE_ZSTD:1 | no |
| `hyp_ac_config` | 77,824 | 0.07 | 1 | REPLACE_ZSTD:1 | no |
| `multiimgoem` | 12,288 | 0.01 | 1 | REPLACE_ZSTD:1 | no |
| `tme_fw` | 204,800 | 0.20 | 1 | REPLACE_ZSTD:1 | no |
| `soccp` | 8,388,608 | 8.00 | 4 | ZERO:2,REPLACE_ZSTD:2 | no |
| `multiimgqti` | 12,288 | 0.01 | 1 | REPLACE_ZSTD:1 | no |
| `tme_config` | 45,056 | 0.04 | 1 | REPLACE_ZSTD:1 | no |
| `xbl_ac_config` | 45,056 | 0.04 | 1 | REPLACE_ZSTD:1 | no |
| `secretkeeper` | 1,056,768 | 1.01 | 1 | REPLACE_ZSTD:1 | no |
| `tz_ac_config` | 65,536 | 0.06 | 1 | REPLACE_ZSTD:1 | no |
| `tz_qti_config` | 139,264 | 0.13 | 1 | REPLACE_ZSTD:1 | no |
| `dcp` | 8,388,608 | 8.00 | 4 | ZERO:3,REPLACE_ZSTD:1 | no |
| `pvmfw` | 901,120 | 0.86 | 1 | REPLACE_ZSTD:1 | no |


Selected notes:

- Total of all 66 partitions: 12,163,436,544 bytes.
- The 15 dynamic partitions: 11,316,613,120 bytes (10,792.36 MiB).
- `vendor_dlkm` (155,230,208 B) is ext4 (magic `0x53ef` at byte 1080), not
  EROFS. It is a dynamic partition.
- `my_heytap`, `my_carrier`, `my_bigball` are 335,872-byte stubs (7 inodes each,
  1 block); `my_engineering` is 335,872 bytes (24 inodes, 5 blocks);
  `my_company`, `my_preload` and `my_reserve` are absent from the payload
  (empty mount points in the system root; `my_preload` is a separate component
  id in `my_manifest` but has no payload partition).
- `system`, `system_ext`, `product` have Android 17 / SDK 37 props; `vendor`
  still reports Android 16 / SDK 36 (`BP2A.250605.015`) — the vendor tree is
  built from the previous Android baseline, as usual in a first Android 17
  release.
- Firmware partitions (xbl, tz, hyp, modem, dsp, ...) are Qualcomm `canoe`
  images and are not usable on the Exynos 990 S20.

## 4. EROFS format

Machine-readable: [`measure-erofs.tsv`](measure-erofs.tsv).

| Partition | Fs | compat | incompat | compr | block size | inodes | fs blocks | fs data bytes | created (UTC) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `system` | EROFS | 0x7 | 0x3 | lz4 (0x1) | 4096 | 3,406 | 196,780 | 806,010,880 | 2026-11-03 09:36:24 |
| `system_ext` | EROFS | 0x7 | 0x3 | lz4 (0x1) | 4096 | 3,328 | 222,464 | 911,212,544 | 2026-11-03 09:36:24 |
| `product` | EROFS | 0x7 | 0x3 | lz4 (0x1) | 4096 | 277 | 39,923 | 163,524,608 | 2026-11-03 09:36:24 |
| `vendor` | EROFS | 0x7 | 0x3 | lz4 (0x1) | 4096 | 3,325 | 93,015 | 380,989,440 | 2026-10-28 19:30:47 |
| `system_dlkm` | EROFS | 0x7 | 0x0 | none | 4096 | 109 | 3,482 | 14,262,272 | 2026-09-17 08:57:15 |
| `odm` | EROFS | 0x7 | 0x3 | lz4 (0x1) | 4096 | 3,288 | 713,624 | 2,923,003,904 | 2026-10-28 20:40:13 |
| `my_product` | EROFS | 0x7 | 0x3 | lz4 (0x1) | 4096 | 5,897 | 698,102 | 2,859,425,792 | 2026-10-30 15:10:26 |
| `my_stock` | EROFS | 0x7 | 0x3 | lz4 (0x1) | 4096 | 724 | 711,211 | 2,913,120,256 | 2026-11-15 10:17:04 |
| `my_region` | EROFS | 0x7 | 0x3 | lz4 (0x1) | 4096 | 1,958 | 16,198 | 66,347,008 | 2026-10-19 09:37:32 |
| `my_engineering` | EROFS | 0x7 | 0x3 | lz4 (0x1) | 4096 | 24 | 5 | 20,480 | 2026-10-28 20:17:58 |
| `my_heytap` | EROFS | 0x7 | 0x3 | lz4 (0x1) | 4096 | 7 | 1 | 4,096 | 2022-03-30 10:21:25 |
| `my_carrier` | EROFS | 0x7 | 0x3 | lz4 (0x1) | 4096 | 7 | 1 | 4,096 | 2022-03-30 10:21:25 |
| `my_bigball` | EROFS | 0x7 | 0x3 | lz4 (0x1) | 4096 | 7 | 1 | 4,096 | 2022-03-30 10:21:25 |
| `my_manifest` | EROFS | 0x7 | 0x3 | lz4 (0x1) | 4096 | 22 | 87 | 356,352 | 2026-10-19 17:08:09 |
| `vendor_dlkm` | ext4 | — | — | — | — | — | — | — | — |

`dump.erofs -s` (1.9.4) decodes the EROFS superblock as:

```
Filesystem magic number:                      0xE0F5E1E2
Filesystem blocksize:                         4096
Filesystem root nid:                          55 (system)
Filesystem compr_algs:                        lz4
Filesystem sb_size:                           128
Filesystem inode count:                       3406 (system)
Filesystem created:                           Tue Nov  3 09:36:24 2026
Filesystem compatible features:               sb_csum mtime xattr_filter
Filesystem incompatible features:             lz4_0padding compr_cfgs big_pcluster
Filesystem UUID:                              b0a19425-ded5-536d-81f5-8e471756fa85
Required upstream Linux kernel version:       5.13
```

Precise reading of the raw fields (see `tools/stream/feed.py super`):

- `feature_compat = 0x7`: `sb_csum` (0x1), `mtime` (0x2), `xattr_filter` (0x4).
- `feature_incompat = 0x3`: `lz4_0padding` (0x1) and `compr_cfgs` (0x2).
  `dump.erofs` 1.9.4 also prints `big_pcluster` for 0x3. The framing note said
  `feature_incompat 0x1`; the measured value is **0x3**.
- `blkszbits = 12` -> 4096-byte blocks (4 KiB).
- `available_compr_algs = 0x1` -> LZ4 only (no LZMA, DEFLATE or ZSTD inside
  EROFS).
- `meta_blkaddr = 0`, `xattr_blkaddr = 0`, `sb_extslots = 0`.
- Inode layouts reported by `dump.erofs`: directories `Layout: 2`; compressed
  regular files such as `/system/build.prop` `Layout: 3` (this is the
  "layout 3" of the framing note). `/system/build.prop` is 11,373 bytes,
  8,192 bytes on disk, compression ratio 72.03 %.
- EROFS fs block counts times 4096 are slightly smaller than the partition
  sizes in the payload (for example `system`: 806,010,880 vs 814,927,872
  bytes). The payload partition size is used for the `super` budget below.
- The required upstream kernel version printed by `dump.erofs` is 5.13.
  A 4.19 ArtisanKRNL (originos7-s20 route) is below that number for mainline
  EROFS features; this must be checked against the vendor/Android backports
  that shipped with Android 11/12 kernels, or the hardware layer must use a
  newer kernel. Open point.

## 5. Important properties

Full extract: [`measure-props.txt`](measure-props.txt).

| Topic | Measured value | Source file |
|---|---|---|
| Android version / SDK | `ro.build.version.release=17`, `sdk=37`, `sdk_full=37.0`, `security_patch=2026-11-01` | system, product, my_manifest `build.prop` |
| Build fingerprint | `OnePlus/CPH2747EEA/OP611FL1:17/CP2A.260605.016/B.R4T3.13ebdb6_12c69f3_12baa91:user/release-keys` | my_manifest `build.prop` |
| Vendor fingerprint | `oplus/ossi/ossi:16/BP2A.250605.015/1793215847093:user/release-keys`, `ro.vendor.build.version.release=16`, `sdk=36` | vendor `build.prop` |
| CPU ABI | `arm64-v8a`; `abilist32=` (empty); `abilist64=arm64-v8a`; `ro.zygote=zygote64` | product, system, vendor `build.prop` |
| 64-bit only | Yes: no 32-bit ABI listed; `ro.sys.oplus_support_app32_version=0` | my_manifest `build.prop` |
| Page size | `ro.product.page_size=4096`; `ro.product.cpu.pagesize.max=16384`; `ro.product.build.no_bionic_page_size_macro=true`; EROFS block size 4096 | product `build.prop`, EROFS superblock |
| Page size reading | The image is built for 4 KiB pages, with userspace compatible with up to 16 KiB pages. No 16 KiB-built partition was found. The kernel page size (GKI 6.12, 4K or 16K) was not measured in this round. | — |
| Density | `ro.sf.lcd_density=560`; `ro.oplus.density.fhd_default=480`; `ro.oplus.density.qhd_default=560`; screenzoom FHD `380,408,480,540,540`, QHD `500,476,560,600,620` | my_product `build.prop` |
| Resolution | high `1272,2772`, low `1080,2354`; screen 6.78 in | my_product, odm `build.prop` |
| Locale / region | system: `ro.product.locale=zh-CN`; my_product overrides `ro.product.locale=en-US`, `persist.sys.oplus.region=US`, `persist.sys.timezone=America/New_York`; `ro.oplus.image.my_region.type=EUEX_all`, `version_name=XEU0000` | system, my_product, my_region `build.prop` |
| GMS present | Yes. `ro.com.google.gmsversion=17_202608`; `/my_product/priv-app/GmsCore`, `Phonesky`, `EmergencyInfoGms`, `EuiccGoogle`, `GoogleDialer`, `GoogleFiles`, `GoogleOdad`, `GooglePartnerSetup`, `GoogleRestore`, `GoogleVelvet_CTS`, `Wellbeing`; `/my_product/app/`: `CalendarGoogle`, `Chrome64`, `GoogleContacts`, `GoogleGemini`, `GoogleLens`, `GoogleLocationHistory`, `GoogleWallet`, `LatinImeGoogle`, `Maps`, `SpeechServicesByGoogle`, `TrichromeLibrary64`, `WebViewGoogle64`, `YouTube` | my_product `build.prop`, `/my_product` listing (400 MiB prefix) |
| GMS not in other partitions | No GMS directory in full `product` listing, full `system_ext` listing, or `system`/`odm` listings | directory listings |
| Preload deletion folder | `/my_product/del-app-pre`: `Drive_del`, `GoogleFindMyDevice`, `GoogleFitbit`, `GoogleHome`, `GoogleOne`, `Videos_del`, `YTMusic_del`, ... | my_product listing |
| Camera props | `ro.hardware.camera=oemlayer.v2`, `oplus.software.camera.10bit=1`, `ro.camerax.extensions.enabled=true`; HAL service `vendor.qti.camera.provider-service_64` in `/vendor/bin/hw` | odm `build.prop`, vendor `/bin/hw` |
| Hardware HALs seen | `/vendor/bin/hw` contains Qualcomm camera provider, display composer/allocator, audiohal, gatekeeper/keymaster/onekeymint, sensors multihal, wifi, power, thermal, bluetooth, gnss, qcrilNrd, `vendor.oplus.hardware.*` services (fingerprint@2.1, face@1.0, displaypanelfeature, nfc, charger, cryptoeng, ...) | vendor `/bin/hw` listing |
| VINTF files | `vendor/etc/vintf/`: `manifest`, `manifest_canoe.xml`, `manifest_alor.xml`, `compatibility_matrix.xml`; `product/etc/vintf/manifest` | listings |
| Dynamic system feature | `ro.boot.dynamic_partitions=true`, `ro.build.ab_update=true`, `ro.virtual_ab.enabled=true` (+ compression, userspace snapshots, io_uring) | vendor `build.prop` |
| Platform | `ro.board.platform=canoe`, `ro.product.board=canoe`, `ro.soc.manufacturer=QTI`, `ro.hardware.egl=adreno`, `ro.hardware.vulkan=adreno`, `ro.opengles.version=196610`, `ro.product.oplus.cpuinfo=SM8850` | vendor, odm `build.prop` |
| Keymaster / security | `ro.device.security.level=4`, `ro.strongbox.manufacturer=NXP`, `ro.strongbox.model=SN220`, `ro.crypto.metadata_init_delete_all_keys.enabled=true` | odm, vendor `build.prop` |
| External partitions | `ro.build.oplus_ext_partitions=my_engineering my_product my_heytap my_stock my_region my_carrier my_preload my_bigball my_company` | my_manifest `build.prop` |

## 6. Space in the Galaxy S20 `super` (9,437,184,000 bytes)

The Galaxy S20 `x1s` `super` group is **9,437,184,000 bytes** (9,000 MiB).
Sizes below are payload partition sizes (before any `lpmake` alignment and
metadata overhead, which need extra space).

| Scenario | Contents | Bytes | MiB | Share of S20 super | Free bytes | Free MiB |
|---|---|---:|---:|---:|---:|---:|
| A. Full base dynamic set | all 15 dynamic partitions | 11,316,613,120 | 10,792.36 | 119.92 % | **-1,879,429,120** | **-1,792.36** |
| B. Core 5 (`system`, `system_ext`, `product`, `vendor`, `odm`) | ColorOS vendor and odm included | 5,241,970,688 | 4,999.13 | 55.55 % | 4,195,213,312 | 4,000.87 |
| C. System stack 3 (`system`, `system_ext`, `product`) | ColorOS system base only | 1,901,604,864 | 1,813.51 | 20.15 % | 7,535,579,136 | 7,186.49 |
| D. C + Samsung vendor/odm | `x1s` vendor 1,072,431,104 B + odm 540,672 B (from `originos7-s20`) | 2,974,576,640 | 2,836.78 | 31.52 % | 6,462,607,360 | 6,163.22 |
| E. D + ColorOS `my_product`, `my_stock`, `my_region`, `my_manifest`, 4 stubs | keeps ColorOS apps/GMS and stock apps | 8,879,484,928 | 8,468.14 | 94.09 % | 557,699,072 | 531.86 |
| F. E + ColorOS `system_dlkm` | adds 14,503,936 B | 8,893,988,864 | 8,481.97 | 94.24 % | 543,195,136 | 518.03 |
| G. C + ColorOS `vendor`/`odm` + `my_region`, `my_manifest`, 4 stubs | no `my_product`/`my_stock`, ColorOS hardware tree | 5,310,906,368 | 5,064.88 | 56.28 % | 4,126,277,632 | 3,935.12 |
| H. `system_dlkm` + `vendor_dlkm` | DLKM logical partitions | 169,734,144 | 161.87 | 1.80 % | 9,267,449,856 | 8,838.13 |

Findings:

1. **The full base dynamic set does not fit.** A overflows the S20 `super` by
   1,879,429,120 bytes (1,792.36 MiB) before alignment and metadata. The three
   largest blocks are `odm` (2,818.22 MiB), `my_stock` (2,808.69 MiB) and
   `my_product` (2,756.93 MiB); together they are 8,383.84 MiB, 93.2 % of the
   entire S20 `super`.
2. Using the S20 hardware layer (Samsung `vendor`/`odm` from `originos7-s20`)
   removes the ColorOS Qualcomm `vendor` and `odm` (3,185.62 MiB) and makes
   the ColorOS `system` stack fit comfortably. Keeping ColorOS `my_product`,
   `my_stock`, `my_region` and `my_manifest` on top (scenario E/F) leaves only
   about 518–532 MiB of `super` before alignment, metadata and any expansion.
   That is tight: lpmake metadata, 4 KiB alignment and a safety margin
   (the `originos7-s20` method keeps a 52 MiB margin) can consume part of it;
   a light trim of `my_stock`/`my_product` is likely needed.
3. The `originos7-s20` `super` budget and margin (9,437,184,000 bytes, 52 MiB
   margin) are reused directly for this computation.
4. Base physical partitions do not fit the S20: `boot` is 100,663,296 B and
   `vendor_boot` 100,663,296 B against a 61,865,984-byte S20 `boot` slot (as
   recorded in `originos7-s20` `docs/BASE.md`); `dtbo` is 25,165,824 B
   against an 8,388,608-byte S20 `dtbo` image size in the same source. The
   OnePlus 15 `modem`, `xbl`, `tz`, `hyp`, `abl`, `dsp`, ... are Qualcomm
   `canoe` firmware, unusable on Exynos 990. Hardware layer images (boot,
   dtbo, vendor, odm, firmware) must come from the `x1s` route.

## 7. What this report does not prove

- No boot, no flash, no phone test.
- No full image extraction: file-level claims are limited to the directories
  and `build.prop` files read from sparse prefixes, plus full directory
  listings for `product` and `system_ext`. Large directories in `my_product`
  and `my_stock` were listed from a 400 MiB prefix; entries in chunks placed
  later in those partitions can be missing.
- The GKI 6.12 kernel version, kernel page size (4K vs 16K), VINTF XML content,
  camera HAL/library completeness, SELinux policy are not measured here.

## 8. Open items

1. **Hardware layer choice** (blocking): compare `originos7-s20` route
   (Samsung `x1s` Android 11 `vendor`/`odm` `G981BXXSNHYB1` + ArtisanKRNL 4.19
   + proven TWRP/lpmake installer; preferred a priori) and `hyperos4-s20`
   route (LineageOS 24 + HyOS990). Risks to check: Android 17 system
   (`ro.llndk.api_level=202604`, EROFS `lz4_0padding`/`compr_cfgs`/`big_pcluster`,
   required upstream kernel 5.13 printed by `dump.erofs`) on a 4.19 kernel and
   Android 11 vendor; 64-bit-only userspace; dynamic super fit with 518–532 MiB
   left in scenario E/F.
2. **Super layout decision**: drop ColorOS `vendor`/`odm`, choose which
   `my_*` partitions to keep (GMS lives in `my_product`), set the trim to keep
   `super` under 9,437,184,000 bytes with margin.
3. **Camera support**: inventory sensors, camera VINTF entries, HIDL/AIDL
   libraries missing from the S20 vendor, sepolicy; target GCam + Open Camera.
4. **Fingerprint**: real in-display FOD of `x1s`; integrate the ArtisanKRNL /
   `originos7-s20` fingerprint 2.1 HIDL work; study Miguel's circle hotfix.
5. **Miguel's 16.0.5 x1s zip** (5,897,736,122 B): read its ZIP central
   directory by Range, confirm CN/EU base, list its tools/fixes and reuse with
   credits.
6. **Branding**: patch About phone to show `camzzz` / `for x1s by tt:@flobrg59`
   and the repository version line instead of the base developer name.
7. **Base download hygiene**: the previous 8.4 GB of parts filled the 9.8 GB
   container root filesystem. For the next rounds use Range only and clean up
   parts; the four parts of this session could not be removed (permission
   denied, owned by another container user).
