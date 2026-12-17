# Status route — ColorOS 17 v1 for Galaxy S20 (x1s)

Updated: 2026-12-17. Branding: **for x1s by tt:@flobrg59**. Repository:
<https://github.com/camzzz67/coloros17-s20> (branch `main`).

**No phone was flashed and no boot was attempted. Nothing here proves that the
port boots. Honest boot probability: ≈0 % (0–2 %)** after the boot-flow audit
(estimate, not a measurement). The v1 package is `ColorOS17-S20.zip`,
7,287,911,598 bytes, SHA-256
`e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495`
(unchanged; no v2).

## Hard blocker found (2026-12-17, boot-flow audit)

Full report: [`../reports/VERIF-BOOT-v1.md`](../reports/VERIF-BOOT-v1.md).

- **Kernel / BPF (certain, before zygote)**: the ColorOS 17 tethering APEX
  provides `/apex/com.android.tethering/bin/netbpfload`; its `override` service
  `bpfloader` has `reboot_on_failure reboot,bpfloader-failed`, and
  `/system/etc/init/netbpfload.rc` waits for `bpf.progs_loaded=1` before
  `trigger zygote-start`. `netbpfload` and AOSP 17 `NetBpfLoad.cpp` require
  kernel ≥ 5.4 (25Q2) and ≥ 5.10 (25Q4); device SDK is 37 and the v1 boot
  kernel is `4.19.325-cip119-st3-ArtisanKRNL-v5.0.0-stock+`. The binary exits
  6 with `Android 25Q2 requires kernel 5.4.`; init then reboots with
  `bpfloader-failed` or hangs on `bpf.progs_loaded` — zygote never starts.
  This cannot be fixed by rc/APEX/partition changes; it needs a newer kernel
  (≥ 5.4/5.10 with BPF) or a proven backport.
- **APEX VNDK 30 (not the problem)**: signature, embedded key
  (`apex_pubkey` = AOSP `com.android.vndk`), AVB `SHA256_RSA4096` footer +
  hashtree, manifest name/version 1 and `minSdkVersion 36 ≤ 37` are all
  verified statically; ColorOS has no `/system/etc/security/apex` because
  preinstalled APEXes are verified with their embedded key. Runtime ARM64
  mount is still untested, but no change is needed.
- **Other points**: TEEGRIS `wait_for_prop vendor.tzdaemon Ready` is a
  conditional blocker if `tzdaemon` fails; Keymaster 4.0 HIDL ↔ `keystore2` 17
  compat looks supported (KeyMint < V4 is skipped for `keystore.module_hash`);
  `odsign` sets its props even on error; `init_dev_config` path is empty
  (likely non-blocking); FBE/`init_user0` untested; missing Samsung vendor
  binaries are non-critical.
- **HAL conflicts**: ColorOS 17 matrices expect AIDL `audio.core`,
  `graphics.composer3`, `graphics.allocator`, `camera.provider`, `sensors`,
  `security.keymint`; Samsung vendor exposes HIDL 6.0/2.3/2.0/2.6/2.0/4.0.
  VINTF HAL presence checks are disabled in v1, so this is not a pre-zygote
  stop, but display/audio/camera/sensors runtime are exposed.
- **Decision**: no concrete limited fix, no v2; v1 zip unchanged. Probability
  revised from 20–25 % to **≈0 % (0–2 %)**.

## Test path now: Matt, TWRP

1. Read [`INSTALL.md`](INSTALL.md) (also [`INSTALL.fr.md`](INSTALL.fr.md),
   [`INSTALL.es.md`](INSTALL.es.md)).
2. Verify the zip, keep it on a microSD card, **Format Data first**, install
   `ColorOS17-S20.zip`, and save `/tmp/recovery.log`.
3. **Do not expect Android to start**: the v1 kernel is expected to stop at
   `bpfloader-failed` / `bpf.progs_loaded` before zygote. Wait up to 15
   minutes only to confirm the failure and collect logs.
4. Follow [`FIRST-BOOT-CHECK.md`](FIRST-BOOT-CHECK.md) and collect
   `recovery.log`, pstore, dmesg and logcat if adb works before reflashing.
5. If a future build with a newer kernel boots, check the items in
   `FIRST-BOOT-CHECK.md` section 5 (About phone, camera, fingerprint,
   network/calls, FOD).

## Proven statically in v1

- **Package integrity**: 13 zip entries, sizes, CRC-32 and SHA-256 streamed;
  `images.sha256` and `FLASH-INFO.txt` checked; streaming verify verdict
  PARTIAL (exit 3, 92 checks, EROFS trees not mounted in streaming mode);
  installer bench 41 passed, 0 failed. See [`../reports/VERIFY-v1.md`](../reports/VERIFY-v1.md).
- **super.lib**: standard liblp layout (geometry at 4096, metadata slots at
  12288 and 77824), 13 logical partitions in `group_basic`, 9,382,658,048-byte
  `super.img` in a 9,437,184,000-byte partition, 491.0 MiB margin under the cut.
