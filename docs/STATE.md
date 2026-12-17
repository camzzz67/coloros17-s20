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

## 3. Fixes status

| Area | Files | Status |
|---|---|---|
| VINTF | `hw/vintf/compatibility_matrix.4.xml`, `install-matrix4.sh`, `README.md` | Applied in `system` (and v1 zip); untested at boot |
| VNDK 30 | `hw/vndk/fetch.sh`, `pdl.py`, `install-apex.sh`, `README.md` | Applied: APEX in `/system/apex/`; untested at boot |
| SELinux | `hw/sepolicy/mapping/30.0.cil.b64`, `30.0.compat.cil`, `unpack.sh`, `install-mapping.sh`, `README.md` | Mapping 30.0 in `system`; on-device `secilc` compilation **not tested** |
| Branding | `hw/ui/branding/module/*`, `apply-branding.sh`, `README.md`, `hw/ui/props/01-branding-coloros17.prop` | `system/build.prop` patched; RRO module not compiled |
| IMS | `hw/ims/README.md`, `carrierconfig/`, `apns/`, `props/`, `sepolicy/radio_vendor.te` | Open: 9 permissions kept / 4 removed; RRO not compiled; IMS/radio stack absent |
| Fingerprint | `hw/fingerprint/rro-config-biometric/`, `coloros-fod/*`, `README.md` | Open: sources/props ready; RRO not compiled; not applied |

## 4. Limits and open risks

- **No real boot, no flash, no phone test.** Nothing in this repository proves
  the port boots; hashes and checks prove file/table integrity only.
- **Honest boot probability: low, about 10–15 %** (reasoned estimate). Samsung
  API 30 vendor/ODM grafted on ColorOS 17 framework, SELinux policy not compiled
  with `secilc`, HAL/IMS/fingerprint not validated, no runtime feedback.
- **`secilc` on device** not run (ColorOS 17 policy 202604 + 30.0 mapping +
  Samsung `vendor_sepolicy.cil`/`plat_pub_versioned.cil`): failure stops `init`
  before framework.
- **APEX / linkerconfig**: VNDK 30 APEX in `/system/apex` and
  `ro.vndk.version=30` from Samsung vendor; mount and linkerconfig links
  unproven.
- **`media.c2`**: framework instance `software` vs Samsung vendor `sec_c2`;
  cross-VINTF check may log an error at boot; nothing was removed (documented in
  `reports/APPLIED.md`).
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

1. Run `secilc` off-device (ColorOS policy + 30.0 mapping + Samsung vendor
   policy) and fix errors before any boot attempt.
2. First phone boot only when requested: check `/apex/com.android.vndk.v30`,
   `checkvintf`, `dmesg`, `logcat -b all` (`avc: denied`, `vintf`, `media.c2`),
   About phone branding, camera, radio, fingerprint.
3. Compile and test CarrierConfig and fingerprint RROs; apply FOD props via
   `resetprop` for testing.
4. Integrate Samsung IMS/radio, then evaluate data/calls/VoLTE.
5. Keep the documented `Format Data` path; do not publish boot claims without
   a real phone log.
