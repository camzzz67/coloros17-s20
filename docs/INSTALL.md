# Install ColorOS 17 for Galaxy S20 (x1s) — v1

**English** | [Français](INSTALL.fr.md) | [Español](INSTALL.es.md)

This guide prepares a TWRP install of the published **v1** package
`ColorOS17-S20.zip`. **v1 has never been flashed or booted on a phone.** The
honest boot probability is about **0–2 %** (effectively none: Android 17
`netbpfload` needs kernel 5.4/5.10, v1 boots 4.19.325); see [`ROUTE.md`](ROUTE.md)
and [`../reports/VERIF-BOOT-v1.md`](../reports/VERIF-BOOT-v1.md).
Read [`DOWNLOAD.md`](DOWNLOAD.md) and [`../releases/RELEASE_NOTES.md`](../releases/RELEASE_NOTES.md)
before you start. Flash at your own risk: a bad flash can make the phone
unusable.

## 1. Package to download

| Field | Value |
|---|---|
| File | `ColorOS17-S20.zip` (one file, not split) |
| Link | <https://gofile.io/d/BjciSkyF> |
| Size | **7,287,911,598 bytes** (6.79 GiB) |
| SHA-256 | `e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495` |
| MD5 | `ad52dc8a633e540dd13da7a6574a806d` |
| Target | Samsung Galaxy S20 `x1s`: **SM-G981B** or **SM-G980F** (Exynos 990) |

Do not use this package on another model (S20+ `y2s`, S20 Ultra `z3s`,
Snapdragon S20, or any other phone).

## 2. Prerequisites

- **Phone**: Galaxy S20 SM-G981B or SM-G980F. Check *Settings > About phone >
  Model* before you start.
- **Bootloader unlocked** and **TWRP Artisan 3.7.1** installed on the phone.
- **Battery above 50 %** and the phone plugged into a charger during the
  install.
- **PC with a USB cable** (for file copy, checksums and logs), plus a **microSD
  card or USB OTG drive** with at least 8 GB free. Use **exFAT** or **ext4** on
  the card: **FAT32 cannot hold this 6.79 GiB zip**.
- **The zip on the phone**: root of internal storage (`/sdcard/ColorOS17-S20.zip`)
  or root of the microSD card (`/external_sd/ColorOS17-S20.zip`). Keep a second
  copy on the PC.
- **Important**: *Format Data* erases internal storage, including any zip and
  TWRP backup stored in `/sdcard`. Put the zip on a microSD card, or copy it
  back to `/sdcard` after *Format Data* and before the install.
- **Known-good firmware** for your model (Samsung Android 11 Odin package) or a
  known-working previous ROM such as `originos7-s20` v10, in case you need to
  roll back. The repository does not host those files.
- **Free space on the phone**: the installer streams `super.img`
  (9,382,658,048 bytes) into the 9,437,184,000-byte `super` partition; it does
  not unpack it on `/sdcard`. Keep at least 1 GB free on `/sdcard` for the
  backup and logs.

## 3. Verify the zip before flashing

Stop on **any** difference in size or hash. Do not flash a file that fails a
check.

On Linux or macOS:

```sh
wc -c ColorOS17-S20.zip
sha256sum ColorOS17-S20.zip
md5sum ColorOS17-S20.zip
```

On Windows PowerShell:

```powershell
(Get-Item .\ColorOS17-S20.zip).Length
Get-FileHash .\ColorOS17-S20.zip -Algorithm SHA256
Get-FileHash .\ColorOS17-S20.zip -Algorithm MD5
```

On the phone in **TWRP Terminal** (if the zip is on `/sdcard` or
`/external_sd`):

```sh
sha256sum /sdcard/ColorOS17-S20.zip
md5sum /sdcard/ColorOS17-S20.zip
```

Expected:

```text
7,287,911,598 bytes
e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495  ColorOS17-S20.zip
ad52dc8a633e540dd13da7a6574a806d  ColorOS17-S20.zip
```

