# Download ColorOS 17 for the Galaxy S20 (x1s) — v1

This page records the published **v1** release. All fields come from the
measured `ColorOS17-S20.zip` and its streaming verification; the zip was never
flashed on a phone and no boot is claimed.

- Repository: <https://github.com/camzzz67/coloros17-s20>
- Release: **v1** (2026-12-17)
- Branding: **for x1s by tt:@flobrg59**
- Package: `ColorOS17-S20.zip`, one file, **7,287,911,598 bytes** (6.79 GiB)

## 0. Single link

GoFile: <https://gofile.io/d/BjciSkyF>

The ROM is one zip, served by GoFile like the other `x1s` ports. The zip is
larger than 2 GiB and is not a GitHub release asset; the GitHub release `v1`
carries the notes, hashes and these fields. No split, no `.part00`, no
assembly step.

## Published release fields (v1)

- Link: single GoFile link in section 0 above
- Size: **7,287,911,598 bytes** (6.79 GiB)
- SHA-256: `e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495`
- MD5: `ad52dc8a633e540dd13da7a6574a806d`
- Date: 2026-12-17
- Tag: `v1` on `main`

Check the file size in bytes and both hashes before flashing. Stop on any
difference.

## What is in the zip

13 entries: four `META-INF/` directory entries and nine files. Every image is
stored with deflate; all entries streamed, CRC-32 checked and hashed.

| Entry | Role | Size (bytes) | SHA-256 |
|---|---|---:|---|
| `super.img` | Whole `super` partition image with its 13-partition liblp table | 9,382,658,048 | `5def862dd71479d667587dae96db4da81d2a0e3e24e14b34cfb49e4e8f3b6c13` |
| `boot.img` | ArtisanKRNL v5.0.0 kernel + ColorOS fstab injected | 44,994,560 | `95934d91d85ee8361b7fa3cf500c3a1e59dca95a32510e3c25704143e40e6115` |
| `dtbo.img` | ArtisanROM Aether 4.0.2 DTBO table (1,115,448 bytes) | 1,115,448 | `7200573f6001679357dce0c96c23714826f84f354ef5f4cd00704db50eebceea` |
| `META-INF/com/google/android/update-binary` | Shell installer entry point | 8,901 | `87ce6223a2a8aa2cf8db0be235e076763e65524cc99adf36575bb8c9fa1cba24` |
| `META-INF/com/google/android/updater-script` | Edify metadata script (model check, backup, abort) | 2,821 | `63ee1ea3792989eeeb9c343d909e09cc91bcf59d25bd24e0949547edcc5e533e` |
| `install-logical.sh` | super route: checks, one write, read-back, backup | 17,126 | `53f3171e9b155e98847a1450704cb2b83a0c255b7399e8ec1bcbf83bf6f928cc` |
| `check-super.sh` | Pre-write super size and liblp table check (`EXPECTED=9382658048`) | 11,049 | `96db209b86198c63f89c2af8682e66d63455288fe3a923c5a5dfb1401c163717` |
| `images.sha256` | SHA-256 and size of `super.img`, `boot.img`, `dtbo.img` | 257 | `e1c5429b2f85b7a632b3f39f02506e1832acddff6b71135d46a6f3ac2b25964d` |
| `FLASH-INFO.txt` | `FORMAT=1`, `VERSION=v1`, sizes, 13 partition rows, warnings | 2,502 | `b80fb0325e07f5773c7c8a7949b5e3b7c2385a61709ef9e4539e0221446bd05e` |

`FLASH-INFO.txt` header fields:

```text
FORMAT=1
VERSION=v1
ROM=ColorOS17-S20
BRANDING=for x1s by tt:@flobrg59
TARGET=Samsung Galaxy S20 x1s (SM-G981B / SM-G980F)
SUPER_PARTITION=9437184000
SUPER_IMAGE=9382658048
GROUP_NAME=group_basic
GROUP_MAX=9432989696
PARTITION_COUNT=13
```

Logical partitions in `super.img` (`group_basic`, logical block 4096, 1 MiB
alignment, metadata 65,536 bytes × 2 slots, standard liblp layout):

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

