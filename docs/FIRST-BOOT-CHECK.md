# First-boot checks and log collection — ColorOS 17 v1 (S20 `x1s`)

This checklist is for Matt's TWRP test of `ColorOS17-S20.zip` v1. Use it if
the phone does not start, starts halfway, or starts but something is wrong.
**v1 has never been booted on a phone**; see [`ROUTE.md`](ROUTE.md).

**Known hard blocker in v1 (boot-flow audit, 2026-12-17):** Android 17
`netbpfload` requires kernel ≥ 5.4 (25Q2) and ≥ 5.10 (25Q4), but the v1 boot
kernel is 4.19.325. The expected result is a reboot with
`bpfloader-failed` or a hang on `wait_for_prop bpf.progs_loaded 1` before
`zygote-start`; Android should not start. Probability is **≈0 % (0–2 %)**.
See [`../reports/VERIF-BOOT-v1.md`](../reports/VERIF-BOOT-v1.md). The v1 test
is only useful to confirm the failure and collect logs. When adb/log is
available, check:

```sh
adb shell getprop ro.build.version.sdk_full
adb shell getprop init.svc.bpfloader
adb shell getprop init.svc.zygote
adb logcat -b all -d | grep -E 'NetBpfLoad|requires kernel 5\.(4|10)|bpfloader|bpf.progs_loaded'
```

In TWRP without adb, look for `bpfloader-failed` or `NetBpfLoad` in pstore,
`last_kmsg`, `dmesg` and `/tmp/recovery.log` (sections 0–2 below).

## 0. Before anything: save the logs

`/tmp` is RAM and `/sys/fs/pstore` and last_kmsg can be overwritten on the next
boot. In **TWRP Terminal**, before any wipe, Format Data or reboot:

```sh
mkdir -p /sdcard/ColorOS17-backup
cp /tmp/recovery.log /sdcard/ColorOS17-backup/recovery.log 2>/dev/null
cp /sys/fs/pstore/console-ramoops-0 /sdcard/ColorOS17-backup/ 2>/dev/null
cp /sys/fs/pstore/pmsg-ramoops-0 /sdcard/ColorOS17-backup/ 2>/dev/null
cp /proc/last_kmsg /sdcard/ColorOS17-backup/ 2>/dev/null
dmesg > /sdcard/ColorOS17-backup/dmesg-twrp.txt 2>/dev/null
ls -l /sdcard/ColorOS17-backup > /sdcard/ColorOS17-backup/listing.txt
sync
```

Or from the PC when adb works:

```sh
adb pull /tmp/recovery.log
adb pull /sdcard/ColorOS17-backup
```

**Do not Format Data or wipe `/sdcard` after the test** until you have copied
`/sdcard/ColorOS17-backup` (which also holds `boot.img`, `dtbo.img` and
`recovery.log`). Keep the folder and send it for analysis: make a zip with
`zip -r ColorOS17-v1-logs.zip ColorOS17-backup` and share it with the
repository maintainer. Remove personal data (photos, account names, IMEI,
serial) from screenshots or logs before publishing.

## 1. Triage: TWRP or Android?

- **Phone stays in TWRP or returns to TWRP**: the install probably stopped or
  `boot`/`dtbo` do not start. Save `/tmp/recovery.log` and jump to sections 2
  and 4.
- **Phone boots to Samsung stock**: the installer likely stopped before
  writing `boot`/`dtbo`; check `/tmp/recovery.log` and `check-super` errors in
  [`INSTALL.md`](INSTALL.md) section 9.
- **Phone loops on the Galaxy logo, black screen or vibrates repeatedly**:
  bootloader starts at least. Go to TWRP and collect sections 2–4; if adb is
  available during boot, collect section 5.
- **Android starts, setup or home screen visible**: do section 5 (logcat,
  services, VINTF) and section 6 (works / does not work), then section 8.

## 2. Kernel and low-level logs (from TWRP or adb)

### 2.1 Last kernel messages (pstore / ramoops)

```sh
ls -l /sys/fs/pstore
cat /sys/fs/pstore/console-ramoops-0
cat /sys/fs/pstore/pmsg-ramoops-0
```