If `sha256sum` or `md5sum` is not available in your TWRP build, check the zip
on the PC and copy it again after a mismatch. A truncated download is the most
common cause of a failed install.

## 4. What the installer does and does not write

The zip contains a shell installer (`META-INF/com/google/android/update-binary`)
that TWRP runs directly. It does this, in order:

1. Checks the model (`SM-G980F` or `SM-G981B`, device `x1s`). A wrong model
   stops with **E3004** before any write.
2. Locates the zip and reads `FLASH-INFO.txt` and the zip table of contents.
3. Backs up **`boot`** and **`dtbo`** to **`/sdcard/ColorOS17-backup/`**
   (`boot.img`, `dtbo.img`). If `/sdcard` is not mounted, it falls back to
   `/tmp/ColorOS17-backup/`, which is RAM and **is lost on reboot**.
4. Runs `check-super.sh`: checks the real `super` partition size
   (9,437,184,000 bytes), the `super.img` size in the zip (9,382,658,048
   bytes), the version fields and the liblp table of `super.img` (13 logical
   partitions in `group_basic`). Nothing is written if a check fails.
5. Writes `super.img` in one pass to `/dev/block/by-name/super`, then reads
   back the first 9,382,658,048 bytes and compares the SHA-256 with
   `images.sha256`.
6. Writes `boot.img` and `dtbo.img`, then reads both back and compares their
   SHA-256.
7. Logs every step to **`/tmp/recovery.log`** and on the TWRP screen.

The zip writes **only `super`, `boot` and `dtbo`**. It does **not** write
`vbmeta`, `metadata`, `userdata`, `bootloader`, `recovery`, `modem`, `misc`,
`persist`, `EFS`, `param` or any other partition. It does not install a
bootloader, recovery or Magisk.

## 5. Backups: what is saved and what is not

### Saved by the installer

- `/sdcard/ColorOS17-backup/boot.img` — your current boot image.
- `/sdcard/ColorOS17-backup/dtbo.img` — your current DTBO table.

The log prints the size and SHA-256 of each file. Keep a copy of this folder
on the microSD card or PC before you reboot. If the log says
`backup folder: /tmp/ColorOS17-backup`, the backup is temporary: copy it to
`/sdcard` or pull it with adb **before rebooting**.

### TWRP backup and restore coverage

- A **TWRP Nandroid backup** covers only the partitions you select and that
  TWRP can read (typically `Boot`, `Dtbo`, `Data` if decryption works, and
  logical system/vendor/product/odm only if your TWRP build supports them). It
  does **not** replace a stock firmware package.
- A TWRP restore of `boot` and `dtbo` **does not restore `super`**. This zip
  overwrites `super` and its 13-partition liblp table. Restoring only
  `boot`+`dtbo` leaves the ColorOS `super` in place; the phone will not return
  to Samsung stock.
- The installer makes **no backup of `super`, `userdata`, `metadata`,
  `vbmeta`, `modem`, `EFS`, `persist`, `bootloader` or `recovery`**.
- **Before flashing**, copy your photos and personal files to the PC. Back up
  anything important from `/sdcard` and from apps while the old system still
  boots, or make a TWRP backup you have tested.

## 6. Format Data is mandatory before the first boot

Old Android/Samsung data cannot be reused by ColorOS 17: the file system,
encryption keys and `metadata` belong to the old system. Without a clean
`/data`, the phone can loop on encryption errors, fail to mount `/data`, or
stop before the setup wizard.

In TWRP: **Wipe > Format Data > type `yes` > confirm**. Wait for `Done`.

**What Format Data erases:**

- all of `/data`, including **internal storage `/sdcard`**: photos, downloads,
  WhatsApp/Telegram files, app data, lock screen/PIN/fingerprints;
- TWRP backups, logs and the zip if they are stored in internal storage.

**What it does not erase:** the microSD card, SIM card, `boot`, `dtbo` and
`super` partitions, and your TWRP installation.

**Order matters:**

