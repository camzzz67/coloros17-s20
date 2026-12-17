# VERIFY-v1 - ColorOS17-S20.zip streaming verification

- Date: 2026-12-17 05:31 UTC
- Package: `ColorOS17-S20.zip`
- Size: **7287911598 bytes** (6.79 GiB)
- SHA-256: `e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495`
- MD5: `ad52dc8a633e540dd13da7a6574a806d`
- Command: `tools/verify/verify-zip.sh --streaming ColorOS17-S20.zip --report reports/VERIFY-v1.md`
- Verdict: **PARTIAL - 92 streaming checks passed; EROFS trees, fsck and on-device content are not checked (expected in streaming mode)**

The zip is read in streaming mode: every entry is decompressed in
4 MiB chunks and hashed on the fly, without extracting the images
to disk.

## Entries (13)

| Entry | Method | Size (bytes) | CRC-32 | SHA-256 |
|---|---|---:|---|---|
| `META-INF/` | dir | 0 | - | - |
| `META-INF/com/` | dir | 0 | - | - |
| `META-INF/com/google/` | dir | 0 | - | - |
| `META-INF/com/google/android/` | dir | 0 | - | - |
| `META-INF/com/google/android/update-binary` | deflate | 8901 | `a5f82895` | `87ce6223a2a8aa2cf8db0be235e076763e65524cc99adf36575bb8c9fa1cba24` |
| `META-INF/com/google/android/updater-script` | deflate | 2821 | `7e1b787e` | `63ee1ea3792989eeeb9c343d909e09cc91bcf59d25bd24e0949547edcc5e533e` |
| `install-logical.sh` | deflate | 17126 | `14585ffc` | `53f3171e9b155e98847a1450704cb2b83a0c255b7399e8ec1bcbf83bf6f928cc` |
| `check-super.sh` | deflate | 11049 | `bd74b5b2` | `96db209b86198c63f89c2af8682e66d63455288fe3a923c5a5dfb1401c163717` |
| `images.sha256` | deflate | 257 | `a484eb07` | `e1c5429b2f85b7a632b3f39f02506e1832acddff6b71135d46a6f3ac2b25964d` |
| `FLASH-INFO.txt` | deflate | 2502 | `7c48e85e` | `b80fb0325e07f5773c7c8a7949b5e3b7c2385a61709ef9e4539e0221446bd05e` |
| `super.img` | deflate | 9382658048 | `c21955ac` | `5def862dd71479d667587dae96db4da81d2a0e3e24e14b34cfb49e4e8f3b6c13` |
| `boot.img` | deflate | 44994560 | `6772a1d2` | `95934d91d85ee8361b7fa3cf500c3a1e59dca95a32510e3c25704143e40e6115` |
| `dtbo.img` | deflate | 1115448 | `7acf8e68` | `7200573f6001679357dce0c96c23714826f84f354ef5f4cd00704db50eebceea` |

## Checks