If the files exist, copy them with the commands in section 0 (they are the
previous kernel's log). **Significance**: pstore keeps the last kernel
messages across a reset. A panic, a watchdog reset or an early kernel oops is
at the end of `console-ramoops-0`. `No such file or directory` means pstore is
empty (normal after a clean reboot, or pstore not enabled by this kernel): this
is not a failure by itself. `pmsg-ramoops-0` holds user-space messages sent
before the reset.

### 2.2 `/proc/last_kmsg`

```sh
cat /proc/last_kmsg
```

**Significance**: older Samsung kernels expose the previous boot's `dmesg`
there. If both `/proc/last_kmsg` and `/sys/fs/pstore` are absent, the kernel
may simply not keep a last-boot log. Record the result and continue.

### 2.3 `dmesg`

In TWRP:

```sh
dmesg | tail -n 200
dmesg > /sdcard/ColorOS17-backup/dmesg-twrp.txt
```

During Android boot (adb):

```sh
adb shell dmesg | tail -n 200
adb shell dmesg > dmesg-android.txt
```

**Significance**: `dmesg` in TWRP is the **TWRP** kernel log, not the booted
ColorOS log. Use it to check storage, mount and partition errors during the
install (`super`, `boot`, `dtbo`, I/O errors). To see the failed ColorOS boot,
use pstore/last_kmsg, `/tmp/recovery.log` and, if adb works, logcat.

### 2.4 `/tmp/recovery.log`

```sh
cat /tmp/recovery.log
cat /sdcard/ColorOS17-backup/recovery.log
```

**Significance**: this is the installer log. Look for `E3004`, `E3003`,
`REFUSED`, `E1002`, `E1100`, `E5001`, `E5002`, `check-super` codes 10–15,
`install-logical` codes 42–49 and `done: super, boot and dtbo are written and
read back`. If the line `done: super, boot and dtbo are written and read back`
is absent, the three partitions were not all written. The file is cleared at
the start of each install and `/tmp` is lost on reboot, so only the copy in
`/sdcard/ColorOS17-backup/recovery.log` survives.

## 3. Partition state (from TWRP, optional)

```sh
ls -l /dev/block/by-name/super /dev/block/by-name/boot /dev/block/by-name/dtbo
sha256sum /dev/block/by-name/boot /dev/block/by-name/dtbo
```

Expected from v1 fields:

- `super`: 9,437,184,000 bytes; its first 9,382,658,048 bytes must hash to
  `5def862dd71479d667587dae96db4da81d2a0e3e24e14b34cfb49e4e8f3b6c13`.
- `boot`: 44,994,560 bytes, SHA-256
  `95934d91d85ee8361b7fa3cf500c3a1e59dca95a32510e3c25704143e40e6115`.
- `dtbo`: 1,115,448 bytes, SHA-256
  `7200573f6001679357dce0c96c23714826f84f354ef5f4cd00704db50eebceea`.

Hashing `super` reads 9.38 GB and takes several minutes; skip it unless you
suspect a bad write. A shorter check:

```sh
blockdev --getsize64 /dev/block/by-name/super
blockdev --getsize64 /dev/block/by-name/boot
blockdev --getsize64 /dev/block/by-name/dtbo
```

**Significance**: sizes confirm the installer wrote the expected images. A
hash mismatch on `boot` or `dtbo` means that partition is corrupt even if the
installer printed `read back ok`.

## 4. If Android does not reach adb

Collect pstore, last_kmsg, `recovery.log` and the TWRP `dmesg` (section 2),
plus a photo or description of what the screen shows (Samsung logo, black,
vibration pattern, recovery). In TWRP, check that `system`, `vendor`, `odm`,
`product` still mount only to see whether the partitions are readable; do not
change anything:

```sh
mkdir -p /mnt/check
mount -o ro /dev/block/mapper/system /mnt/check 2>&1
blkid /dev/block/by-name/super
ls -l /dev/block/mapper/ 2>&1
```

**Significance**: missing `system`/`vendor` mapper nodes after a successful
write point to a `super`/liblp problem; mount errors on logical partitions
are useful in the report. Unmount with `umount /mnt/check` before rebooting.

## 5. If adb reaches Android (`adb devices` shows the phone)

Collect immediately; logs can rotate. If `adb` is unauthorized, confirm the RSA
prompt on the phone; if no prompt appears, adb is up but the framework is not.

```sh
adb devices
adb shell getprop ro.build.version.release
adb shell getprop ro.build.display.id
adb shell getprop ro.build.display.id.show
adb logcat -b all -d > logcat-all.txt
adb shell dmesg > dmesg-android.txt
adb shell ls -l /sys/fs/pstore
```

### 5.1 SELinux, secilc and APEX VNDK 30

```sh
adb shell getenforce
adb shell getprop ro.vndk.version
adb shell ls -l /apex/com.android.vndk.v30 2>&1
adb shell ls -l /apex/com.android.vndk.v30/lib64 2>&1
adb shell cmd apex list 2>&1 | head -n 60
adb shell ls -l /system/etc/selinux/mapping/30.0.cil /system/etc/selinux/mapping/30.0.compat.cil 2>&1
adb shell ps -A | grep -E 'secilc|apexd|linkerconfig' 
```

**Significance**:

- `Enforcing` is the expected mode. `Permissive` means someone changed it for
  debugging.
- `ro.vndk.version` must be `30`.
- `/apex/com.android.vndk.v30` must be a mounted directory with `lib64`; if it
  is missing or empty, the VNDK APEX did not mount and vendor 30 libraries are
  unavailable to the framework. Check `logcat-all.txt` for `apexd` errors
  (signature, AVB footer, manifest).
- The 30.0 mapping files must exist. A `secilc` error in logcat means `init`
  could not rebuild the policy from `/system/etc/selinux` and the ODM
  precompiled policy; the phone would stop before the framework.

### 5.2 `/data`, encryption, keymaster and keystore2

```sh
adb shell df -h /data
adb shell ls -ld /data /data/misc /data/misc/keystore /data/misc/user 2>&1
adb shell getprop init.svc.vold
adb shell getprop init.svc.keymaster-4-0 2>&1
adb shell getprop init.svc.keystore2
adb shell ps -A | grep -E 'vold|keymaster|keystore2'
adb shell service list | grep -E 'android.security|keystore|keymaster' 
```

**Significance**: `/data` must be mounted (ext4/f2fs) with free space. Vold,
keymaster and keystore2 should show `running` or appear in `ps`. The framework
cannot finish booting without keystore2 (`sys.boot_completed` stays empty).
Look in logcat for `keystore2`, `keymint`, `keymaster`, `vold` and `fscrypt`
errors; a KeyMint/Keymaster 4.0 mismatch between Android 17 framework and the
Samsung vendor HAL blocks encryption and the setup wizard.

### 5.3 SurfaceFlinger, zygote, system_server and boot completion

```sh
adb shell getprop init.svc.surfaceflinger
adb shell getprop init.svc.zygote
adb shell getprop init.svc.zygote_secondary
adb shell getprop init.svc.bootanim
adb shell pidof surfaceflinger
adb shell ps -A | grep -E 'zygote|system_server|surfaceflinger'
adb shell getprop sys.boot_completed
adb shell getprop dev.bootcomplete
adb shell getprop sys.bootstat.first_boot_completed
```

**Significance**:

- `surfaceflinger=stopped` or missing means the display stack did not start:
  check logcat for graphics allocator/mapper (gralloc) and composer errors; a
  black screen with adb up usually means SurfaceFlinger crashed.
- `zygote` must be `running`; `zygote_secondary` is optional.
- `system_server` absent from `ps` means the Java framework crashed or never
  started (for example keystore2 or SELinux denial). Read the first
  `AndroidRuntime` and `FATAL EXCEPTION IN SYSTEM PROCESS` blocks in logcat.
- `sys.boot_completed=1` means the framework finished booting. If it stays
  empty for more than 5 minutes after `system_server` appears, the boot is
  stuck halfway.

### 5.4 Notable `avc: denied` messages

```sh
adb shell dmesg | grep -E 'avc: *denied' | tail -n 100
adb logcat -b all -d | grep -E 'avc: *denied' > avc-denied.txt
```

**Significance**: a few denials on a new vendor/framework pair can be
harmless, but denials involving `surfaceflinger`, `zygote`, `system_server`,
`keystore2`, `vold`, `vendor_init`, `init` or `hal_*` on `/data`,
`/system/etc/selinux`, `/vendor` or binder devices can stop boot. Send the
exact lines; do not set `permissive` for normal testing, report first.

### 5.5 VINTF

```sh
adb logcat -b all -d | grep -iE 'vintf|verifyBuildAtBoot|Vendor interface|compatibility matrix' > vintf-log.txt
adb shell ls -l /system/bin/checkvintf /system/bin/vintf 2>&1
adb shell getprop ro.vintf.matrix 2>&1
```

**Significance**: v1 is expected to log `verifyBuildAtBoot` errors:
`Sepolicy version 30.0 doesn't satisify the requirements.` and `Vndk version
30 is not supported. Supported versions in framework manifest are: []`, plus
`E Build: Vendor interface is incompatible, error=1` and the non-blocking
“There's an internal problem with your device” dialog. This is cosmetic and
fixed next version (`hw/vintf/fix-vintf-check.sh` is not in v1). Put those
exact lines in the report. `/system/bin/checkvintf` is absent in ColorOS 17;
only `/system/bin/vintf` exists. Any **other** VINTF error (HAL manifest
mismatch) is new information.

## 6. If Android starts: what to check

For each item write **works / does not work / not tested** and attach a log or
screenshot with personal data removed. Do not mark an item as working before
you see it work.

1. **About phone / branding**: *Settings > About phone* (or the ColorOS
   equivalent). The build name must show **`for x1s by tt:@flobrg59`**
   (`ro.build.display.id` and `ro.build.display.id.show`). Check with adb:

   ```sh
   adb shell getprop ro.build.display.id
   adb shell getprop ro.build.display.id.show
   adb shell getprop ro.build.version.release
   ```

   Expected build name: `for x1s by tt:@flobrg59`. Report if it is missing or
   replaced by another name. Also note the Android version shown.
2. **Camera**: open the Camera app; test rear main, ultra-wide, front, photo
   and video briefly. If it crashes or shows black, capture
   `adb logcat -b all -d | grep -iE 'camera|provider@2|cameraserver'`.
3. **Fingerprint and FOD**: lock the phone and try fingerprint unlock,
   including in-display (FOD) if the model/panel supports it. Under-display
   fingerprint depends on the RRO overlays, which are not compiled in v1; a
   missing FOD or fingerprint option is a known limitation, not a surprise. In
   `adb shell dumpsys biometric` (or `dumpsys fingerprint`) confirm the sensor
   is enumerated.
4. **Network and calls**: check SIM detection, mobile signal, Wi-Fi and
   Bluetooth. Place one test call and (if possible) one SMS. Report whether
   calls connect, whether audio works in both directions, and whether mobile
   data works. IMS/VoLTE is **not integrated** in v1 and calls may fail or fall
   back to 2G/3G; this is known.
5. **Display, touch, sound, storage**: note resolution, touch, speakers,
   microphone, speakerphone, USB, charging and microSD. These are all untested.

## 7. What to send back

- `ColorOS17-v1-logs.zip` containing `/sdcard/ColorOS17-backup` (recovery.log,
  boot.img, dtbo.img, dmesg-twrp.txt, pstore copies if any).
- `logcat-all.txt`, `avc-denied.txt`, `vintf-log.txt`, `dmesg-android.txt`
  from section 5 if adb worked.
- Section 6 results: one line per item: works / fails / not tested, with a
  short description and, for bugs, the exact log excerpt.
- Phone model (SM-G981B or SM-G980F), firmware/TWRP version, whether you used
  stock or a previous ROM before flashing, and the exact error text if any.

Do not send IMEI, serial numbers or personal photos unless specifically asked.
Remove them from screenshots and log snippets.

## 8. Known facts so the test is read correctly

- **Hard BPF/kernel blocker in v1**: `netbpfload` (Android 17, from the
  tethering APEX) requires kernel ≥ 5.4/5.10; the v1 boot kernel is 4.19.325.
  Expected failure: `bpfloader-failed` reboot or `bpf.progs_loaded` wait before
  zygote, so no Android boot. This is not fixed by SELinux permissive, rc edits
  or APEX changes.
- **VNDK 30 and SELinux mapping 30.0 are in v1**: `/system/apex/com.android.vndk.v30.apex`
  and `/system/etc/selinux/mapping/30.0.cil` + `30.0.compat.cil`. The APEX
  signature/key (AOSP `com.android.vndk`), AVB footer + hashtree, manifest
  version and `minSdkVersion 36 ≤ 37` are verified statically
  (`../reports/VERIF-BOOT-v1.md`); runtime ARM64 mount is untested.
- **Host static check**: the policy compiled with `secilc` 3.12 and Android 17
  `init` arguments (rc 0). This was done on the host, not on the phone; see
  [`ROUTE.md`](ROUTE.md).
- **Cosmetic VINTF issue in v1**: errors on sepolicy 30.0 and vendor-ndk 30
  produce a log error and a non-blocking dialog. The fix
  `hw/vintf/fix-vintf-check.sh` is **not in v1** and is planned for the next
  version.
- **Not integrated**: IMS/VoLTE stack, CarrierConfig and fingerprint RROs
  (not compiled in v1). Calls/data/FOD may not work.
- **Boot probability**: **≈0 % (0–2 %)**, not a measurement. The `netbpfload`
  kernel check is deterministic on the 4.19.325 kernel. Do not announce that
  the port boots before a real boot log exists.

## Links

- [Install guide](INSTALL.md) · [Français](INSTALL.fr.md) · [Español](INSTALL.es.md)
- [Status route and probability](ROUTE.md)
- [Project state](STATE.md) · [Release notes](../releases/RELEASE_NOTES.md)