1. Keep the zip and important files on the **microSD** or PC.
2. **Format Data first.**
3. Then install the zip. The installer's backup
   `/sdcard/ColorOS17-backup/` is created **after** Format Data, so it
   survives. If you Format Data *after* installing, you erase that backup.

If the zip is only in internal storage, copy it to the PC first, Format Data,
then copy it back to `/sdcard` (TWRP MTP or `adb push ColorOS17-S20.zip /sdcard/`)
before installing. If TWRP shows `Failed to mount '/data'` before formatting,
that is expected with old encrypted data; Format Data fixes it.

## 7. Step-by-step install in TWRP

1. Copy the verified zip to the microSD card (recommended) or to `/sdcard`
   after Format Data. Keep the PC copy.
2. Boot into TWRP: power the phone off, then hold **Volume Up + Power** until
   TWRP appears. If Android starts instead, power off and retry.
3. Optional: in TWRP **Terminal**, verify the zip with `sha256sum` and `md5sum`
   (section 3).
4. **Wipe > Format Data**, type `yes`, confirm, wait for `Done`.
5. **Install > select `ColorOS17-S20.zip` > swipe to confirm.**
6. Watch the output. A successful install shows, in order:
   - the model (`SM-G980F` or `SM-G981B`, device `x1s`);
   - `FLASH-INFO: format 1 version v1, super partition 9437184000 bytes,
     super.img 9382658048 bytes`;
   - `backup of boot and dtbo to /sdcard/ColorOS17-backup` and
     `backup done`;
   - `super size check: ok ...`;
   - `super written and read back`, `read back ok: super`;
   - `read back ok: boot` and `read back ok: dtbo`;
   - `done: super, boot and dtbo are written and read back`.

   If you see **`ABORT`**, **`REFUSED`** or **`E1002`/`E1100`**, stop. Do not
   reboot. Read `/tmp/recovery.log` and section 9 below.
7. **Save the log before leaving TWRP.** In TWRP Terminal:

   ```sh
   mkdir -p /sdcard/ColorOS17-backup
   cp /tmp/recovery.log /sdcard/ColorOS17-backup/recovery.log
   cp -r /sdcard/ColorOS17-backup /external_sd/ 2>/dev/null || true
   ```

   Or from the PC: `adb pull /tmp/recovery.log` and
   `adb pull /sdcard/ColorOS17-backup`. `/tmp` is RAM: the log is lost after
   reboot.
8. If TWRP asks to install the TWRP app or root, **decline**; this zip does not
   install or need them.
9. **Reboot > System.**

## 8. First boot

Wait **up to 15 minutes** on the first boot. The phone can vibrate, show the
boot logo or a black screen, warm up, and restart by itself one or two times.
Do not press buttons or remove the battery during this time. Keep the phone on
the charger.

Expected on v1: after Android starts, a non-blocking dialog may say
**“There's an internal problem with your device. Contact your manufacturer for
details.”** This is the cosmetic VINTF check message described in
[`ROUTE.md`](ROUTE.md). Tap OK and continue. It is fixed for the next version,
not in v1.

If nothing changes after 15–20 minutes, or the phone loops on the logo, go to
[`FIRST-BOOT-CHECK.md`](FIRST-BOOT-CHECK.md) and collect the logs before
flashing again.

## 9. Errors and what they mean

Read **`/tmp/recovery.log`** first. It is cleared at the start of every install
and lost on reboot; copy it to `/sdcard/ColorOS17-backup/recovery.log` or pull
it with adb before rebooting. **Never format data or wipe internal storage
after the install if you want to keep the backup and the log.**