| Result | Check |
|---|---|
| PASS | zip has no duplicate entry names |
| PASS | zip has exactly 13 entries (got 13) |
| PASS | zip entries are exactly the expected 13 (missing=[] extra=[]) |
| PASS | directory entry META-INF/ (mode 40755) |
| PASS | directory entry META-INF/com/ (mode 40755) |
| PASS | directory entry META-INF/com/google/ (mode 40755) |
| PASS | directory entry META-INF/com/google/android/ (mode 40755) |
| PASS | entry META-INF/com/google/android/update-binary size 8901 matches central directory |
| PASS | entry META-INF/com/google/android/update-binary CRC-32 a5f82895 matches central directory |
| PASS | entry META-INF/com/google/android/updater-script size 2821 matches central directory |
| PASS | entry META-INF/com/google/android/updater-script CRC-32 7e1b787e matches central directory |
| PASS | entry install-logical.sh size 17126 matches central directory |
| PASS | entry install-logical.sh CRC-32 14585ffc matches central directory |
| PASS | entry check-super.sh size 11049 matches central directory |
| PASS | entry check-super.sh CRC-32 bd74b5b2 matches central directory |
| PASS | entry images.sha256 size 257 matches central directory |
| PASS | entry images.sha256 CRC-32 a484eb07 matches central directory |
| PASS | entry FLASH-INFO.txt size 2502 matches central directory |
| PASS | entry FLASH-INFO.txt CRC-32 7c48e85e matches central directory |
| PASS | entry super.img size 9382658048 matches central directory |
| PASS | entry super.img CRC-32 c21955ac matches central directory |
| PASS | entry boot.img size 44994560 matches central directory |
| PASS | entry boot.img CRC-32 6772a1d2 matches central directory |
| PASS | entry dtbo.img size 1115448 matches central directory |
| PASS | entry dtbo.img CRC-32 7acf8e68 matches central directory |
| PASS | super.img: 9382658048 bytes, SHA-256 5def862dd71479d667587dae96db4da81d2a0e3e24e14b34cfb49e4e8f3b6c13 |
| PASS | boot.img: 44994560 bytes, SHA-256 95934d91d85ee8361b7fa3cf500c3a1e59dca95a32510e3c25704143e40e6115 |
| PASS | dtbo.img: 1115448 bytes, SHA-256 7200573f6001679357dce0c96c23714826f84f354ef5f4cd00704db50eebceea |
| PASS | super.img is compressed with deflate (method 8) |
| PASS | META-INF/com/google/android/update-binary mode 0755 |
| PASS | META-INF/com/google/android/updater-script mode 0644 |
| PASS | install-logical.sh mode 0755 |
| PASS | check-super.sh mode 0755 |
| PASS | images.sha256 has exactly the three .img lines with sha256, size, name |
| PASS | images.sha256 super.img matches pinned size and SHA-256 |
| PASS | images.sha256 boot.img matches pinned size and SHA-256 |
| PASS | images.sha256 dtbo.img matches pinned size and SHA-256 |
| PASS | FLASH-INFO.txt has no duplicate key=value fields |
| PASS | FLASH-INFO FORMAT=1 (got '1') |
| PASS | FLASH-INFO VERSION=v1 (got 'v1') |
| PASS | FLASH-INFO ROM=ColorOS17-S20 (got 'ColorOS17-S20') |
| PASS | FLASH-INFO BRANDING=for x1s by tt:@flobrg59 (got 'for x1s by tt:@flobrg59') |
| PASS | FLASH-INFO SUPER_PARTITION=9437184000 (got '9437184000') |
| PASS | FLASH-INFO SUPER_IMAGE=9382658048 (got '9382658048') |
| PASS | FLASH-INFO GROUP_NAME=group_basic (got 'group_basic') |
| PASS | FLASH-INFO GROUP_MAX=9432989696 (got '9432989696') |
| PASS | FLASH-INFO PARTITION_COUNT=13 (got '13') |
| PASS | FLASH-INFO.txt lists the 13 partitions with the pinned sizes |
| PASS | super.img: liblp geometry at offset 4096 (magic 0x616c4467, size 52) |
| PASS | super.img: geometry checksum valid |
| PASS | super.img: metadata max 65536, slots 2, logical block 4096 |
| PASS | super.img: backup geometry at 8192 matches |
| PASS | super.img: metadata version 10.0, header 128 bytes |
| PASS | super.img: metadata header checksum valid |
| PASS | super.img: tables checksum valid |
| PASS | super.img: metadata slot 1 matches slot 0 |
| PASS | super.img: default group flags 0, maximum 0 |
| PASS | super.img: group group_basic flags 0, maximum 9432989696 |
| PASS | super.img: block device super, 9437184000 bytes, first sector 2048, alignment 1 MiB |
| PASS | super.img: liblp table lists 13 partitions (got 13) |
| PASS | super.img: 13 partitions readonly, group_basic, one linear extent each, pinned sizes and starts |
| PASS | super.img: last partition end inside cut image (8867811328 <= 9382658048) |
| PASS | super.img: 4096 reserved zero bytes before primary geometry |
| PASS | boot.img: Android boot image magic ANDROID! |
| PASS | dtbo.img: DT table magic 0xd7b7ab1e |
| PASS | dtbo.img: header total_size 1115448 equals file size |
| PASS | dtbo.img: header 32 bytes, entry 32 bytes |
| PASS | dtbo.img: 5 entries fit the 1115448-byte Artisan table |
| PASS | update-binary starts with #!/sbin/sh |
| PASS | update-binary smaller than 10000 bytes (8901) |
| PASS | update-binary calls install-logical.sh |
| PASS | update-binary calls check-super.sh |
| PASS | update-binary checks models SM-G980F / SM-G981B |
| PASS | update-binary logs to /tmp/recovery.log |
| PASS | update-binary backs up boot/dtbo to ColorOS17-backup |
| PASS | updater-script checks SM-G980F / SM-G981B and aborts otherwise |
| PASS | updater-script aborts with E3004 on wrong model |
| PASS | updater-script backs up boot and dtbo before flashing |
| PASS | updater-script flashes super, boot and dtbo |
| PASS | updater-script extracts and runs check-super.sh and install-logical.sh |
| PASS | updater-script mentions /tmp/recovery.log |
| PASS | updater-script never calls package_extract_file on super.img |
| PASS | check-super.sh has EXPECTED=9382658048 filled in |
| PASS | check-super.sh parses the standard liblp layout (geometry 4096, header 12288) |
| PASS | install-logical.sh logs to /tmp/recovery.log |
| PASS | install-logical.sh backs up to ColorOS17-backup |
| PASS | install-logical.sh names all 13 logical partitions |
| PASS | install-logical.sh implements the super.img route |
| PASS | check-super.sh reads FLASH-INFO.txt from the zip |
| PASS | sh -n update-binary (exit 0) |
| PASS | sh -n install-logical.sh (exit 0) |
| PASS | sh -n check-super.sh (exit 0) |