The image is cut to 9,382,658,048 bytes (device 9,437,184,000 bytes minus the
52 MiB safety margin); the last extent ends at 8,867,811,328 bytes, leaving
514,846,720 bytes (491.0 MiB) under the cut and 569,372,672 bytes (543.0 MiB)
under the device.

### boot, dtbo and base

- Base firmware: OnePlus 15 EU `CPH2747_17.0.1.203(EX01)`, ColorOS 17,
  Android 17, SDK 37; Samsung Galaxy S20 `x1s` vendor/odm
  (`G981BXXSNHYB1`), Android 11 vendor API 30.
- `boot.img`: ArtisanKRNL v5.0.0 kernel with the first-stage fstab injected
  (`hw/ref/fstab.exynos990.x1s-artisan`, fstab 3,128 bytes, SHA-256
  `845e429d…c538`), 44,994,560 bytes.
- `dtbo.img`: **Artisan** DTBO table from ArtisanROM Aether 4.0.2, not a
  Samsung stock dtbo. The base image is 8 MiB; its DT table header declares
  `total_size` 1,115,448 bytes and the shipped file is the first 1,115,448
  bytes. It is identical to the dtbo in `originos7-s20` v10 (SHA-256
  `7200573f…ceea`). This matches the ArtisanKRNL boot and the `originos7-s20`
  hardware layer.
- Installer scripts are adapted GPL-3.0-or-later code from
  `camzzz67/originos7-s20` (`assets/`).

### What the installer does

1. Checks the model `SM-G980F` / `SM-G981B` (`x1s`); a wrong device aborts with
   `E3004` before any write.
2. Backs up `boot` and `dtbo` to `/sdcard/ColorOS17-backup/` (or
   `/tmp/ColorOS17-backup/` if `/sdcard` is not mounted).
3. Reads `FLASH-INFO.txt` and runs `check-super.sh`: real `super` partition
   size, `super.img` size in the zip and the standard liblp table must match.
4. Writes `super.img` to `/dev/block/by-name/super` in one pass and reads it
   back against `images.sha256` (`install-logical.sh`), then writes and reads
   back `boot.img` and `dtbo.img`.
5. Logs every line to `/tmp/recovery.log`.

The zip writes only `super`, `boot` and `dtbo`. It does **not** write
`vbmeta`, `metadata`, `userdata`, `bootloader`, `recovery`, `modem`, `misc`,
`persist`, `EFS`, `param` or any other partition.

## Install in TWRP (short)

The complete guide is [`INSTALL.md`](INSTALL.md) (also
[`INSTALL.fr.md`](INSTALL.fr.md) and [`INSTALL.es.md`](INSTALL.es.md)). Read
[`releases/RELEASE_NOTES.md`](../releases/RELEASE_NOTES.md) and
[`ROUTE.md`](ROUTE.md) first. The port has never been flashed or booted.

1. On the PC, verify the size in bytes and both hashes:

   ```sh
   sha256sum ColorOS17-S20.zip
   md5sum ColorOS17-S20.zip
   ```

   Compare with the fields above and [`docs/ZIP.txt`](ZIP.txt). Stop on any
   difference.
2. Copy the zip to a microSD card (exFAT or ext4; FAT32 cannot hold 6.79 GiB)
   or copy it back to `/sdcard` after Format Data; keep a second copy on the PC.
   Format Data erases internal storage, including any zip stored there.
3. Boot TWRP (`Volume Up` + `Power`).
4. `Wipe` > `Format Data`, type `yes`, confirm, wait for `Done`. This is
   mandatory before the first boot.
5. `Install` > `ColorOS17-S20.zip`, swipe to confirm. The installer must accept
   `SM-G980F`/`SM-G981B`, save `boot` and `dtbo` to `/sdcard/ColorOS17-backup/`,
   pass `check-super.sh`, write and read back `super.img`, then write and read
   back `boot.img` and `dtbo.img`. Stop on any `REFUSED`/`ABORT` line and read
   `/tmp/recovery.log`; save the log before rebooting.