| Message / code | Meaning | Fix |
|---|---|---|
| **E3004** | Wrong phone model (`ro.boot.em.model` is not `SM-G980F`/`SM-G981B` and device is not `x1s`). Nothing was written. | Use only a Galaxy S20 SM-G981B or SM-G980F. Do not edit the zip. |
| **E3003** | No readable zip with `super.img` found (`ZIPFILE` unset/unreadable). | Put the zip on `/sdcard` or `/external_sd`; select it via TWRP **Install**; check that the storage is mounted. USB OTG is not in the fallback scan. |
| **check-super code 10** | `super` partition is too small for the 9,382,658,048-byte image (log: `TOO SMALL`). | Wrong phone/variant or changed partition table. Restore stock firmware with Odin. |
| **check-super code 11** | No `/dev/block/by-name/super` (log: `no /dev/block/by-name/super on this phone`). | Not an `x1s`, or broken partition table. Stop; restore stock firmware. |
| **check-super code 12** | Cannot read the size of the `super` partition. | Retry in TWRP; if it repeats, restore stock firmware. |
| **check-super code 13** | `FLASH-INFO.txt` absent, empty, invalid or unsupported format, or zip unreadable. | The zip is corrupt, truncated or the wrong file. Check size and SHA-256/MD5 and re-download. |
| **check-super code 14** | Size mismatch: real `super` is not 9,437,184,000 bytes, or `super.img` size differs from `FLASH-INFO.txt` (log: `FLASH-INFO SUPER_PARTITION is ...`, `the real super partition is ...`, `super.img in the zip is ...`). | Re-download the correct v1 zip; check the phone model. If the real partition differs, restore stock firmware. |
| **check-super code 15** | The liblp table of `super.img` cannot be read or does not match `FLASH-INFO.txt` (group, 13 names or sizes). | Corrupt/truncated `super.img` or wrong image. Re-download and verify the hash; do not flash other images. |
| **E1002** + **REFUSED code 3** | `check-super.sh` refused the zip before any write. The log contains the check-super reason and code 10–15 above. | Read the log, fix the cause, retry. Nothing was written. |
| **liblp failure / install-logical code 49** | liblp table unreadable or does not match `FLASH-INFO.txt`. Nothing written. | Same as check-super 15: corrupt zip or wrong image; re-download. |
| **install-logical code 48** | FLASH-INFO sizes differ from the real `super` or the zip entry. | Verify the real `super` size (9,437,184,000) and the v1 zip; re-download if needed. |
| **install-logical code 47** | `FLASH-INFO.txt` invalid/incomplete. | Corrupt zip; re-download v1. |
| **install-logical code 42** | No `super` block device on this phone. | Wrong phone or broken partition table; use stock firmware. |
| **install-logical code 43** | Cannot read `super` size. | Retry TWRP / restore stock. |
| **install-logical code 44** | `super.img` is bigger than the `super` partition. | Wrong device/table; stop and restore stock firmware. |
| **install-logical code 45** | Writing `super.img` failed (I/O error, cable/power loss, bad eMMC). | Retry once with the phone charged and untouched; check the log. |
| **install-logical code 46** | Read-back SHA-256 of `super` differs after writing. | Flash failed or storage problem. Do not reboot to ColorOS; restore stock firmware/previous ROM. |
| **E5001 / E5002 / code 39** | Backup of `boot` or `dtbo` failed. Nothing was written. | Check `/sdcard` or `/tmp` space and mount; retry. |
| **E1001 / code 36 / 37** | `boot.img` or `dtbo.img` missing (E1001), write failed (36), or read-back hash differs (37). | Re-download/verify zip; retry. If 37 repeats, restore boot/dtbo backup and stock firmware. |
| **E1004** | `FLASH-INFO.txt` or an entry is missing/inconsistent; nothing written. | Corrupt zip; verify size and hash. |
| **Zip corrupted** | Hash mismatch on PC/TWRP, unzip CRC error, E3003/E1004/check-super 13. | Delete the file, re-download from the GoFile link, check size and both hashes, copy again. |
| **Mount failure in TWRP** | `Failed to mount '/data'` before Format Data is normal with old encryption. `Failed to mount '/sdcard'` or external SD means the backup falls back to `/tmp/ColorOS17-backup` (lost on reboot) and the zip may be missing (E3003). TWRP may warn it cannot mount `system`/`vendor`: the installer writes raw block devices and does not need them mounted. | Format Data; keep zip/backup on a mounted microSD or copy `/tmp/ColorOS17-backup` out before reboot. Do not rely on TWRP's "Mount system" button. |
| **Phone boots to old ROM / error after reboot** | Install may have stopped before writing; check `/tmp/recovery.log`. | Collect logs; follow rollback section 10. |

