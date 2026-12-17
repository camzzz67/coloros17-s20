# Boot log kit — ColorOS 17 v2 (Galaxy S20 x1s)

Use this kit right after a failed test of `ColorOS17-S20-v2.zip`, **before**
rebooting, wiping or restoring. The collection script is read-only: it reads
logs and properties and writes only under `/sdcard/ColorOS17-logs/`. It never
writes, mounts or formats a partition. The triage tool runs on the PC.

The v2 package is unchanged: 7,287,892,916 bytes, SHA-256
`c640ba7b347f1328837ec74c30f26d377997eb8f21ff1177a1775c5843bd1def`,
MD5 `e9223a1b14fc441c14c8004cee63d2d6`. No boot is claimed.

## 1. Before the test

- Battery at least 70–80 % and charger connected.
- TWRP working; microSD card with the v2 zip and a backup copy. `Format Data`
  is mandatory before the first flash.
- Keep this kit on the PC, or copy the script to the microSD card.

## 2. Capture in TWRP (before any reboot)

`/sys/fs/pstore` holds the last boot and can be overwritten by another boot.
`/tmp` is RAM and is lost on reboot. Capture first.

### Option A — PC with ADB

```sh
adb push tools/device/collect-boot-logs.sh /tmp/
adb shell sh /tmp/collect-boot-logs.sh
```

### Option B — TWRP Terminal only

Copy `tools/device/collect-boot-logs.sh` to the microSD card (for example
`/external_sd/collect-boot-logs.sh`) and run:

```sh
sh /external_sd/collect-boot-logs.sh
```

The script creates `/sdcard/ColorOS17-logs/` and fills:

- `pstore/` first (failed-boot kernel/init log; `EMPTY.txt` when empty);
- `last_kmsg.txt` or `last_kmsg.absent`;
- `recovery.log` or `recovery.log.absent`;
- `dmesg.txt` (TWRP kernel log, context only);
- `logcat.txt` from `logcat -b all -d` if available, or `logcat.absent`;
- `getprop.txt` and `props-key.txt` (`reports/VERIF-TEEGRIS.md` §5.3 keys);
- `netd_shared_mainline_done.txt` or `.absent` for
  `/sys/fs/bpf/netd_shared/mainline_done`;
- `pstore-list.txt`.

In TWRP, `getprop`, `dmesg` and `logcat` describe **TWRP**, not the failed
ColorOS boot. `pstore` and `last_kmsg` hold the failed-boot trace. If adb works
inside Android, capture `logcat -b all -d`, `getprop` and `dmesg` into a
**separate folder** and run the triage on that folder; do not mix them with
the TWRP snapshot.

Keep the folder, for example:

```sh
zip -r ColorOS17-logs-$(date +%Y%m%d-%H%M%S).zip ColorOS17-logs
```

Send it with the test report. Remove IMEI, serial numbers, account names and
personal data from logs or screenshots before publishing.

## 3. Triage on the PC

```sh
python3 tools/device/triage-boot.py ColorOS17-logs
python3 tools/device/triage-boot.py ColorOS17-logs --json
```

The tool is read-only and uses the Python standard library only. It prints:

- **(a) Facts:** capture context, properties, `mainline_done`, partition mount
  results, AVC denials (blocking/non-blocking), and lines for each cause.
- **(b) Probable cause:** ranked candidates with certainty (high/medium/low),
  score and the exact evidence line (`file: line`). If no failed-boot log is
  usable, the status is `no_usable_log`; if `sys.boot_completed=1` in an
  Android snapshot, the status is `boot_completed` and no failure cause is
  selected.
- **(c) Next action:** one concrete step for the leading cause.

Covered causes (cause id):

- `netbpfload_compat` — `NetBpfLoad`, `bpfloader`, `bpf.progs_loaded`,
  BPF verifier/BTF/libbpf, `mainline_done`;
- `teegris_wait_for_prop` — `wait_for_prop vendor.tzdaemon` /
  `vendor.tzts_daemon Ready` without timeout;
- `keymaster_keystore_teegris` — Keymaster 4.0, `keystore2`,
  `keystore.module_hash.sent`, TEEGRIS/`tzdaemon`/`tzts_daemon`;
- `fbe_data_crypto` — `/data`/`/metadata` mount, FBE/decrypt, `init_user0`,
  `ro.crypto.state`;
- `selinux_avc` — blocking `avc: denied` and policy load failures (minor
  denials stay low);
- `vintf_compat` — sepolicy/VNDK version errors (known cosmetic in v2, so
  medium certainty at most);
- `super_mount` — super/libLP/dm-linear, `/system`, `/vendor`, `/product`,
  `/system_ext`, `/odm`, `/my_*`, and `recovery.log` readback errors;
- `zygote_framework` — zygote/system_server/SurfaceFlinger crash, fatal
  exception, linker error;
- `no_usable_log` — no usable failed-boot log in the folder.

TWRP `getprop`/`dmesg`/`logcat`/`recovery.log` are excluded from failed-boot
diagnosis and labelled context only. `pstore/*.gz` and `pstore/*.enc.z` are
decompressed when possible. Exit status is 0 when triage is produced and 2
when the folder cannot be read.

Offline tests (synthetic folders only):

```sh
python3 tools/device/test-triage-boot.py
```

The 16 tests cover each cause, TWRP context exclusion, `boot_completed` and
the collection script checks. They do not prove behaviour on a real phone log.

## 4. What to send back

- The whole `/sdcard/ColorOS17-logs/` folder (or its zip).
- The triage output (text or `--json`).
- Phone model (SM-G981B or SM-G980F), TWRP version, whether the install
  finished, and what the screen showed (logo, black screen, recovery, reboot).

Links: [`reports/VERIF-TEEGRIS.md`](../reports/VERIF-TEEGRIS.md) §5.3,
[`docs/FIRST-BOOT-CHECK.md`](FIRST-BOOT-CHECK.md), [`docs/INSTALL.md`](INSTALL.md).
Do not publish a boot claim without a real phone log.
