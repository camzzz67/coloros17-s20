# Download ColorOS 17 for the Galaxy S20 (x1s) — v2

This page records the published **v2** release (2026-12-17) and keeps the
unchanged **v1** archive fields. All values come from the measured
`ColorOS17-S20-v2.zip` and its streaming verification; the zip was never
flashed on a phone and no boot is claimed.

- Repository: <https://github.com/camzzz67/coloros17-s20>
- Release: **v2** (2026-12-17), tag `v2` on `main`
- Branding: **for x1s by tt:@flobrg59**
- Package: `ColorOS17-S20-v2.zip`, one file, **7,287,892,916 bytes** (6.79 GiB)

## 0. Single link (v2)

GoFile: <https://gofile.io/d/vTQKguxX>

The ROM is one zip, served by GoFile like the other `x1s` ports. The zip is
larger than 2 GiB and is not a GitHub release asset; the GitHub release `v2`
carries the notes, hashes and these fields. No split, no `.part00`, no
assembly step.

### v1 archive (unchanged)

- GoFile v1: <https://gofile.io/d/BjciSkyF>
- `ColorOS17-S20.zip`, 7,287,911,598 bytes (6.79 GiB)
- SHA-256: `e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495`
- MD5: `ad52dc8a633e540dd13da7a6574a806d`
- Release tag: `v1` on `main`

v1 is superseded by v2 for testing because v1's `netbpfload` stops on the
4.19 kernel. The v1 zip was not modified.

## Published release fields (v2)

- Link: single GoFile link in section 0 above
- Size: **7,287,892,916 bytes** (6.79 GiB)
- SHA-256: `c640ba7b347f1328837ec74c30f26d377997eb8f21ff1177a1775c5843bd1def`
- MD5: `e9223a1b14fc441c14c8004cee63d2d6`
- Date: 2026-12-17
- Tag: `v2` on `main`

Check the file size in bytes and both hashes before flashing. Stop on any
difference.

## What is in the zip (v2)

13 entries: four `META-INF/` directory entries and nine files. Every image is
stored with deflate; all entries streamed, CRC-32 checked and hashed.

| Entry | Role | Size (bytes) | SHA-256 |
|---|---|---:|---|
| `super.img` | Whole `super` partition image with its 13-partition liblp table | 9,382,658,048 | `a14ea625a7bb181f05ddc6081eebf1a144c848f2b5730b2bbd6a50ddfe25763b` |
| `boot.img` | ArtisanKRNL v5.0.0 kernel + ColorOS fstab injected (unchanged) | 44,994,560 | `95934d91d85ee8361b7fa3cf500c3a1e59dca95a32510e3c25704143e40e6115` |
| `dtbo.img` | ArtisanROM Aether 4.0.2 DTBO table (unchanged) | 1,115,448 | `7200573f6001679357dce0c96c23714826f84f354ef5f4cd00704db50eebceea` |
| `META-INF/com/google/android/update-binary` | Shell installer entry point | 8,901 | `87ce6223a2a8aa2cf8db0be235e076763e65524cc99adf36575bb8c9fa1cba24` |
| `META-INF/com/google/android/updater-script` | Edify metadata script (model check, backup, abort) | 2,821 | `63ee1ea3792989eeeb9c343d909e09cc91bcf59d25bd24e0949547edcc5e533e` |
| `install-logical.sh` | super route: checks, one write, read-back, backup | 17,126 | `53f3171e9b155e98847a1450704cb2b83a0c255b7399e8ec1bcbf83bf6f928cc` |
| `check-super.sh` | Pre-write super size and liblp table check (`EXPECTED=9382658048`) | 11,049 | `96db209b86198c63f89c2af8682e66d63455288fe3a923c5a5dfb1401c163717` |
| `images.sha256` | SHA-256 and size of `super.img`, `boot.img`, `dtbo.img` | 257 | `632a0a7d32b5725ab4c56d52911ccf6e9ad480d6c79542bd17c8cabdd0fee8eb` |
| `FLASH-INFO.txt` | `FORMAT=1`, `VERSION=v2`, sizes, 13 partition rows, warnings | 2,585 | `06c1b106983374b7a230310e39142a255375e7a09a31fed5fdd6f2724c78e23b` |

`FLASH-INFO.txt` header fields:

