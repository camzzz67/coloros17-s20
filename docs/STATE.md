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

### 2.9 Déblocage `netbpfload` et v2 (2026-12-17, round suivant)

Rapport (français) : `reports/UNBLOCK-NETBPFLOAD.md`. La v1 était bloquée par
la porte `uname` de `NetBpfLoad` (25Q2 exige 5.4, 25Q4 exige 5.10 ; noyau
4.19.325). Le contre-audit a trouvé un contournement limité et réel, appliqué
dans la v2. **Correction : voir §2.10 — le noyau Artisan falsifiait déjà
`uname` en `5.10.200` pour `netbpfload` ; cette porte n'était pas un arrêt
réel.**

- **Correctif `hw/netbpfload/`** : `libuname510.so` (4 272 B, SHA-256
  `44b1405132215a6e7ac7c380261a61abc90952e082700c6fd00546b7f699fc25`)
  exporte `uname@@LIBC` et remplace seulement `release` par `5.10.199` ;
  `netbpfload_wrap` (1 536 B, SHA-256
  `6664dbee89137b5a957da4582aa3d0150a74c7d648fdab8760a12943962eff9e`)
  est un binaire statique AArch64 étiqueté `bpfloader_exec` qui ajoute
  `LD_PRELOAD` puis exécute le vrai `netbpfload` de l'APEX signé.
  `/system/etc/init/netbpfload.rc` remplace `exec_start bpfloader` par
  `exec_start netbpfload_compat` (mêmes capacités, groupes, `file /dev/kmsg w`,
  `rlimit memlock`, `oneshot`, `reboot_on_failure reboot,bpfloader-failed`).
  L'APEX tethering signé, AVB, `boot.img` et `dtbo.img` ne changent pas. La
  politique SELinux est inchangée (CIL stock restauré, `secilc` hôte rc 0,
  SHA-256 `69ed969e64057eb1067524e3d06f6a0845448a25013cee9cfede92f6385e6e79`).
