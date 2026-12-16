# Base package: OnePlus 15 EU `CPH2747_17.0.1.203(EX01)`

This page records the base OTA used by the ColorOS 17 port for the Galaxy S20
(`x1s`). Nothing here is a ROM image; the package is not stored in this
repository. All facts were measured on 2026-12-16 from the container bytes by
streaming, without writing the 8.99 GB zip as one file.

Machine-readable copy: [`manifest/base.json`](../manifest/base.json).

## 1. Identity

| Field | Value |
|---|---|
| OEM / market name | OnePlus 15, EU |
| Model / product / device code | `CPH2747` / `CPH2747EEA` / `OP611FL1` |
| Device codename in build props | `ossi`; platform `canoe`; board `SM8850` |
| Display version | `CPH2747_17.0.1.203(EX01)` |
| OTA version | `CPH2747_11.C.82_1820_202611171020` |
| Build id / incremental | `CP2A.260605.016` / `B.R4T3.13ebdb6_12c69f3_12baa91` |
| OS / Android / SDK | ColorOS 17.0, `V17.0.0` (display `17.0.1`), Android 17, SDK 37 |
| Build fingerprint | `OnePlus/CPH2747EEA/OP611FL1:17/CP2A.260605.016/B.R4T3.13ebdb6_12c69f3_12baa91:user/release-keys` |
| Security patch | 2026-11-01 (system and vendor) |
| Build timestamp | 2026-11-17 10:20 UTC (`ota_version`), published time 1796623617 |
| OTA type | A/B (`ota-type=AB`), streaming full package |
| Project / NV id | `24863`, `oplus_hex_nv_id=44` |
| Region | EUEX / GDPR (`my_region` type `EUEX_all`, version name `XEU0000`, `ro.oplus.pipeline_key=EUEX`) |
| Mainline version | `371559000` |

## 2. Container hash and size

| Item | Value |
|---|---|
| File size | 8,994,489,858 bytes |
| MD5 | `a961d71af8960865d29b2c8e1000c98e` (equals the catalog `md5`) |
| SHA-256 | `d3337d1049163b5876f576e12df41e2b3abb12de52ad59b974aab245efa30dfb` |
| Hash method | streamed over the four contiguous parts of the package; no full zip on disk |
| Package CRC32 of `payload.bin` (ZIP) | `0xc1325bc1` |

## 3. ZIP layout

All five entries are stored (method 0, no compression). Offsets are measured
from ZIP parsing; data offsets match the OTA metadata property
`ota-property-files`.

| Entry | Local header offset | Data offset | Size (bytes) | CRC32 |
|---|---:|---:|---:|---|
| `payload.bin` | 0 | 61 | 8,994,483,583 | `c1325bc1` |
| `payload_properties.txt` | 8,994,483,644 | 8,994,483,696 | 457 | `b95b8dd9` |
| `care_map.pb` | 8,994,484,153 | 8,994,484,194 | 503 | `60503dcc` |
| `META-INF/com/android/metadata.pb` | 8,994,484,697 | 8,994,484,759 | 1,010 | `80a9367c` |
| `META-INF/com/android/metadata` | 8,994,485,769 | 8,994,485,828 | 1,198 | `4187ebda` |

Central directory is at offset 8,994,487,797 (5 entries, 403 bytes). The
package has no signature block.

### Payload

`payload.bin` starts at ZIP offset 61 with `CrAU`:

| Field | Value |
|---|---|
| Payload format version | 2 |
| Manifest size | 330,742 bytes |
| Metadata signature size | 523 bytes |
| Payload metadata total (`payload_metadata.bin` size) | 331,289 bytes |
| Manifest block size | 4096 |
| Manifest minor version | 9 |
| Data blob start in ZIP | 61 + 24 + 330,742 + 523 = 331,350 |
| `FILE_SIZE` | 8,994,483,583 |
| `FILE_HASH` (base64) | `73gRzyhB9uj8P6Tyly82scRj1XD18cED0+MLVFuB7d0=` |
| `METADATA_SIZE` / `METADATA_HASH` | 330,766 / `2U00V724+YVuKrZj92I1klWhHq19ijpDJBow0Rl7XIQ=` |

`payload_properties.txt`:

```
FILE_HASH=73gRzyhB9uj8P6Tyly82scRj1XD18cED0+MLVFuB7d0=
FILE_SIZE=8994483583
METADATA_HASH=2U00V724+YVuKrZj92I1klWhHq19ijpDJBow0Rl7XIQ=
METADATA_SIZE=330766
android_version=17
forbid_ota_local_update=false
ota_root_or_debug=false
oplus_update_engine_verify_disable=0
ota_target_version=CPH2747_11.C.82_1820_202611171020
oplus_rom_version=V17.0.0
security_patch=2026-11-01
security_patch_vendor=2026-11-01
oplus_separate_soft=24863
mainline_version=371559000
```

ZIP `META-INF/com/android/metadata` (relevant fields):

