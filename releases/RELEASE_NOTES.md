# ColorOS 17 for Galaxy S20 (x1s) — v1 release notes

**State: published as v1 (2026-12-17).** Branding: **for x1s by tt:@flobrg59**.
This is the first flashable package of the ColorOS 17 port for the Samsung
Galaxy S20 `x1s` (SM-G981B / SM-G980F). **No phone was flashed and no boot was
tested. The honest probability of booting is about 0–2 % (effectively zero)
after the boot-flow audit; this is an estimate, not a measurement.** All
package values below come from the built zip and its streaming verification.

> Static-verification update (2026-12-17, same day): host `secilc` 3.12
> compiles the v1 policy (rc 0); VNDK 30/linkerconfig is statically coherent;
> `media.c2` gives no VINTF error; the remaining VINTF failure is cosmetic
> (non-blocking dialog) and its fix `hw/vintf/fix-vintf-check.sh` is **not in
> v1** — it is planned for the next version. VNDK 30 APEX and SELinux mapping
> 30.0 **are** in v1. See [`../docs/ROUTE.md`](../docs/ROUTE.md) and
> [`../reports/VERIF-STATIQUE-v1.md`](../reports/VERIF-STATIQUE-v1.md). Install
> guides: [`../docs/INSTALL.md`](../docs/INSTALL.md),
> [`../docs/INSTALL.fr.md`](../docs/INSTALL.fr.md),
> [`../docs/INSTALL.es.md`](../docs/INSTALL.es.md); diagnostics:
> [`../docs/FIRST-BOOT-CHECK.md`](../docs/FIRST-BOOT-CHECK.md).

> Boot-flow audit update (2026-12-17, later round): a deterministic hard
> blocker was found before zygote: Android 17 `netbpfload` requires kernel
> 5.4/5.10, while the v1 boot kernel is 4.19.325. The VNDK 30 APEX is
> statically mountable (AOSP `com.android.vndk` key, AVB footer + hashtree,
> manifest v1, `minSdkVersion 36 ≤ 37`). No v2 was built; the v1 zip is
> unchanged. See [`../reports/VERIF-BOOT-v1.md`](../reports/VERIF-BOOT-v1.md).

## Release fields

- Tag: **v1** on `main`
- Title: ColorOS 17 for Galaxy S20 (x1s) — v1 (first untested build)
- Date: **2026-12-17**
- GoFile link: <https://gofile.io/d/BjciSkyF>
- Package: `ColorOS17-S20.zip` (one file, not split)
- Size: **7,287,911,598 bytes** (6.79 GiB)
- SHA-256: `e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495`
- MD5: `ad52dc8a633e540dd13da7a6574a806d`
- Base: OnePlus 15 EU `CPH2747_17.0.1.203(EX01)`, ColorOS 17, Android 17,
  SDK 37; Samsung Galaxy S20 `x1s` vendor/odm (Android 11 vendor API 30).
- Download page and TWRP steps: [`docs/DOWNLOAD.md`](../docs/DOWNLOAD.md)
- Streaming verification report: [`reports/VERIFY-v1.md`](../reports/VERIFY-v1.md)

The zip is larger than 2 GiB, so it is hosted on GoFile and is not a GitHub
release asset. This release carries the notes and hashes.

## What is inside

13 zip entries: four `META-INF/` directory entries and nine files.

| Entry | Role | Size (bytes) | SHA-256 |
|---|---|---:|---|
| `super.img` | Whole `super` partition image (deflate, 13-partition liblp table) | 9,382,658,048 | `5def862dd71479d667587dae96db4da81d2a0e3e24e14b34cfb49e4e8f3b6c13` |
| `boot.img` | ArtisanKRNL v5.0.0 kernel + ColorOS fstab injected | 44,994,560 | `95934d91d85ee8361b7fa3cf500c3a1e59dca95a32510e3c25704143e40e6115` |
| `dtbo.img` | ArtisanROM Aether 4.0.2 DTBO table (not Samsung stock) | 1,115,448 | `7200573f6001679357dce0c96c23714826f84f354ef5f4cd00704db50eebceea` |
| `META-INF/com/google/android/update-binary` | Shell installer entry point | 8,901 | `87ce6223a2a8aa2cf8db0be235e076763e65524cc99adf36575bb8c9fa1cba24` |
| `META-INF/com/google/android/updater-script` | Edify metadata script | 2,821 | `63ee1ea3792989eeeb9c343d909e09cc91bcf59d25bd24e0949547edcc5e533e` |
| `install-logical.sh` | super route: checks, write, read-back, backup | 17,126 | `53f3171e9b155e98847a1450704cb2b83a0c255b7399e8ec1bcbf83bf6f928cc` |
| `check-super.sh` | Super size and liblp table check (`EXPECTED=9382658048`) | 11,049 | `96db209b86198c63f89c2af8682e66d63455288fe3a923c5a5dfb1401c163717` |
| `images.sha256` | SHA-256 and size of the three `.img` entries | 257 | `e1c5429b2f85b7a632b3f39f02506e1832acddff6b71135d46a6f3ac2b25964d` |
| `FLASH-INFO.txt` | `FORMAT=1`, `VERSION=v1`, sizes, 13 partition rows | 2,502 | `b80fb0325e07f5773c7c8a7949b5e3b7c2385a61709ef9e4539e0221446bd05e` |