- **Preuve statique** : source AOSP 17 `NetBpfLoad.cpp` et binaire ColorOS
  (`strings` 25Q2/25Q4/26Q3) ; `REQUIRE` ne sort pas, il pose seulement
  `bad=true` ; avec SDK 37.0, le fake 5.10.199 passe 25Q2 et 25Q4 (le palier
  5.15 n'est pas actif) et satisfait `isLtsKernel()` et `REQUIRE(5,10,199)`.
  Noyau Artisan `bpf111`, commit `0fc53c9a554ec990732c0cdf9cc9e434a15139dd`,
  config : `BPF_SYSCALL=y`, `BPF_JIT=y`, `BPF_JIT_ALWAYS_ON=y`, `BPF_EVENTS=y`,
  `BPF_LSM=y`, `BPF_PRELOAD=y`, `CGROUP_BPF=y`, `NET_CLS_BPF=y`,
  `NET_ACT_BPF=y`, `PERF_EVENTS=y`, `TRACEPOINTS=y`, `FTRACE=y`, `UPROBES=y`,
  `UPROBE_EVENTS=y` ; `KPROBES` et `DEBUG_INFO_BTF` non activés. UAPI : maps
  jusqu'à `INODE_STORAGE` (28, avec RINGBUF 27), prog jusqu'à `SK_LOOKUP`,
  attach jusqu'à `CGROUP_INET_SOCK_RELEASE` (34), 156 helpers, `BPF_BTF_LOAD`
  et kinds BTF ≤ 15. Audit des objets mainline pour `KVER(5,10,199)`/API 3700 :
  `offload.o` (chargeur interne), `test.o`, `clatd.o`, `dscpPolicy.o`
  (0 prog pour 5.10), `netd.o` (19 progs, 35 maps : RINGBUF, SK_STORAGE,
  LRU_HASH, LPM_TRIE, etc.) utilisent des maps/helpers/types supportés ; aucun
  helper ≥ 134 ; `.BTF.ext` `core_relo_len=0` ; `@funcs.o` non chargé sur
  5.10. **Les cinq objets sont obligatoires** : tout échec renvoie 38 après
  20 s et log `CRITICAL FAILURE LOADING BPF PROGRAMS`. Les écritures
  `/proc/sys/net/core/bpf_jit_*` sont autorisées (`proc_bpf` + `bpfloader`,
  ALWAYS_ON accepte 1). Les exécutions suivantes (`uprobestatsbpfload`, puis
  `/system/bin/bpfloader`) restent dans le domaine `bpfloader` et gardent
  `LD_PRELOAD`.
- **Rebuild** : `system.img` 906,612,736 B, SHA-256
  `22f503327b9ab7310ee14f1196a2fcaecc5a19262bdd20758c0333a06e579538`,
  EROFS legacy (`feature_incompat=0`), garde OK, `fsck.erofs` OK, écarts
  label/owner/mode/cap/structure/taille 0. `super.img` 9,382,658,048 B,
  SHA-256 `a14ea625a7bb181f05ddc6081eebf1a144c848f2b5730b2bbd6a50ddfe25763b`,
  `errors: []`, 13 partitions, system offset 1,048,576 / 906,612,736 B
  (1 770 728 secteurs), mêmes marges (514,846,720 B / 490.996 MiB sous la
  coupe, extents jusqu'à 8,867,811,328) ; les 12 autres partitions sont
  inchangées (SHA vérifiés). Zip `ColorOS17-S20-v2.zip` : **7,287,892,916 B**,
  SHA-256 `c640ba7b347f1328837ec74c30f26d377997eb8f21ff1177a1775c5843bd1def`, MD5 `e9223a1b14fc441c14c8004cee63d2d6`, 13 entrées,
  `FLASH-INFO.txt` `VERSION=v2` ; Streaming : **PARTIAL, exit code 3**
  (92 contrôles, `reports/VERIFY-v2.md`) ; installeur :
  **41 passed, 0 failed**. GoFile : <https://gofile.io/d/vTQKguxX> ; release GitHub
  `v2`. La v1 reste inchangée : `ColorOS17-S20.zip`, 7,287,911,598 B, SHA-256
  `e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495`, GoFile
  <https://gofile.io/d/BjciSkyF>.
- **Limites** : rien n'a été flashé ni booté. Le vérificateur BPF 4.19
  rétroporté, `BPF_BTF_LOAD`/libbpf et l'exécution ARM64 ne sont pas testés ;
  TEEGRIS, FBE/Keymaster/`init_user0`, HAL AIDL ColorOS 17 absentes du vendor
  Samsung, SELinux runtime, montage APEX et VINTF cosmétique restent non
  prouvés. `hw/vintf/fix-vintf-check.sh` n'est **pas** appliqué dans la v2.
  Les guides `docs/ROUTE.md`, `docs/INSTALL*.md` et
  `docs/FIRST-BOOT-CHECK.md` restent rédigés pour la v1 (procédure identique,
  remplacer nom/hash par ceux de la v2). Probabilité honnête de boot complet :
  **≈10–15 % (≈12 %)**, estimation et non mesure.

### 2.10 Static BPF 4.19 verification (2026-12-17, later round)

Full report (French): `reports/VERIF-BPF-4.19.md`. Read-only audit; no phone,
flash, rebuild or v3; v1/v2 unchanged.

- Kernel config extracted from `out/boot.img` (`work/audit/kernel-embedded.config`,
  183,327 B, SHA-256 `5276c621…f833`) with `IKCONFIG_PROC=y`; kernel
  `4.19.325-cip119-st3-ArtisanKRNL-v5.0.0-stock+`.
- **Correction to §2.8–§2.9**: `CONFIG_FAKE_UNAME_5_10=y` and `newuname`
  (`work/audit/kernel__sys.c:1262-1292`) already return `5.10.200` for comm
  prefixes `bpfloader`, `netbpfload`, `netd`, `uprobestats`. The v1 `uname`
  stop was not real; the v2 shim (`5.10.199`) is redundant but statically
  compatible. `KernelUtils.h` uses only `uname()` (no `/proc/version`);
  SDK 37.0 = 26Q2 passes 25Q2/25Q4; the 5.15 gate (source 26Q4, binary
  string 26Q3) is inactive at 3700.
- **BPF/BTF/CO-RE**: no `CONFIG_DEBUG_INFO_BTF` (no vmlinux BTF), but
  `BPF_BTF_LOAD` and BTF kinds ≤ `DATASEC` are built with `CONFIG_BPF_SYSCALL=y`
  (`kernel_bpf_Makefile`, `kernel_bpf_btf.c:3736-3749`); all four `.BTF.ext`
  validate with 0 errors (offload 34 func/5765 line, clatd 5/388, dscpPolicy
  1/205, netd 49/6010), all `core_relo_len=0`; libbpf only needs vmlinux BTF
  for CO-RE/externs/struct_ops/LSM/TRACING (`aosp_libbpf.c:3391-3425`), none
  present. All selected maps (including backported DEVMAP_HASH, RINGBUF,
  SK_STORAGE, `BPF_F_MMAPABLE`), prog types, attach types and 27 helpers are
  present in Artisan 4.19 sources with non-GPL protos (e.g.
  `bpf_skb_change_proto_proto`, `net_core_filter.c:3412-3419`). All five
  mainline objects (`offload.o`, `test.o`, `clatd.o`, `dscpPolicy.o`,
  `netd.o`) are mandatory; `@funcs.o` is not loaded (`kver<6.6.118`). No
  concrete limited fix or second hard stop found; verifier/BTF/libbpf ARM64
  runtime remains unproven.
- **Init waits**: `wait_for_prop` is global and has no timeout
  (`init_init.cpp:1304` skips all `ExecuteOneCommand` while waiting). Vendor
  `on post-fs` waits `vendor.tzdaemon Ready` and `vendor.tzts_daemon Ready`
  (`teegris_v4.rc:7,11`, `init.exynos990.rc:386,390`) block late-fs,
  post-fs-data, load-bpf-programs and zygote-start if TEEGRIS fails; TEEGRIS
  config (`TEEGRIS_VERSION=4`, `TZDEV`, `TZLOG`, `TZDEV_BOOST`, `TZIRS`,
  `SAMSUNG_TUI`) and vendor binaries are present, runtime unproven. Other
  waits (`apexd.status`, `keystore.module_hash.sent`, `odsign.*`,
  `ro.casefolding.adjusted`, `hwservicemanager.ready`, `init_user0`) are
  probable/conditional per report.
- **Decision**: no concrete limited fix, **no v3**. Probability revised
  modestly from 10–15% (≈12%) to **≈12–18% (≈15%)**, estimate not
  measurement; v1/v2 unchanged.

### 2.11 Static TEEGRIS verification (2026-12-17, later round)

Full report (French): `reports/VERIF-TEEGRIS.md`. Read-only audit; no phone,
flash, rebuild or v3; v1/v2/boot unchanged (DTBO Artisan not locally present).

- **Chain present and statically coherent**: `tzdaemon`, `tzts_daemon`,
  `libteecl`, Keymaster 4.0/strongbox services and `/vendor/tee` (30 files,
  16,150,425 B incl. KEYMST) plus `.rc`, `ueventd`, property contexts and
  SELinux rules are present; only debug `/vendor/bin/tz_message_receiver` is
  absent (no wait). Artisan has `TZDEV=y`, `TZLOG=y`, `TZIRS=y`,
  `TZDEV_BOOST=y`, `TEEGRIS_VERSION=4`, `SAMSUNG_TUI=y`; sources create
  `tzdev`, `tziwsock`, `tziwshmem`, and `tuihw` (TUI, not legacy `TZTUI`).
  `TZ_NWFS`, `TZ_SCMA`, `TZDEV_DEPLOY_TZAR`, `HERMES` are optional.
- **No hard stop visible**: `tzdaemon` sets `vendor.tzdaemon=Ready`
  (xrefs 0x66c8/0x66cc), `tzts_daemon` sets `vendor.tzts_daemon=Ready`
  (xrefs 0x2cac/0x2cb0); vendor `on post-fs` waits both
  (`init.exynos990.rc:386,390`, `teegris_v4.rc:7,11`). SELinux allows
  property sets (CIL 13452/13491/16091), transitions
  (16134-16138/13478-13482), devices/data/efs; `/vendor/tee` is readable via
  platform generic `base_typeattr_241 vendor_file_type` rule
  (`plat_sepolicy.cil:85618,24524,24529`, vendor CIL 793). Absent
  `/proc/iccc_ready` write is ignored (`do_write`/`ErrorIgnoreEnoent`); no
  ColorOS 17 property rename/conflict. Runtime execution unproven.
- **Keymaster/keystore2**: `libkeymaster_helper.so` `nwd_tz_open` references
  `%vendor.tzts_daemon`, `Ready`, `KEYMST` and `TEEC_OpenSession`; `keystore2`
  is `critical window=0` and logs `No TEE KeyMint implementation found!` /
  `Terminating due to failure to set keystore.module_hash.sent property,
  blocking boot:`. Keymaster 4.0 compat works only if the HAL connects;
  `keystore.module_hash.sent` (`init.rc:1666`) is a second global wait.
- **Proof**: without `Ready`, pre-zygote block is certain (global waits, no
  timeout). With fake `Ready`, boot is not proven impossible but not safe:
  Keymaster/StrongBox/keystore2 cannot serve without TEE, keystore2 is
  critical and FBE keys/fingerprint/gatekeeper/Proca fail; `init_user0` still
  runs (fstab has no FBE). No safe limited bypass (vendor_init SELinux does
  not allow setting the two TEEGRIS props; vendor rc edits outside system-only
  scope; no name/config mismatch).
- **Decision**: no limited fix, **no v3**. Probability revised modestly from
  ≈12–18% (≈15%) to **≈15–22% (≈18%)**, estimate not measurement; v1/v2
  unchanged. End of useful static checks; next step is Matt's v2 test with
  logs.

### 2.12 Boot log collection and triage kit (2026-12-17, later round)

Documentation and offline tools only; no zip, release, image or phone change.

- **Collection**: `tools/device/collect-boot-logs.sh` runs in TWRP (Terminal or
  `adb push` + `adb shell sh`), read-only on partitions, and writes only under
  `/sdcard/ColorOS17-logs/`. It copies `/sys/fs/pstore/*` first, then
  `/proc/last_kmsg`, `/tmp/recovery.log`, `dmesg`, `logcat -b all -d` when
  available, full `getprop` plus the §5.3 keys (15 keys including
  `vendor.tzdaemon`, `vendor.tzts_daemon`, `vendor.TEEGRIS.loaded`,
  `init.svc.*`, `keystore.module_hash.sent`, `bpf.progs_loaded`,
  `sys.boot_completed`, `ro.crypto.state`), and
  `/sys/fs/bpf/netd_shared/mainline_done`. Missing items get `.absent` markers;
  an empty pstore gets `EMPTY.txt`. No `dd`, `mount`, `setprop` or flash.
- **Triage**: `tools/device/triage-boot.py` (stdlib only, read-only) reads the
  folder and returns facts, ranked probable cause(s) with the exact evidence
  line (`file: line`), and one next action (text or `--json`). Covered cause
  ids: `netbpfload_compat` (`bpf.progs_loaded`), `teegris_wait_for_prop`,
  `keymaster_keystore_teegris`, `fbe_data_crypto` (`ro.crypto.state`),
  `selinux_avc` (blocking vs minor), `vintf_compat` (sepolicy/VNDK, known
  cosmetic in v2 so medium certainty at most), `super_mount`,
  `zygote_framework`, `no_usable_log`; `boot_completed` and `undetermined`
  statuses also exist. TWRP `getprop`/`dmesg`/`logcat`/`recovery.log` are
  excluded from failed-boot diagnosis (pstore/last_kmsg remain evidence),
  properties are context-only when `ro.twrp.boot=1`, `.gz`/`.enc.z` pstore
  files are decompressed, and `__mount(...)` results plus `recovery.log`
  readback errors are parsed.
- **Tests**: `tools/device/test-triage-boot.py` has 16 offline synthetic tests
  (14 triage fixtures covering each cause, TWRP-context exclusion,
  `boot_completed` and recovery readback; 2 collection-script checks). All
  pass; no real phone log exists yet.
- **Guide**: `docs/BOOT-LOG-KIT.md` (English, short: TWRP capture, triage
  commands, causes, what to send). v2 zip and releases unchanged.

## 3. Fixes status

| Area | Files | Status |
|---|---|---|
| VINTF | `hw/vintf/compatibility_matrix.4.xml`, `install-matrix4.sh`, `fix-vintf-check.sh`, `README.md` | Matrix4 in v1/v2; `fix-vintf-check.sh` (sepolicy 30.0 + vendor-ndk 30) still **not** in v2; cosmetic log/dialog remains; untested at boot |
| VNDK 30 | `hw/vndk/fetch.sh`, `pdl.py`, `install-apex.sh`, `README.md` | Applied in v1/v2: APEX in `/system/apex/`; signature/key/AVB/metadata verified statically (`reports/VERIF-BOOT-v1.md`); runtime mount untested |
| Kernel / BPF | `hw/netbpfload/*`, `out/boot.img` (ArtisanKRNL 4.19.325) | **v2**: signed tethering APEX untouched; static `bpfloader_exec` wrapper + `LD_PRELOAD` `uname` shim reports `5.10.199`; no SELinux policy change. Statically credible; BPF verifier/BTF/libbpf runtime and mandatory 5 mainline objects unproven |
| SELinux | `hw/sepolicy/mapping/30.0.cil.b64`, `30.0.compat.cil`, `unpack.sh`, `install-mapping.sh`, `README.md` | Mapping 30.0 in `system`; policy compiles off-device with host `secilc` 3.12 (rc 0); on-device ARM64 `secilc` not run |
| Branding | `hw/ui/branding/module/*`, `apply-branding.sh`, `README.md`, `hw/ui/props/01-branding-coloros17.prop` | `system/build.prop` patched; RRO module not compiled |
| IMS | `hw/ims/README.md`, `carrierconfig/`, `apns/`, `props/`, `sepolicy/radio_vendor.te` | Open: 9 permissions kept / 4 removed; RRO not compiled; IMS/radio stack absent |
| Fingerprint | `hw/fingerprint/rro-config-biometric/`, `coloros-fod/*`, `README.md` | Open: sources/props ready; RRO not compiled; not applied |

## 4. Limits and open risks

- **No real boot, no flash, no phone test.** Nothing in this repository proves
  the port boots; hashes and checks prove file/table integrity only.
- **Log kit not tested on a real capture**: the collection script and triage
  are verified by static checks and synthetic fixtures only. Real TWRP pstore
  availability, TWRP `getprop`/`dmesg` semantics and regex coverage on a real
  ColorOS 17 v2 log remain unproven.
- **Honest boot probability: ≈15–22 % (≈18 %)** for complete boot to Android.
  Estimate, not measurement. §2.10 showed `CONFIG_FAKE_UNAME_5_10=y`
  (the v2 shim is redundant but compatible) and no BTF/CO-RE hard stop;
  §2.11 found TEEGRIS complete/coherent statically with no hard stop and no
  safe bypass. BPF chain ≈85–90 %; remaining boot after BPF (TEEGRIS/
  Keymaster/keystore2 runtime, `init_user0`, missing AIDL HALs, SELinux
  runtime, APEX mount, VINTF cosmetic) ≈18–25 %. See
  `reports/VERIF-BPF-4.19.md` and `reports/VERIF-TEEGRIS.md`.
- **Mandatory mainline BPF objects / verifier**: `offload.o`, `test.o`,
  `clatd.o`, `dscpPolicy.o` and `netd.o` are all mandatory; any failure in
  the Artisan 4.19 BPF verifier, `BPF_BTF_LOAD` or libbpf returns 38 after a
  20 s wait, logs `CRITICAL FAILURE LOADING BPF PROGRAMS` and triggers
  `reboot_on_failure`. Static audit (§2.10) found the five objects
  statically compatible (maps/types/helpers/BTF kinds backported, `.BTF.ext`
  valid, no CO-RE, no vmlinux BTF needed), but nothing was executed on ARM64.
- **TEEGRIS / `tzdaemon`**: vendor `on post-fs` waits for
  `vendor.tzdaemon Ready` then `vendor.tzts_daemon Ready`; binaries, 30 TAs,
  `.rc`, ueventd permissions, property contexts, SELinux rules and Artisan
  `TZDEV`/`TZLOG`/`TZIRS`/`TEEGRIS_VERSION=4`/`SAMSUNG_TUI` (incl.
  `/dev/tuihw`) are present and coherent. No hard stop statically, but
  runtime TEE/SELinux is unproven; the global uncompromising wait blocks
  late-fs, post-fs-data, netbpfload and zygote-start if it fails. Faking
  `Ready` is unsafe: Keymaster 4.0/StrongBox/`keystore2` need TEE, keystore2
  is critical and `keystore.module_hash.sent` still blocks
  (`reports/VERIF-TEEGRIS.md`).
- **FBE / Keymaster / `init_user0`**: fstab has no `fileencryption=` /
  `metadata_encryption=` (FBE not enabled), but `init_user0` still runs;
  Keymaster 4.0 HIDL and `keystore2` compat are present, yet
  `libkeymaster_helper.so` needs `tzts_daemon=Ready` and a TEE session for
  `KEYMST`; keystore2/Keymaster/`init_user0`/CE-DE remain unproven. An error
  here blocks boot.
- **Missing ColorOS 17 AIDL HALs in Samsung vendor**: `audio.core`,
  `composer3`, `allocator`, `camera.provider`, `sensors`, `keymint`,
  `health`/`power`; VINTF HAL checks are disabled by the empty matrix, so not
  a pre-zygote stop, but display/audio/camera/sensors runtime is exposed.
- **`secilc` on device** not run (ColorOS 17 policy 202604 + 30.0 mapping +
  Samsung `vendor_sepolicy.cil`/`plat_pub_versioned.cil`); host x86_64
  compilation is OK (v2 policy identical to v1, rc 0 passed), but ARM64
  binary, enforcing load and runtime denials are unproven. Genfs files
  202604/202704 fail with host `secilc` 3.12, but init uses default 202404
  whose file is absent (skipped), so genfs is not on the boot path.
- **APEX / linkerconfig**: VNDK 30 APEX in `/system/apex`; signature/key
  (AOSP `com.android.vndk`), AVB `SHA256_RSA4096` + hashtree, manifest version
  1 and `minSdkVersion 36 ≤ 37` verified statically (`reports/VERIF-BOOT-v1.md`).
  Preinstalled APEXes use embedded `apex_pubkey`; no
  `/system/etc/security/apex` is required. Actual ARM64 mount/SELinux access
  unproven; `/system/etc/vndkcorevariant.libraries.txt` absent (warning only).
- **VINTF cosmetic**: v2 does not apply `hw/vintf/fix-vintf-check.sh`;
  `verifyBuildAtBoot` on sepolicy 30.0 and vendor-ndk 30 can still produce
  logcat `Vendor interface is incompatible` and the non-blocking "internal
  problem" dialog. `media.c2` produces no VINTF error.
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
- **Disk**: after cleanup, `/workspace` holds the v1 zip, the v2 zip and small
  proofs; `work/super/super.img` is deleted after verification (rebuild with
  `tools/build/make_super.sh`, see `reports/BUILD-super.md` §5).

## 5. Recommended next steps

1. **Matt tests v2 in TWRP** with `ColorOS17-S20-v2.zip` after checking size,
   SHA-256 and MD5, keeping the zip and backups on microSD. `Format Data` is
   mandatory before the first flash. Save `/tmp/recovery.log` before reboot.
2. Collect the logs with `docs/BOOT-LOG-KIT.md`: push
   `tools/device/collect-boot-logs.sh` in TWRP, run it before any reboot
   (read-only, writes `/sdcard/ColorOS17-logs/`), then run
   `python3 tools/device/triage-boot.py <folder>` on the PC. It covers
   `/tmp/recovery.log`, pstore/`last_kmsg`, TWRP dmesg/logcat/getprop, the
   §5.3 properties and `netd_shared/mainline_done`; see
   `reports/UNBLOCK-NETBPFLOAD.md` §6.3, `reports/VERIF-TEEGRIS.md` §5.3 and
   `docs/FIRST-BOOT-CHECK.md` for key lines if adb works in Android (`logcat
   -b all -d`, `getprop`, `dmesg` into a separate folder).
3. Review `reports/VERIF-BPF-4.19.md` and `reports/VERIF-TEEGRIS.md` (no v3;
   v2 unchanged). If v2 stops at `bpfloader-failed`, use BPF logs; if BPF
   passes, use TEEGRIS/Keymaster logs to see whether `Ready` and
   `keystore.module_hash.sent` pass, then focus on SELinux denials and missing
   AIDL HALs.
4. Apply `hw/vintf/fix-vintf-check.sh` in a later build to remove the
   cosmetic VINTF log/dialog (not in v1 or v2); VNDK 30 and mapping 30.0 are
   in v2.
5. Compile and test CarrierConfig and fingerprint RROs; apply FOD props via
   `resetprop` for testing.
6. Integrate Samsung IMS/radio, then evaluate data/calls/VoLTE.
7. Keep the documented `Format Data` path; do not publish boot claims without
   a real phone log.
