# Project state — ColorOS 17 for Samsung Galaxy S20 (`x1s`)

Updated: 2026-12-17. Repository: `https://github.com/camzzz67/coloros17-s20`
(branch `main`). Branding: **for x1s by tt:@flobrg59**. Documentation is in
English.

## 1. Earlier milestones

- `x1s` port base: OnePlus 15 EU ColorOS 17 OTA `CPH2747_17.0.1.203(EX01)`
  (Android 17, SDK 37), Samsung vendor/ODM API 30 (`target-level="4"`,
  `ro.vndk.version=30`).
- Commit `1374c79`: neutralisation of 11 `.rc` files, 5 `.rc` edited, 16
  packages, 54 permissions and 6 VINTF fragments removed; 13 permissions kept
  for review; 13 EROFS images rebuilt and verified.
- Commit `684227b`: analysis reports (VINTF, VNDK/SELinux, IMS, camera/
  fingerprint, branding) and ready fixes.
- Commit `c201ac7`: `system` fixes applied (VNDK 30 APEX in `/system/apex`,
  empty VINTF compatibility matrix `level="4"`, SELinux mapping 30.0,
  branding `for x1s by tt:@flobrg59`) and the 13-partition super rebuilt.
- ArtisanKRNL boot image with first-stage fstab injected: `out/boot.img`,
  44,994,560 bytes, SHA-256
  `95934d91d85ee8361b7fa3cf500c3a1e59dca95a32510e3c25704143e40e6115`
  (expected value confirmed; not committed).
- `tools/stream/erofs_range.py`: EROFS Range reader; `tools/build/rebuild_one.py`
  captures `meta` output through a pipe (fakeroot inode collision fix).

## 2. Delivered in this round (2026-12-17)

### 2.1 Boot image

`out/boot.img` was found intact and matches the expected SHA-256
`95934d91…6115` (44,994,560 bytes). It contains the ArtisanKRNL v5.0.0 kernel
and the injected first-stage ColorOS fstab (3,128 bytes, SHA-256 `845e429d…c538`).
No rebuild was needed.

### 2.2 Standard liblp metadata correction for `super.img`

During this round a defect in the previous `super.img` was found and fixed:
`lpmake` (Rprop aosp15 tools) invoked without `--image` wrote a **compact**
metadata layout (geometry at offset 0, header at offset 4096). Android's liblp
and the installer checker expect the **standard** layout: 4096 reserved zero
bytes, primary and backup geometry at 4096/8192, metadata slots at 12288 and
77824. The partition extents (starting at 1 MiB) were unaffected.

`tools/build/normalize-super-meta.py` rebuilt the first 1 MiB from the compact
header: geometry checksum, header checksum, tables checksum, two geometry copies,
two metadata slots; data from 1 MiB was untouched. Validation:
`work/super/verify.json` has `errors: []`, all 13 partition extents read back
with the expected SHA-256, `lpdumps` and the independent
`tools/super/lp-read.py` parser both read the standard layout, and the verifier
now checks geometry/header/tables checksums. `tools/build/make_super.sh` calls
the normalizer on every rebuild.

Final `super.img`: 9,382,658,048 bytes, 13 partitions in `group_basic`, device
9,437,184,000 bytes, group maximum 9,432,989,696 bytes, margin 514,846,720 bytes
(490.996 MiB) under the cut, SHA-256
`5def862dd71479d667587dae96db4da81d2a0e3e24e14b34cfb49e4e8f3b6c13`.
The earlier SHA `64b0139b…` is superseded and must not be used. The big
`work/super/super.img` was deleted after the zip was verified; the rebuild
script and instructions are in `reports/BUILD-super.md` §5.

### 2.3 Flashable zip `ColorOS17-S20.zip`

- Root package: **7,287,911,598 bytes** (6.79 GiB), SHA-256
  `e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495`,
  MD5 `ad52dc8a633e540dd13da7a6574a806d`.