`super.img` is 9,382,658,048 bytes (device `super` 9,437,184,000 bytes, group
`group_basic` maximum 9,432,989,696 bytes, 490.996 MiB free under the cut).
The standard liblp table (geometry at offset 4096, metadata slots at 12288 and
77824) lists 13 readonly partitions in `group_basic`, one linear extent each:

| Partition | Size (bytes) | Start sector |
|---|---:|---:|
| `system` | 906,604,544 | 2048 |
| `system_ext` | 976,515,072 | 1773568 |
| `product` | 161,021,952 | 3682304 |
| `vendor` | 1,072,431,104 | 3997696 |
| `odm` | 540,672 | 6092800 |
| `my_product` | 3,045,736,448 | 6094848 |
| `my_stock` | 2,623,320,064 | 12044288 |
| `my_region` | 72,994,816 | 17168384 |
| `my_manifest` | 372,736 | 17311744 |
| `my_engineering` | 20,480 | 17313792 |
| `my_heytap` | 4,096 | 17315840 |
| `my_carrier` | 4,096 | 17317888 |
| `my_bigball` | 4,096 | 17319936 |

Build contents: 11 ColorOS 17 partitions rebuilt in legacy EROFS (neutralised
`.rc`/packages/permissions/VINTF on `system`, `system_ext`, `product`; `my_stock`
trimmed by 5 `del-app` packages; the other 9 unchanged), Samsung `x1s`
`vendor`/`odm` unchanged, `system` with VNDK 30 APEX in `/system/apex`, empty
VINTF matrix `level="4"`, SELinux mapping 30.0 and the branding
`for x1s by tt:@flobrg59` in `system/build.prop`. `dtbo.img` is the Artisan
DTBO table (1,115,448 bytes, identical to `originos7-s20` v10), chosen to match
the ArtisanKRNL boot; it is not a Samsung stock dtbo.

The zip contains no images for `vbmeta`, `metadata`, `userdata`, `bootloader`,
`recovery`, `modem`, `misc`, `persist`, `EFS` or `param`, and writes none of
them.

## Installer behaviour

- Refuses a wrong model with `E3004` (expects `SM-G980F` or `SM-G981B`, device
  `x1s`) before any write.
- Backs up `boot` and `dtbo` to `/sdcard/ColorOS17-backup/` (or
  `/tmp/ColorOS17-backup/` if `/sdcard` is not mounted) before flashing.
- Checks `FLASH-INFO.txt`, the real `super` partition size and the liblp table
  (`check-super.sh`) before writing.
- Writes `super.img` in one pass to `/dev/block/by-name/super`, reads it back
  against `images.sha256`, then writes and reads back `boot.img` and `dtbo.img`.
- Logs everything to `/tmp/recovery.log`.

## Verification

- `tools/verify/verify-zip.sh --streaming ColorOS17-S20.zip`: **VERDICT:
  PARTIAL, exit code 3**, **92 streaming checks passed**. Checked the 13
  entries (names, sizes, CRC-32, decompressed SHA-256 of every entry),
  `images.sha256`, `FLASH-INFO.txt`, the standard liblp table of `super.img`
  (geometry, checksums, group, device, 13 partition sizes and starts),
  `ANDROID!` boot magic, DTBO magic/total_size, `sh -n` on the three shell
  scripts, and white-box installer markers (model check, backup,
  `/tmp/recovery.log`, 13 partitions, no `package_extract_file` on `super.img`).
  Streaming mode does not inspect EROFS trees inside `super.img`; those are
  covered by build-time per-partition SHA-256 read-back (`work/super/verify.json`,
  errors none).
