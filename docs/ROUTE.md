# Status route — ColorOS 17 v1 for Galaxy S20 (x1s)

Updated: 2026-12-17. Branding: **for x1s by tt:@flobrg59**. Repository:
<https://github.com/camzzz67/coloros17-s20> (branch `main`).

**No phone was flashed and no boot was attempted. Nothing here proves that the
port boots. Honest boot probability: about 20–25 %** (estimate, not a
measurement). The v1 package is `ColorOS17-S20.zip`, 7,287,911,598 bytes,
SHA-256
`e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495`.

## Test path now: Matt, TWRP

1. Read [`INSTALL.md`](INSTALL.md) (also [`INSTALL.fr.md`](INSTALL.fr.md),
   [`INSTALL.es.md`](INSTALL.es.md)).
2. Verify the zip, keep it on a microSD card, **Format Data first**, install
   `ColorOS17-S20.zip`, and save `/tmp/recovery.log`.
3. Wait up to 15 minutes on the first boot.
4. If it does not start or starts halfway, follow
   [`FIRST-BOOT-CHECK.md`](FIRST-BOOT-CHECK.md) and collect logs before
   reflashing.
5. If it boots, check the items in `FIRST-BOOT-CHECK.md` section 5 (About
   phone, camera, fingerprint, network/calls, FOD).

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
  `.so` match what `linkerconfig` 17 reads. `vndkcorevariant.libraries.txt`
  absence is a warning only.
- **media.c2**: no VINTF error (separate framework/vendor manifests; `libvintf`
  17 does not call HAL presence checks).
- **Branding**: `ro.build.display.id` and `ro.build.display.id.show` set to
  `for x1s by tt:@flobrg59` in `system/build.prop`.
- **Full static report**: [`../reports/VERIF-STATIQUE-v1.md`](../reports/VERIF-STATIQUE-v1.md).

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
- APEX signature check and runtime mount `/apex/com.android.vndk.v30`.
- Framework Android 17 ↔ Samsung vendor API 30 HALs: graphics, audio, camera,
  sensors, fingerprint/FOD, keymaster/keystore2, `/data` encryption.
- IMS/radio integration (no IMS stack; calls/VoLTE not expected to work; data
  unproven); CarrierConfig and fingerprint RROs not compiled (no `aapt2`).
- Artisan DTBO choice on this kernel and all hardware tests.
- Rollback path on a real phone.

## Next version

The next build should apply `hw/vintf/fix-vintf-check.sh` (removes the cosmetic
VINTF log/dialog) and be tested after the Matt TWRP run. No rebuild was done in
this documentation round; the v1 zip is unchanged.

## Documents

- [Install guide](INSTALL.md) · [Français](INSTALL.fr.md) · [Español](INSTALL.es.md)
- [First-boot check](FIRST-BOOT-CHECK.md)
- [Download and hashes](DOWNLOAD.md)
- [Project state](STATE.md) · [VINTF notes](VINTF.md)