- Built by `tools/zip/build-rom-zip.sh` with pinned input sizes/SHA-256;
  13 entries (four `META-INF/` directory entries + nine files), `super.img`
  stored with deflate, `zip -9`, staging via hard links.
- `boot.img` SHA-256 `95934d91…6115`; `dtbo.img` 1,115,448 bytes, SHA-256
  `7200573f…ceea` — **Artisan** DTBO table (ArtisanROM Aether 4.0.2, not
  Samsung stock; same image as `originos7-s20` v10; the 8 MiB Artisan base
  image's DT header declares `total_size` 1,115,448 and the file is cut to that
  size). Argument: ArtisanKRNL boot + `originos7-s20` hardware layer.
- `assets/update-binary`, `assets/updater-script`, `assets/install-logical.sh`
  and `assets/check-super.sh` adapted for ColorOS 17 (13 partitions, model
  `SM-G980F`/`SM-G981B` refusal `E3004`, backup to `/sdcard/ColorOS17-backup/`,
  log `/tmp/recovery.log`, writes `super`, `boot`, `dtbo` only).
- `FLASH-INFO.txt`: `FORMAT=1`, `VERSION=v1`, branding, sizes, 13 partition
  rows; `images.sha256` three pinned `.img` lines.
- `work/super/super.img`, `work/pkg-v1`, `work/system-rebuilt.img`,
  `work/dtbo-probe`, `work/originos7-s20` were removed after the zip was
  verified, freeing about 9 GiB. Root `ColorOS17-S20.zip` remains (gitignored).

### 2.4 Verification and installer bench

- `tools/verify/verify-zip.sh --streaming ColorOS17-S20.zip --report
  reports/VERIFY-v1.md`: **VERDICT PARTIAL, exit code 3**, **92 streaming
  checks passed**. It streams every zip entry in 4 MiB chunks (no image
  extraction), checks the 13 entries, sizes, CRC-32, decompressed SHA-256,
  `images.sha256`, `FLASH-INFO.txt`, standard liblp table (geometry, checksums,
  slots, group, device, 13 partition sizes and starts), boot/dtbo headers,
  `sh -n` and installer markers. PARTIAL is expected because EROFS trees are
  not inspected in streaming mode; they are covered by the build-time
  per-partition read-back hashes (`work/super/verify.json`, errors none).
- `tools/verify/test-installer.sh ColorOS17-S20.zip`: **41 passed, 0 failed**
  (syntax; static markers; `check-super.sh` accepts real zip on a sparse
  9,437,184,000-byte super and refuses wrong size 14 / missing device 11 /
  missing zip 13; `update-binary` refuses wrong model E3004 and missing zip
  E3003 with exit 3 before write; `install-logical.sh` backs up then refuses a
  missing super device with 42; full super route on a 1 MiB fixture zip backs
  up, writes, reads back with exit 0).

### 2.5 Publication and documentation

- GoFile: `ColorOS17-S20.zip` uploaded (single file, not split); link:
  <https://gofile.io/d/BjciSkyF>. API response MD5/size checked against the local file.
- GitHub release **`v1`** created on `main` with title, GoFile link, size,
  SHA-256, MD5, contents, honest boot probability 10–15 % and known risks
  (see `releases/RELEASE_NOTES.md`).
- Updated: `README.md`, `docs/DOWNLOAD.md` (new, one GoFile link, English-only
  note: no FR/ES guides exist), `docs/ZIP.txt` (new), `docs/STATE.md` (this
  file), `reports/BUILD-super.md`, `reports/VERIFY-v1.md`,
  `releases/RELEASE_NOTES.md` (new).
- Commit pushed to `main`; `origin/main` verified identical. Temporary deploy
  key removed from the repository and from disk.

### 2.6 Static verification follow-up (2026-12-17, later round)

Full report (French): `reports/VERIF-STATIQUE-v1.md`.