```text
FORMAT=1
VERSION=v2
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
| `system` | 906,612,736 | 2048 |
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

### What changed in v2

Only the `system` partition changed relative to v1; the other 12 partitions
in `super.img` are byte-identical. In `system`:

- added `/system/bin/netbpfload_wrap` (1,536 B, static AArch64, label
  `bpfloader_exec`, uid 0, gid 2000, mode 0755);
- added `/system/lib64/libuname510.so` (4,272 B, label `system_lib_file`,
  uid 0, gid 0, mode 0644; exports `uname@@LIBC` and reports release
  `5.10.199`);
- edited `/system/etc/init/netbpfload.rc` to start `netbpfload_compat`
  (wrapper) instead of `bpfloader`; the service keeps the APEX capabilities,
  groups, `/dev/kmsg` write, memlock rlimit, `oneshot` and
  `reboot_on_failure reboot,bpfloader-failed`.

Rebuilt `system.img`: 906,612,736 bytes, SHA-256
`22f503327b9ab7310ee14f1196a2fcaecc5a19262bdd20758c0333a06e579538`,
legacy EROFS (`feature_incompat=0`), EROFS guard OK, `fsck.erofs` OK,
label/owner/mode/cap/structure/size diffs 0. The signed tethering APEX is
untouched; SELinux policy CIL is byte-identical to v1 (`secilc` rc 0, SHA-256
`69ed969e64057eb1067524e3d06f6a0845448a25013cee9cfede92f6385e6e79`);
`boot.img` and `dtbo.img` are unchanged. Full proof and limits:
[`../reports/UNBLOCK-NETBPFLOAD.md`](../reports/UNBLOCK-NETBPFLOAD.md)
(French).

### boot, dtbo and base

- Base firmware: OnePlus 15 EU `CPH2747_17.0.1.203(EX01)`, ColorOS 17,
  Android 17, SDK 37; Samsung Galaxy S20 `x1s` vendor/odm
  (`G981BXXSNHYB1`), Android 11 vendor API 30.
- `boot.img`: ArtisanKRNL v5.0.0 kernel with the first-stage fstab injected
  (`hw/ref/fstab.exynos990.x1s-artisan`, fstab 3,128 bytes, SHA-256
  `845e429d…c538`), 44,994,560 bytes. Kernel banner:
  `4.19.325-cip119-st3-ArtisanKRNL-v5.0.0-stock+`.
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

The detailed install guides were written for v1 and remain valid for the
procedure: [`INSTALL.md`](INSTALL.md) (English),
[`INSTALL.fr.md`](INSTALL.fr.md) (French) and
[`INSTALL.es.md`](INSTALL.es.md) (Spanish). Replace the v1 filename and
hashes with the v2 fields above. Read
[`releases/RELEASE_NOTES.md`](../releases/RELEASE_NOTES.md) and
[`../reports/UNBLOCK-NETBPFLOAD.md`](../reports/UNBLOCK-NETBPFLOAD.md) first.
The port has never been flashed or booted.

1. On the PC, verify the size in bytes and both hashes:

   ```sh
   sha256sum ColorOS17-S20-v2.zip
   md5sum ColorOS17-S20-v2.zip
   ```

   Compare with the fields above and [`docs/ZIP.txt`](ZIP.txt). Stop on any
   difference.
2. Copy the zip to a microSD card (exFAT or ext4; FAT32 cannot hold
   6.79 GiB) or copy it back to `/sdcard` after Format Data;
   keep a second copy on the PC. Format Data erases internal storage,
   including any zip stored there.
3. Boot TWRP (`Volume Up` + `Power`).
4. `Wipe` > `Format Data`, type `yes`, confirm, wait for `Done`. This is
   mandatory before the first boot.
5. `Install` > `ColorOS17-S20-v2.zip`, swipe to confirm. The installer must
   accept `SM-G980F`/`SM-G981B`, save `boot` and `dtbo` to
   `/sdcard/ColorOS17-backup/`, pass `check-super.sh`, write and read back
   `super.img`, then write and read back `boot.img` and `dtbo.img`. Stop on
   any `REFUSED`/`ABORT` line and read `/tmp/recovery.log`; save the log
   before rebooting.
6. `Reboot` > `System`. Wait up to 15 minutes on the first boot. A
   non-blocking “There's an internal problem with your device” dialog is
   still expected in v2 because the cosmetic VINTF fix
   `hw/vintf/fix-vintf-check.sh` is not applied. If boot fails, follow
   [`FIRST-BOOT-CHECK.md`](FIRST-BOOT-CHECK.md) before reflashing, and save
   `/tmp/recovery.log`, pstore/last_kmsg, dmesg and logcat as described in
   [`../reports/UNBLOCK-NETBPFLOAD.md`](../reports/UNBLOCK-NETBPFLOAD.md)
   §6.3. Do not report any function as working before you see it work on the
   phone.

## Verify the package yourself

Streaming verification (reads the zip without extracting the images):

```sh
tools/verify/verify-zip.sh --streaming --version v2 ColorOS17-S20-v2.zip
```

Expected verdict: **PARTIAL, exit code 3**; EROFS trees inside the partitions
are not checked in streaming mode. Report:
[`reports/VERIFY-v2.md`](../reports/VERIFY-v2.md). White-box installer bench:

```sh
tools/verify/test-installer.sh ColorOS17-S20-v2.zip
```

Expected: **41 passed, 0 failed**.

## Documentation languages

The main repository documentation is in **English** (`README.md`,
`docs/STATE.md`, `reports/VERIFY-v2.md`, `releases/*`, this page). The new
v2 audit [`reports/UNBLOCK-NETBPFLOAD.md`](../reports/UNBLOCK-NETBPFLOAD.md)
is in French. `docs/ROUTE.md`, the install guides and
`docs/FIRST-BOOT-CHECK.md` were written for v1; the procedure is unchanged
for v2, with the v2 filename and hashes above.

## Honest boot probability and known risks

**Probability of booting: ≈10–15 % (≈12 %)** (estimate, not a measurement).
v2 lifts the deterministic v1 `netbpfload` kernel-version stop, but the full
boot remains unproven. The main points:

- **`netbpfload` bypass (v2)**: the wrapper runs the real signed ColorOS 17
  `netbpfload` with `LD_PRELOAD` reporting `release = 5.10.199`; SELinux
  policy is unchanged and the chain stays in the `bpfloader` domain. The
  mainline objects use maps/helpers/prog types present in the Artisan
  `bpf111` 4.19 backport and have no CO-RE relocations. **Residual risk**:
  all five mainline objects (`offload.o`, `test.o`, `clatd.o`,
  `dscpPolicy.o`, `netd.o`) are mandatory; any verifier/BTF/libbpf failure
  returns 38, logs `CRITICAL FAILURE LOADING BPF PROGRAMS` and triggers
  `reboot_on_failure`.
- **TEEGRIS**: vendor Samsung `on post-fs` waits for `vendor.tzdaemon Ready`
  and `vendor.tzts_daemon Ready`; binaries and `/vendor/tee` are present,
  but runtime startup is unproven. A wait failure can delay or block boot.
- **FBE / Keymaster / `init_user0`**: Keymaster 4.0 HIDL and `keystore2`
  compatibility are present and the fstab has no `fileencryption=` /
  `metadata_encryption=`; the real `keystore2`/Keymaster/`init_user0`/`/data`
  CE-DE path is untested.
- **Missing ColorOS 17 AIDL HALs in Samsung vendor**: `audio.core`,
  `composer3`, `allocator`, `camera.provider`, `sensors`, `keymint`,
  `health`/`power`. VINTF HAL checks are disabled by the empty matrix in v2,
  so this is not a pre-zygote stop, but display/audio/camera/sensors runtime
  is exposed.
- **SELinux / APEX / linkerconfig**: mapping 30.0 is in v2 and host `secilc`
  3.12 compiles the policy (rc 0); the VNDK 30 APEX is statically mountable
  (AOSP `com.android.vndk` key, AVB footer + hashtree, manifest v1,
  `minSdkVersion 36 ≤ 37`). On-device ARM64 `secilc`, runtime SELinux denials
  and APEX mounts remain unproven.
- **VINTF cosmetic failure**: v2 does **not** include
  `hw/vintf/fix-vintf-check.sh`. `verifyBuildAtBoot` errors on sepolicy 30.0
  and vendor-ndk 30 can still produce the logcat error and non-blocking
  “internal problem” dialog.
- **IMS / radio / RROs**: no complete Samsung IMS/radio stack is integrated;
  calls, VoLTE and mobile data are not expected to work and data is unproven;
  CarrierConfig and fingerprint overlay APKs are not compiled (`aapt2`
  unavailable), so FOD is not applied.
- **Other untested areas**: display, touch, Wi-Fi, Bluetooth, sound, cameras,
  fingerprint and boot itself have never been tested on a phone; no boot or
  flash was done.

## Licence and disclaimer

Scripts and documentation: GPL-3.0-or-later. OnePlus, OPPO, Samsung, Google and
ArtisanROM files are proprietary and not relicensed. Unofficial project; flash
at your own risk. A bad flash can make the phone unusable.