```
android_version=17
build_type=user
display_os_version=17.0.1
google_patch=20261101
oplus_disable_postinstall=no
oplus_hex_nv_id=44
oplus_project_numbers=24863
os_version=V17.0.0
ota-id=CPH2747_11.C.82_1820_202611171020
ota-property-files=payload_metadata.bin:61:331289,payload.bin:61:8994483583,payload_properties.txt:8994483696:457,care_map.pb:8994484194:503,metadata:8994485828:1198,metadata.pb:8994484759:1010
ota-streaming-property-files=payload.bin:61:8994483583,payload_properties.txt:8994483696:457,care_map.pb:8994484194:503,metadata:8994485828:1198,metadata.pb:8994484759:1010
ota-type=AB
post-build=OnePlus/CPH2747EEA/OP611FL1:17/CP2A.260605.016/B.R4T3.13ebdb6_12c69f3_12baa91:user/release-keys
post-sdk-level=37
post-security-patch-level=2026-11-01
pre-device=OP611FL1
product_name=CPH2747EEA
version_name=CPH2747_17.0.1.203(EX01)
```

## 4. Sources and retrieval

Catalog entry (EU, OnePlus 15, version `CPH2747_17.0.1.203(EX01)`, release id
`59f4f83c738c9d0d84033768`):

- Page: <https://roms.danielspringer.at/index.php?title=OnePlus_15>
- API: <https://roms.danielspringer.at/api/ota.php?model=CPH2747> (26 releases
  catalogued on 2026-12-16; `is_latest=true` for this release)

Download links known for this release:

- Catalog `source_url` (SG node):
  `https://component-ota-sg.allawnos.com/downloadCheck?c=7bd2913e284449290a5556f9294edc54&p=f088224e016a1389acbc950c4733df32452842c17f63c0ee784ec6829fc3866541b1301af8527fb6445e452b5ef4&d=b7ce601143611397f3f2d646007a853e1a3c4ed07f2b97f43c4dd1d191cbd2714cbd320fe30771e9&g=10eab6008d5642cf42abd2aa41f847cb&id=6b16282f7d8131017f15c767&taste=1&supportDLTaste=0&mode=1&tr=manual&s=2622b241b842f0344fdda8a8b3024841`
- EU `manualUrl` from the OTA protocol (taste mode, region EU):
  `https://component-ota-eu.allawnos.com/downloadCheck?c=cd7200005b2a525acf9bc7ae05e3293a&p=c25c9713dbb4a25f8a9e35fe3e3ce31705f7da1aa7df73752863d2fc53c03986476dada6368e863862f8181c2077&d=851ad54c99bfa241d5d076b47975b91b5ae3d60ba797246f7975c5af5dc86d924a61afb32ddb8867&g=d256e581826faa02bf50a06180697a3d&id=6b16282f7d8131017f15c767&taste=1&supportDLTaste=0&mode=1&tr=manual&s=1f15a4421905b4366fe93e6ac5eaeae8`
- Resolved CDN URL used for the streamed download (ephemeral, expired
  2026-12-16 22:56 UTC):
  `https://gauss-compota-c-fr.allawnofs.com/remove-cd7200005b2a525acf9bc7ae05e3293a/g-d256e581826faa02bf50a06180697a3d/component-ota/26/11/18/694d9c2dceae477d92bd5cccdf56a21e.zip?sign=...&x-oss-expires=1797461801`

The signed CDN URL is not stable. Resolve it again from a `downloadCheck` URL
(the EU node returns a redirect with OSS signing parameters). The `downloadCheck`
links can rotate; the catalog entry and the OTA API can provide fresh ones.
The CDN answered 403 and error 2306 at some times during the previous session;
mirrors (daxiaamu, archive oneplus) are reported to exist but were not verified
in this round.

## 5. Work without a full copy (HTTP Range)

The package is read by HTTP Range requests or from contiguous parts. Do not
write the 8.99 GB zip when disk space is limited (the extraction container has
a 9.8 GB root filesystem):

- Last 128 KiB -> EOCD and central directory (entry names, offsets, sizes).
- 4 KiB at `payload.bin` data offset 61 -> `CrAU` header, then
  `manifest_size` bytes -> protobuf manifest (partitions, sizes, operations).
- 457 bytes at offset 8,994,483,696 -> `payload_properties.txt`.
- Any payload operation blob at `payload.bin data offset 331,350 + op.data_offset`.
- To read a file inside an EROFS partition, rebuild only a prefix (for example
  160 MiB), extend it to the full partition size as a sparse file, and use
  `dump.erofs --cat`. See [`tools/stream/`](../tools/stream/README.md).

To re-check the hashes in a stream from four parts:

```sh
cat part_0 part_1 part_2 part_3 | md5sum
cat part_0 part_1 part_2 part_3 | sha256sum
```

Expected: `a961d71af8960865d29b2c8e1000c98e` and
`d3337d1049163b5876f576e12df41e2b3abb12de52ad59b974aab245efa30dfb`.