## Verdict and limits

- All 92 streaming checks passed.
- Streaming mode cannot inspect the EROFS trees inside the 13 logical
  partitions of `super.img`. Their integrity is covered only by the
  full `super.img` SHA-256, the liblp table and `verify_super.py` at
  build time (all 13 partition hashes checked before packing).
- No phone, recovery or bootloader was used. This report says nothing
  about flashing or booting the ROM on a Galaxy S20.
- The verdict is PARTIAL (exit code 3), not PASS.

## Installer white-box bench

Command: `tools/verify/test-installer.sh ColorOS17-S20.zip` — **41 passed, 0
failed**. Key results:

- `sh -n` passes on `update-binary`, `install-logical.sh` and `check-super.sh`
  with `EXPECTED=9382658048` filled in.
- `check-super.sh` accepts the real zip with a sparse 9,437,184,000-byte super
  device (`exit 0`), and refuses a super of another size (`exit 14`), a missing
  super device (`exit 11`) and a missing zip (`exit 13`).
- `update-binary` refuses a wrong model with `E3004` (`exit 3`) and a missing
  zip with `E3003` (`exit 3`) before any write.
- `install-logical.sh` backs up `boot` and `dtbo` then refuses a missing super
  device with code 42, without writing super.
- Full super route on a 1 MiB fixture zip carrying the real liblp table:
  backup, table check, write, read-back and `exit 0`; the fixture device and
  backup contents match the inputs.

The adapted copies in this bench only replace device, backup and log paths
(`/dev/block/by-name`, `/sdcard`, `/tmp` paths) and relax the `-b` test to `-e`
for regular files; the real partitioning code paths are exercised unchanged.