## 10. Roll back

Restoring only `boot` and `dtbo` is **not enough** to undo the flash, because
`super` was overwritten.

Option A — restore your backup and a known `super`:

1. In TWRP, restore your `boot` and `dtbo` backup from
   `/sdcard/ColorOS17-backup/`:
   - Terminal example:
     `dd if=/sdcard/ColorOS17-backup/boot.img of=/dev/block/by-name/boot bs=1M`
     `dd if=/sdcard/ColorOS17-backup/dtbo.img of=/dev/block/by-name/dtbo bs=1M`
   - Or **Install Image** > select `boot.img` > **Boot**, then select
     `dtbo.img` > **Dtbo**.
2. Restore the old `super`: flash the full Samsung stock firmware for your
   exact model with Odin, or restore a `super.img` you backed up yourself, or
   flash a known-working previous ROM such as **`originos7-s20` v10** in TWRP.
3. **Format Data** after changing ROM, then reboot.

Option B — full stock restore: flash the Samsung Android 11 firmware for
SM-G981B or SM-G980F with Odin; this restores the stock `super`, `boot`,
`dtbo` and other partitions. It erases your data. Use only the firmware for
your exact model. After a stock ODIN flash, TWRP may need to be reinstalled.

What a TWRP restore covers and does not cover: a TWRP backup restores only the
partitions that were selected and saved (for example `Boot`, `Dtbo`, `Data`,
or logical partitions if TWRP supported them). It does **not** restore the
old `super` table, `metadata`, `vbmeta`, `modem`, `EFS`, `persist` or
`bootloader` unless they were explicitly backed up and writable. The installer
backup (`ColorOS17-backup`) contains **only `boot.img` and `dtbo.img`**.

## 11. What is in v1 and what is not

Already in **v1**:

- `/system/apex/com.android.vndk.v30.apex` (VNDK 30 APEX) and Samsung vendor
  `ro.vndk.version=30`;
- SELinux mapping **30.0** in `/system/etc/selinux/mapping/30.0.cil` and
  `30.0.compat.cil`; the policy compiles off-device with the Android 17 init
  arguments (static check only, see [`ROUTE.md`](ROUTE.md));
- empty VINTF matrix `level="4"` in `/system/etc/vintf/compatibility_matrix.4.xml`;
- branding **for x1s by tt:@flobrg59** in `system/build.prop`
  (`ro.build.display.id` and `ro.build.display.id.show`).

**Not** in **v1**:

- the cosmetic VINTF fix `hw/vintf/fix-vintf-check.sh` (it adds
  `<sepolicy-version>30.0</sepolicy-version>` and `<vendor-ndk>30</vendor-ndk>`).
  v1 logs a VINTF error and shows the non-blocking “internal problem” dialog.
  The fix will be included in the next version; it is not a boot blocker.

## 12. After the first boot

If Android starts, use [`FIRST-BOOT-CHECK.md`](FIRST-BOOT-CHECK.md) for the
checks to run: About phone branding, camera, fingerprint, network/calls and
FOD. Do not report a function as working until you see it work on the phone.
Do not publish your IMEI, serial number or personal screenshots.

## Links

- [Download and package fields](DOWNLOAD.md)
- [First-boot checks and logs](FIRST-BOOT-CHECK.md)
- [Status: proven / not proven, boot probability](ROUTE.md)
- [Project state](STATE.md)
- [Release notes v1](../releases/RELEASE_NOTES.md)
- [Français](INSTALL.fr.md) · [Español](INSTALL.es.md)