- `tools/verify/test-installer.sh ColorOS17-S20.zip`: **41 passed, 0 failed**
  (check-super accepts the real zip and refuses wrong super size, missing
  device and missing zip; update-binary refuses a wrong model with E3004 and a
  missing zip with E3003 before writing; install-logical backs up then refuses
  a missing super device with code 42; full super route on a 1 MiB fixture zip
  backs up, writes and reads back with exit 0).
- `tools/verify/verify-zip.sh` is the repository gate; `reports/VERIFY-v1.md`
  holds the full entry table and all 92 checks.
- No phone, recovery or bootloader was used. No flash was performed. This
  release does not claim that the port boots.

## Honest boot probability and known risks

**Probability of booting: ≈0 % (0–2 %)** (revised down after the boot-flow
audit; see [`docs/ROUTE.md`](../docs/ROUTE.md) and
[`reports/VERIF-BOOT-v1.md`](../reports/VERIF-BOOT-v1.md)). This is a reasoned
estimate, not a measurement. The main points:

- **Hard kernel/BPF blocker (v1)**: ColorOS 17's tethering APEX runs
  `netbpfload`, which requires kernel ≥ 5.4 (25Q2) and ≥ 5.10 (25Q4); the v1
  boot kernel is 4.19.325. It exits with `Android 25Q2 requires kernel 5.4.`
  before loading BPF programs; init either reboots with `bpfloader-failed` or
  waits forever on `bpf.progs_loaded=1` before `zygote-start`. The v1 package
  cannot reach Android on this kernel; a newer kernel is required, and no v2
  was built.

- **SELinux**: mapping 30.0 is in v1 and host `secilc` 3.12 compiles the policy
  with the Android 17 init arguments (rc 0). On-device ARM64 `secilc` and
  runtime denials under enforcing are still unproven.
- **APEX / linkerconfig**: the VNDK 30 APEX sits in `/system/apex`, vendor sets
  `ro.vndk.version=30`, and manifest/lists match linkerconfig 17. The embedded
  AOSP `com.android.vndk` key, AVB `SHA256_RSA4096` footer + hashtree, manifest
  version 1 and `minSdkVersion 36 ≤ 37` are verified statically
  (`reports/VERIF-BOOT-v1.md`); preinstalled APEXes use embedded `apex_pubkey`
  (no `/system/etc/security/apex` required). Only the runtime ARM64 mount and
  SELinux access remain unproven.
- **`media.c2`**: no VINTF error; framework `software` and vendor `sec_c2` are
  in separate manifests and `libvintf` 17 does not call HAL presence checks.
- **VINTF cosmetic failure**: v1 logs `verifyBuildAtBoot` errors on sepolicy
  30.0 and vendor-ndk 30 and shows the non-blocking “internal problem” dialog;
  the fix `hw/vintf/fix-vintf-check.sh` is not in v1 and is planned for the next
  version.
- **IMS / radio not integrated**: no complete Samsung IMS/radio stack; calls,
  VoLTE and mobile data are not expected to work without integration.
- **RRO not compiled**: CarrierConfig and fingerprint overlays are not compiled
  (`aapt2` absent); IMS configuration and FOD are not applied.
- **Never tested on hardware**: display, touch, Wi-Fi, Bluetooth, sound,
  cameras, fingerprint, storage and boot itself are unverified. Do not report a
  function as working before you see it work.

## TWRP install (short)

Full steps, errors and rollback: [`docs/INSTALL.md`](../docs/INSTALL.md) (also
French and Spanish versions).

1. Verify size in bytes, SHA-256 and MD5 against the fields above and
   [`docs/ZIP.txt`](../docs/ZIP.txt). Stop on any mismatch.
2. Copy `ColorOS17-S20.zip` to a microSD card (exFAT/ext4) or re-copy it to
   `/sdcard` after Format Data; keep a second copy.
3. Boot TWRP, `Wipe` > `Format Data`, confirm (mandatory before first boot).
4. `Install` > `ColorOS17-S20.zip`, confirm. Stop on any `REFUSED` line and
   read `/tmp/recovery.log`; save the log before rebooting.
5. `Reboot` > `System`; wait up to 15 minutes. If it fails, follow
   [`docs/FIRST-BOOT-CHECK.md`](../docs/FIRST-BOOT-CHECK.md).

Full details and verification commands: [`docs/DOWNLOAD.md`](../docs/DOWNLOAD.md).
Unofficial project; flash at your own risk. A bad flash can make the phone
unusable.