- **boot and dtbo**: Android boot v2 header (ArtisanKRNL v5.0.0 + injected
  fstab) and Artisan DTBO header checked; hashes pinned in `docs/ZIP.txt`.
- **EROFS**: 11 ColorOS partitions rebuilt in legacy EROFS (layout 1,
  `feature_incompat=0`); Samsung vendor/odm unchanged.
- **SELinux**: mapping **30.0** is in v1 (`/system/etc/selinux/mapping/30.0.cil`
  and `30.0.compat.cil`); the v1 policy compiles off-device with host `secilc`
  3.12 and the exact Android 17 `init` arguments: rc 0, 1,802,267 bytes,
  SHA-256 `69ed969e64057eb1067524e3d06f6a0845448a25013cee9cfede92f6385e6e79`.
  Precompiled ODM policy hashes mismatch the image, so `init` recompiles.
  Genfs 202404 file is absent and skipped by `init` (no genfs at boot).
- **VNDK 30 / linkerconfig**: `/system/apex/com.android.vndk.v30.apex` is in
  v1; `ro.vndk.version=30` comes from the Samsung vendor; `apexd` 17 adds the
  VNDK APEX to bootstrap; the APEX manifest, AVB footer, list files and 286
  `.so` match what `linkerconfig` 17 reads. Boot-flow audit: the AOSP
  `com.android.vndk` key, `SHA256_RSA4096` AVB footer + hashtree, manifest
  version 1 and `minSdkVersion 36 ≤ 37` are verified; preinstalled APEXes use
  embedded `apex_pubkey` (no `/system/etc/security/apex` needed).
  `vndkcorevariant.libraries.txt` absence is a warning only.
- **media.c2**: no VINTF error (separate framework/vendor manifests; `libvintf`
  17 does not call HAL presence checks).
- **Branding**: `ro.build.display.id` and `ro.build.display.id.show` set to
  `for x1s by tt:@flobrg59` in `system/build.prop`.
- **Full static report**: [`../reports/VERIF-STATIQUE-v1.md`](../reports/VERIF-STATIQUE-v1.md).
- **Boot-flow audit report**: [`../reports/VERIF-BOOT-v1.md`](../reports/VERIF-BOOT-v1.md).

## Known cosmetic issue in v1 (not a boot blocker)

v1 fails `VintfObject.verifyBuildAtBoot()` on two points:

- `Sepolicy version 30.0 doesn't satisify the requirements.` — the combined
  framework matrix lacks sepolicy 30.0;
- `Vndk version 30 is not supported. Supported versions in framework manifest
  are: []` — framework `manifest.xml` has no `<vendor-ndk>`.

Effect: logcat `E Build: Vendor interface is incompatible, error=1` and the
non-blocking dialog “There's an internal problem with your device”. The fix
**`hw/vintf/fix-vintf-check.sh`** is tested on copies but **is not in v1**; it
will be in the next version. **VNDK 30 and SELinux mapping 30.0 are in v1.**
`/system/bin/checkvintf` is absent from ColorOS 17 (only `/system/bin/vintf`).

## Not proven

- Real boot, setup wizard, display, touch, Wi-Fi, Bluetooth, sound.
- On-device ARM64 `secilc` run and SELinux runtime denials under enforcing.
- Runtime ARM64 mount `/apex/com.android.vndk.v30` (signature/key/AVB are now
  verified statically).
- `netbpfload` on a kernel ≥ 5.4/5.10 (hard blocker on the current 4.19.325
  kernel); vendor TEEGRIS `tzdaemon` readiness; FBE/`init_user0`.
- Framework Android 17 ↔ Samsung vendor API 30 HALs: graphics, audio, camera,
  sensors, fingerprint/FOD, keymaster/keystore2, `/data` encryption (AIDL
  `audio.core`, `composer3`, `allocator`, `camera.provider`, `sensors`,
  `keymint` are not exposed by the Samsung HIDL vendor).
- IMS/radio integration (no IMS stack; calls/VoLTE not expected to work; data
  unproven); CarrierConfig and fingerprint RROs not compiled (no `aapt2`).
- Artisan DTBO choice on this kernel and all hardware tests.
- Rollback path on a real phone.

## Next version

**No v2 was built.** A partition rebuild cannot fix the hard BPF blocker. The
prerequisite for any next build is a boot kernel ≥ 5.4 (ideally ≥ 5.10) with
BPF support, or a proven backport; only after that would it make sense to
apply `hw/vintf/fix-vintf-check.sh` and test again. The v1 zip is unchanged.

## Documents

- [Install guide](INSTALL.md) · [Français](INSTALL.fr.md) · [Español](INSTALL.es.md)
- [First-boot check](FIRST-BOOT-CHECK.md)
- [Download and hashes](DOWNLOAD.md)
- [Project state](STATE.md) · [VINTF notes](VINTF.md)