6. `Reboot` > `System`. Wait up to 15 minutes on the first boot. A non-blocking
   “There's an internal problem with your device” dialog is expected in v1
   (cosmetic VINTF; fixed in the next version). If boot fails, follow
   [`FIRST-BOOT-CHECK.md`](FIRST-BOOT-CHECK.md) before reflashing. Do not report
   any function as working before you see it work on the phone.

## Verify the package yourself

Streaming verification (reads the zip without extracting the images):

```sh
tools/verify/verify-zip.sh --streaming ColorOS17-S20.zip
```

Expected verdict: **PARTIAL, exit code 3** — 92 streaming checks pass; EROFS
trees inside the partitions are not checked in streaming mode. Report:
[`reports/VERIFY-v1.md`](../reports/VERIFY-v1.md). White-box installer bench:

```sh
tools/verify/test-installer.sh ColorOS17-S20.zip
```

Expected: 41 passed, 0 failed.

## Documentation languages

The main repository documentation is in **English** (`README.md`,
`docs/STATE.md`, `docs/ROUTE.md`, `docs/FIRST-BOOT-CHECK.md`, `reports/*`,
`releases/*`, this page). The install guide has three versions:
[`INSTALL.md`](INSTALL.md) (English), [`INSTALL.fr.md`](INSTALL.fr.md)
(French) and [`INSTALL.es.md`](INSTALL.es.md) (Spanish). The first-boot check
page is English.

## Honest boot probability and known risks

**Probability of booting: ≈0 % (0–2 %)** (revised down after the boot-flow
audit; see [`ROUTE.md`](ROUTE.md) and
[`../reports/VERIF-BOOT-v1.md`](../reports/VERIF-BOOT-v1.md)). This is an
estimate, not a measurement. The main points:

- **Hard kernel/BPF blocker (v1)**: Android 17 `netbpfload` from the ColorOS
  tethering APEX requires kernel ≥ 5.4 (25Q2) and ≥ 5.10 (25Q4); the v1 boot
  kernel is 4.19.325. `netbpfload` exits before loading BPF programs, `init`
  reboots with `bpfloader-failed` or hangs on `bpf.progs_loaded=1` before
  `zygote-start`. The v1 package cannot reach Android on this kernel; no v2
  was built.

- **SELinux**: mapping 30.0 is in v1 and the policy compiles off-device with
  host `secilc` 3.12 using the Android 17 init arguments (rc 0). On-device
  ARM64 `secilc` and runtime denials under enforcing are still unproven.
- **APEX / linkerconfig**: VNDK 30 APEX is in `/system/apex` and the vendor
  sets `ro.vndk.version=30`; manifest, lists and linkerconfig paths are
  statically coherent. The embedded AOSP `com.android.vndk` key, AVB
  `SHA256_RSA4096` footer + hashtree and `minSdkVersion 36 ≤ 37` were verified
  statically (`reports/VERIF-BOOT-v1.md`); only the runtime ARM64 mount and
  SELinux access remain unproven. Preinstalled APEXes are verified with their
  embedded `apex_pubkey` (no `/system/etc/security/apex` needed).
- **`media.c2`**: no VINTF error; the framework `software` and vendor `sec_c2`
  fragments live in separate manifests and `libvintf` 17 does not call HAL
  presence checks.
- **VINTF**: v1 fails `verifyBuildAtBoot` on sepolicy 30.0 and vendor-ndk 30,
  giving a logcat error and the non-blocking “internal problem” dialog. This is
  cosmetic; `hw/vintf/fix-vintf-check.sh` is ready for the next version and is
  **not** in v1.
- **IMS / radio**: no complete Samsung IMS/radio stack is integrated; calls and
  VoLTE are not expected to work and mobile data is unproven.
- **RROs not compiled**: CarrierConfig and fingerprint overlay APKs are not
  compiled (`aapt2` unavailable), so IMS configuration and FOD are not applied.
- **Other untested areas**: display, touch, Wi-Fi, Bluetooth, sound, cameras,
  fingerprint and boot itself have never been tested on a phone; no boot or
  flash was done.

## Licence and disclaimer

Scripts and documentation: GPL-3.0-or-later. OnePlus, OPPO, Samsung, Google and
ArtisanROM files are proprietary and not relicensed. Unofficial project; flash
at your own risk. A bad flash can make the phone unusable.