- **Miguel port (ColorOS 16.0.5, x1s)**: inspected by HTTP Range only (no full
  zip/OTA download). 201,417,423 compressed bytes read, ~0.4 GB raw written
  (`reports/miguel-range-budget.tsv`, `reports/miguel-zip-entries.tsv`).
  Findings: identical `init` in boot ramdisk (SHA `cbc52ccc…07032`) and
  identical `dtbo.img`; `ro.vndk.version=30` in vendor; fstab has only 4
  partitions (`system`,`vendor`,`product`,`odm`); super has only those 4
  partitions; ODM is stock Samsung 8 KiB with no `precompiled_sepolicy`;
  product is ColorOS 16 built with `Ported.Using.MysticGSI.Tool` and likely
  permissive SELinux. Its `/system` subtree (offsets >= 2.37 GB) was not read
  (Range budget 1 GB).
- **(a) `secilc`**: v1 policy compiles with exact Android 17 init arguments
  (`-m -M true -G -N -v -c 30`, 7 CIL files) using Debian `secilc` 3.12:
  rc 0, empty log, 1,802,267 bytes, SHA-256
  `69ed969e64057eb1067524e3d06f6a0845448a25013cee9cfede92f6385e6e79`
  (`reports/secilc-v1.log`). No `plat_sepolicy_genfs_202404.cil` in image;
  init's default genfs version 202404 is skipped (missing file), so genfs is
  not used. ODM `precompiled_sepolicy` hashes mismatch the image (plat,
  system_ext, product), so init recompiles. Genfs 202604/202704 would fail
  with `secilc` 3.12 (not on init's path); logged in
  `reports/secilc-genfs-test.log`.
- **(b) `linkerconfig` / VNDK 30**: coherent. `ro.vndk.version=30` loaded from
  `/vendor/default.prop`; `apexd` 17 adds `com.android.vndk.v30` to bootstrap
  APEXes; `/system/apex/com.android.vndk.v30.apex` has valid manifest
  (name/version, no vndkVersion), AVB footer, ext4 payload with
  `llndk/vndkcore/vndkprivate/vndkproduct/vndksp.libraries.30.txt` and 286
  `.so`; linkerconfig 17 reads those files. Missing
  `/system/etc/vndkcorevariant.libraries.txt` only logs a warning (optional
  `vndk_in_system` namespace skipped).
- **(c) `media.c2`**: no VINTF error; framework `software` fragment and vendor
  `sec_c2` fragment are in separate manifests and `libvintf` 17 does not call
  HAL presence checks anymore. Nothing removed or added.
- **Real VINTF failure found (non-fatal)**: v1 fails
  `VintfObject.verifyBuildAtBoot()` with `Sepolicy version 30.0 doesn't
  satisify the requirements.` (device.xml auto-affiliated to level 4 combined
  with empty matrix4 lacks 30.0) and then `Vndk version 30 is not supported.
  Supported versions in framework manifest are: []` (framework `manifest.xml`
  has no `<vendor-ndk>`). Effect: logcat `E Build: Vendor interface is
  incompatible, error=1` and non-blocking "There's an internal problem with
  your device" dialog. `/system/bin/checkvintf` is absent from ColorOS 17.
  Fix script `hw/vintf/fix-vintf-check.sh` tested on copies (XML valid,
  idempotent, revert exact, simulation COMPATIBLE); **not applied to v1**.
- **No v2 built**: none of the three checks yields a boot fix; the VINTF fix
  is cosmetic at boot. Rebuild toolchain (`/tmp` fakeroot-patched, xattr shims,
  `lpmake`, `lpdumps`) is gone and disk margin is tight (16 GB free). v1 zip
  unchanged (`e805fea2…b3b495`). Only docs, reports, analysis tools and the
  fix script were committed.

### 2.7 TWRP test preparation for Matt (documentation only, no rebuild; superseded by §2.8)

- Added install guides for the v1 TWRP test: `docs/INSTALL.md` (English),
  `docs/INSTALL.fr.md` (French), `docs/INSTALL.es.md` (Spanish). They cover
  checksums, backup coverage, mandatory Format Data, step-by-step TWRP,
  15-minute first boot, rollback to stock or `originos7-s20` v10, and error
  codes (`E3004`, `E3003`, check-super 10–15, install-logical 42–49, mount and
  log handling).
- Added `docs/FIRST-BOOT-CHECK.md`: ordered log collection and checks in TWRP
  or adb (`pstore`, `last_kmsg`, `dmesg`, `/tmp/recovery.log`, `logcat`,
  `secilc`/SELinux, `/apex/com.android.vndk.v30`, `/data` and
  keymaster/keystore2, surfaceflinger/zygote/system_server/boot_completed,
  `avc: denied`, VINTF) and what each result means; post-boot checks for
  branding, camera, fingerprint, network/calls and FOD.
- Added `docs/ROUTE.md`: proven / not proven in v1 and revised honest boot
  probability 20–25 % (superseded by §2.8: now ≈0–2 %); no boot claim.
- Stated in the guides and route: the cosmetic VINTF fix
  `hw/vintf/fix-vintf-check.sh` is **not** in v1 and will be in the next
  version; **VNDK 30 APEX and SELinux mapping 30.0 are in v1**. The v1 zip is
  unchanged; no rebuild, no flash, no phone test.

### 2.8 Boot-flow and APEX audit (2026-12-17, later round)

Full report (French): `reports/VERIF-BOOT-v1.md`. Read-only audit of the v1
zip/images; no flash, no rebuild, v1 unchanged.

- **APEX VNDK 30: mountable statically by `apexd` 17 enforcing.**
  `/system/apex/com.android.vndk.v30.apex` (114,761,728 B, SHA-256
  `af0c5575…eb97b`): `apex_pubkey` SHA-256 `19d2131d…e2f1` is the AOSP
  `com.android.vndk` key; `META-INF/CERT.RSA` is the matching
  `CN=com.android.vndk` cert; `avbtool verify_image` verifies footer +
  SHA256_RSA4096 vbmeta + sha256 hashtree, `Prop: apex.key ->
  'com.android.vndk'`; `apex_manifest.pb` is name + version 1 (as native
  ColorOS APEXes) with no blocking `min_sdk_version`; inner
  `AndroidManifest.xml` has `minSdkVersion 36` / `targetSdkVersion 36` ≤ SDK
  37. ColorOS 17 has no `/system/etc/security/apex` and no `.avbpubkey`:
  preinstalled APEXes are verified with their embedded `apex_pubkey`; no
  external allowlist is needed. Runtime ARM64 mount/SELinux still untested.
- **Hard blocker found: `netbpfload` (Android 17) vs kernel 4.19.325.** The
  ColorOS tethering APEX provides `/apex/com.android.tethering/bin/netbpfload`
  with an `override` service `bpfloader` (`reboot_on_failure
  reboot,bpfloader-failed`); `/system/etc/init/netbpfload.rc` waits for
  `bpf.progs_loaded=1` before `trigger zygote-start`. The binary and AOSP 17
  `NetBpfLoad.cpp` require kernel ≥ 5.4 (25Q2) and ≥ 5.10 (25Q4); device SDK
  is 37, boot kernel is `4.19.325-cip119-st3-ArtisanKRNL-v5.0.0-stock+` →
  `netbpfload` exits 6 before zygote. This is deterministic and cannot be
  fixed by rc/APEX/partition changes.
- **Other boot points**: first-stage fstab/super/EROFS OK; SELinux mapping
  30.0 compiles host `secilc` rc 0; critical services and `hwservicemanager`
  present; `adbd` is supplied by the `com.android.adbd` APEX (not missing);
  `init_dev_config` has an unset path prop (likely non-blocking init error);
  `keystore2` skips `setAdditionalAttestationInfo` for KeyMint < V4 and
  writes `keystore.module_hash.sent=true`, so Keymaster 4.0 HIDL compat is
  probably accepted; `odsign` writes its props even on error; vendor TEEGRIS
  `wait_for_prop vendor.tzdaemon Ready` remains a conditional blocker if
  tzdaemon fails; FBE/keymaster/`init_user0` unproven. Missing vendor
  Samsung binaries are non-critical.
- **Conflicts**: ColorOS 17 matrices expect AIDL HALs absent from Samsung
  vendor (audio.core, composer3, allocator, camera.provider, sensors,
  keymint, health/power); VINTF HAL checks are disabled in v1 so this is not
  a pre-zygote stop, but display/audio/camera/sensors runtime are exposed.
  Prop conflicts are minor (`dalvik.vm.heapsize` 36m vs 512m,
  `ro.build.display.id` branding vs product build id); legacy FDE crypto
  props are ignored; `ro.vendor.init_dev_config.path` is absent.
- **Decision**: no limited fix and **no v2**; boot now needs a kernel ≥
  5.4/5.10 with BPF support (or equivalent backport). Honest boot probability
  revised from 20–25 % to **≈0 % (0–2 %)**.

## 3. Fixes status

| Area | Files | Status |
|---|---|---|
| VINTF | `hw/vintf/compatibility_matrix.4.xml`, `install-matrix4.sh`, `fix-vintf-check.sh`, `README.md` | Matrix4 in v1; `fix-vintf-check.sh` ready (fixes sepolicy 30.0 + vendor-ndk 30), not in v1, planned for next version; untested at boot |
| VNDK 30 | `hw/vndk/fetch.sh`, `pdl.py`, `install-apex.sh`, `README.md` | Applied: APEX in `/system/apex/`; signature/key/AVB/metadata verified statically (`reports/VERIF-BOOT-v1.md`); runtime mount untested |
| Kernel / BPF | `out/boot.img` (ArtisanKRNL 4.19.325) | **Hard blocker**: ColorOS 17 `netbpfload` requires kernel ≥ 5.4/5.10; boots to `bpfloader-failed`/`bpf.progs_loaded` wait before zygote. Needs a new kernel; no v2 |
| SELinux | `hw/sepolicy/mapping/30.0.cil.b64`, `30.0.compat.cil`, `unpack.sh`, `install-mapping.sh`, `README.md` | Mapping 30.0 in `system`; policy compiles off-device with host `secilc` 3.12 (rc 0); on-device ARM64 `secilc` not run |
| Branding | `hw/ui/branding/module/*`, `apply-branding.sh`, `README.md`, `hw/ui/props/01-branding-coloros17.prop` | `system/build.prop` patched; RRO module not compiled |
| IMS | `hw/ims/README.md`, `carrierconfig/`, `apns/`, `props/`, `sepolicy/radio_vendor.te` | Open: 9 permissions kept / 4 removed; RRO not compiled; IMS/radio stack absent |
| Fingerprint | `hw/fingerprint/rro-config-biometric/`, `coloros-fod/*`, `README.md` | Open: sources/props ready; RRO not compiled; not applied |

## 4. Limits and open risks

- **No real boot, no flash, no phone test.** Nothing in this repository proves
  the port boots; hashes and checks prove file/table integrity only.
- **Honest boot probability: ≈0 % (0–2 %)** (revised down from 20–25 %
  after the boot-flow audit). Deterministic hard blocker: Android 17
  `netbpfload` requires kernel ≥ 5.4 (25Q2) / ≥ 5.10 (25Q4), while the v1
  boot kernel is 4.19.325; `bpfloader` fails before `zygote-start`. APEX
  VNDK 30 is statically mountable (key/AVB/manifest verified), and host
  `secilc` compiles the policy (rc 0), but these do not overcome the kernel
  check. No phone boot: runtime SELinux denials, HAL/IMS/fingerprint, FBE
  and APEX mount untested.
- **`secilc` on device** not run (ColorOS 17 policy 202604 + 30.0 mapping +
  Samsung `vendor_sepolicy.cil`/`plat_pub_versioned.cil`); host x86_64
  compilation is OK but ARM64 binary and runtime policy load are unproven.
  Genfs files 202604/202704 fail with host `secilc` 3.12, but init uses
  default 202404 whose file is absent (skipped), so genfs is not on the boot
  path.
- **APEX / linkerconfig**: VNDK 30 APEX in `/system/apex`; signature/key
  (AOSP `com.android.vndk`), AVB `SHA256_RSA4096` + hashtree, manifest version
  1 and `minSdkVersion 36 ≤ 37` verified statically (`reports/VERIF-BOOT-v1.md`).
  Preinstalled APEXes use embedded `apex_pubkey`; no `/system/etc/security/apex`
  is required. Actual ARM64 mount/SELinux access unproven;
  `/system/etc/vndkcorevariant.libraries.txt` absent (warning only).
- **VINTF**: `media.c2` produces no VINTF error (framework `software` and
  vendor `default` live in separate manifests; libvintf 17 does not call HAL
  presence checks). v1 fails `verifyBuildAtBoot` on sepolicy 30.0 and
  vendor-ndk 30 -> logcat + non-blocking "internal problem" dialog; fix script
  ready (`hw/vintf/fix-vintf-check.sh`), not in v1.
- **IMS / radio not integrated**: no AIDL radio on Samsung vendor (HIDL 1.5
  Samsung present), no complete IMS stack; VoLTE/calls not expected to work,
  data unproven.
- **RROs not compiled**: CarrierConfig and fingerprint overlays need `aapt2`
  (absent); FOD geometry and overlayability unknown.
- **Branding**: only `system/build.prop` patched; RRO module not compiled; the
  ColorOS ODM `my_manifest/build.prop` import is lost with the Samsung ODM.
- **dtbo**: Artisan table chosen (not Samsung stock); matching with this kernel
  is reasoned, not tested on a phone.
- **Other untested functions**: display, touch, Wi-Fi, Bluetooth, sound,
  cameras, fingerprint, storage and boot itself were never exercised.
- **Disk**: after cleanup, `/workspace` holds the 6.8 GiB v1 zip plus small
  proofs; `work/super/super.img` is deleted (rebuild with
  `tools/build/make_super.sh`, see `reports/BUILD-super.md` §5).

## 5. Recommended next steps

1. **v1 is not expected to boot** on the v1 kernel: `netbpfload` fails with
   `Android 25Q2 requires kernel 5.4.` before zygote. Matt can still run the
   TWRP test only to confirm the failure/logs, using `docs/INSTALL.md` /
   `INSTALL.fr.md` / `INSTALL.es.md`; keep zip and backups on microSD, Format
   Data first, save `/tmp/recovery.log`.
2. After the test, collect the logs in `docs/FIRST-BOOT-CHECK.md` before any
   reflash (pstore, dmesg, last_kmsg, and logcat if adb works); look for
   `bpfloader-failed`, `NetBpfLoad`, `bpf.progs_loaded`. Do not claim a boot
   without a real phone log.
3. **Prerequisite for any new build**: boot kernel ≥ 5.4 (ideally ≥ 5.10)
   with BPF support, or a proven equivalent backport. No v2 is useful with
   the 4.19.325 kernel; no v2 was built.
4. If a newer kernel becomes available, apply `hw/vintf/fix-vintf-check.sh`
   to remove the cosmetic VINTF log/dialog (not in v1; VNDK 30 and mapping
   30.0 are in v1).
5. Compile and test CarrierConfig and fingerprint RROs; apply FOD props via
   `resetprop` for testing.
6. Integrate Samsung IMS/radio, then evaluate data/calls/VoLTE.
7. Keep the documented `Format Data` path; do not publish boot claims without
   a real phone log.
