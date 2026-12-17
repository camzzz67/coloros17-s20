# Architecture decision: hardware layer and EROFS

Date: 2026-12-16. Status: **decided for the first boot**: use the
`originos7-s20` hardware layer (Samsung `x1s` `vendor`/`odm` + ArtisanKRNL
4.19 + the `originos7-s20` build and install tooling). The `hyperos4-s20`
route (LineageOS 24 + HyOS990) stays as a reserve. No phone was used; no boot
is proven by this page.

## 1. The EROFS question, measured

### 1.1 What ColorOS 17 ships

All kept ColorOS 17 EROFS partitions are 4096-byte block LZ4 images with
`feature_compat=0x7` and `feature_incompat=0x3`
(`lz4_0padding | compr_cfgs/big_pcluster`). Compressed files use on-disk data
layout 3 (`EROFS_INODE_FLAT_COMPRESSION`, compacted indexes). The only
compression algorithm listed is LZ4 (`available_compr_algs=0x1`). `dump.erofs`
1.9.4 prints **"Required upstream Linux kernel version: 5.13"** for the stock
`system`, `system_ext`, `product`, `my_product`, `my_stock`, `my_region` and
`my_manifest` images. Full per-partition values are in
[`reports/measure-erofs.tsv`](../reports/measure-erofs.tsv) and
[`reports/MEASURE.md`](../reports/MEASURE.md) §4.

That "5.13" is the **mainline** minimum for those feature bits, not a statement
about a backported driver in a 4.19 tree. The trees were checked directly.

### 1.2 ArtisanKRNL 4.19 (the `originos7-s20` kernel)

Source: `Android-Artisan/android_kernel_samsung_exynos990`, branch `bpf111`,
commit `0fc53c9a55` (the commit pinned by `originos7-s20`).

- The tree has **`fs/erofs`**, not `drivers/staging/erofs` (the staging path
  returns 404 on this branch). The README comments in `originos7-s20` that
  still speak of the 4.19 staging driver describe a stock 4.19 kernel, not this
  backport.
- `fs/erofs/erofs_fs.h` defines four inode data layouts: 0 plain, 1 legacy
  compression, 2 inline, **3 compression**, and
  `EROFS_ALL_FEATURE_INCOMPAT = LZ4_0PADDING | COMPR_CFGS | BIG_PCLUSTER`
  (mask `0x3`).
- `fs/erofs/super.c` `check_layout_compatibility()` refuses only feature bits
  outside that mask, and `erofs_read_superblock()` calls
  `erofs_load_compr_cfgs()` when the COMPR_CFGS bit is set.
- `fs/erofs/zmap.c` handles both legacy and compacted indexes
  (`compacted_load_cluster_from_disk`, `Z_EROFS_ADVISE_COMPACTED_2B`) and big
  pclusters (`Z_EROFS_ADVISE_BIG_PCLUSTER_1/2`); `decompressor.c` handles
  `lz4_0padding`. The driver logs "EXPERIMENTAL big pcluster feature in use"
  when a big pcluster config is read.
- The pinned kernel config enables `CONFIG_EROFS_FS=y`, `EROFS_FS_ZIP=y`,
  `EROFS_FS_XATTR=y`, `EROFS_FS_SECURITY=y` (and `EROFS_FS_POSIX_ACL=y`,
  `EROFS_FS_PCPU_KTHREAD=y` in the built config). The shipped boot image is
  Linux `4.19.325-cip119-st3-ArtisanKRNL-v5.0.0-stock+`.

So the driver needed to read layout 3 and feature mask `0x3` **is present** in
this 4.19 kernel. Stock ColorOS 17 images are inside what this driver declares
supported (LZ4 only, layout 3, incompat `0x3`). Direct mount is plausible; it
has not been tested on a phone, and the big-pcluster path is marked
experimental by the driver itself.

### 1.3 What `originos7-s20` actually does, and why

- Its build still rebuilds `system`, `system_ext` and `product` with
  `mkfs.erofs -zlz4hc -E legacy-compress --mount-point=... --file-contexts=...`
  (`ci/build9.sh:64`, `ci/make-super.sh:148`, `ci/build7.sh:147`). That writes
  layout 1 and `feature_incompat=0x0` (see `docs/IMAGES.md` §11.1–11.4).
- Its CI guard `tools/erofs-compat/check-system-erofs.sh` +
  `erofs_check_419.py` implements the **stock 4.19 staging driver** rule: it
  refuses layout 3 and any `feature_incompat` other than 0. It would refuse the
  stock ColorOS 17 images (and the stock HyperOS 4 images).
- `originos7-s20` itself notes in `docs/IMAGES.md` §11.3 that its pinned
  kernel accepts all four layouts, and keeps `-E legacy-compress` so that any
  4.19 kernel, including one with only the staging driver, can read the image.
  Its Samsung `vendor`/`odm` are copied byte-for-byte (they carry
  `feature_incompat=0x1`, inside the pinned kernel mask `0x3`; `odm` is skipped
  by the strict guard).

### 1.4 HyOS990 kernel (the `hyperos4-s20` kernel)

Source: `At30c/HyOS990-kernel`, branch `lineage` (LineageOS
`android_kernel_samsung_universal9830` at `97369af7bbd6` + 25 HyOS990
patches).

- The tree has the same `fs/erofs` backport: `erofs_fs.h`, `super.c`, `zmap.c`
  and `decompressor.c` are **byte-identical** to the ArtisanKRNL files
  (SHA-256 compared: `1aa7b00e…`, `335fdcfe…`, `f47afd24…`, `69a69516…`).
  It supports the same layouts 0–3 and mask `0x3`.
- The built image is Linux `4.19.325-cip126-st10` (clang 14.0.6), 43,507,728
  bytes (`hyperos4-s20/docs/VENDOR-CHOICE.md` §4).
- `hyperos4-s20` nonetheless rebuilds HyperOS images with `erofs-utils` 1.8.1
  and `-zlz4hc -E legacy-compress` (`docs/BASE-DECISION.md` §1), and its EROFS
  guard refuses stock HyperOS images (`feature_incompat 0x1`, layout 3). Its
  only boot evidence is the author's report on `y2slte`, not on `x1s`.

### 1.5 Conclusion on EROFS

- There is **no missing EROFS retroport** in either 4.19 kernel: both carry
  the same `fs/erofs` backport with layout 3 and feature mask `0x3`, including
  LZ4, `compr_cfgs` and `big_pcluster`.
- The ColorOS 17 images do not need a newer kernel to be *read* by that
  driver; the "required upstream 5.13" line from `dump.erofs` is only the
  mainline minimum.
- For the first boot the **legacy rebuild is still the safe choice**: rebuild
  every kept ColorOS EROFS partition with `-zlz4hc -E legacy-compress`
  (layout 1, `feature_incompat=0`) using the `originos7-s20` pipeline. This
  avoids the driver's experimental big-pcluster path and satisfies the strict
  EROFS guard without changing it. If a later build confirms stock layout 3
  images mount on the ArtisanKRNL 4.19 kernel, the guard can be aligned with
  the documented kernel mask; it must not be bypassed silently.

## 2. Hardware route comparison

| Criterion | `originos7-s20` route | `hyperos4-s20` route |
|---|---|---|
| Hardware layer | Samsung `x1s` Android 11 `vendor`/`odm`, build `G981BXXSNHYB1` (1,072,431,104 B / 540,672 B) | LineageOS 24.0 `x1s` vendor (2026-12-11) + HyOS990 patches |
| Kernel | ArtisanKRNL 4.19.325-cip119-st3, pinned boot 44,994,560 B | Linux 4.19.325-cip126-st10, 43,507,728 B, boot 46,051,328 B |
| EROFS | `fs/erofs` backport, layouts 0–3, mask `0x3`; legacy rebuild pipeline + guard already scripted | Same `fs/erofs` files, same rules; legacy rebuild also required by its docs |
| x1s-specific work | Device layout, `super` builder, TWRP installer, EROFS guard, camera/VINTF notes, IMS patches and the ColorOS 16 FOD hotfix already analysed for `x1s` (`hw/fingerprint/coloros-fod`, `hw/ims`, `hw/camera`) | y2slte-focused port; `x1s` device config, DTBO, graphics/audio adaptation and SELinux sweep still to do |
| Vendor interface | API 30 vendor + VNDK 30 compatibility work already documented (`docs/VNDK-APEX.md`, `30.0.cil` from the `y2s` reference) | Newer LineageOS vendor; x1s AVB/DTBO/device tables not built yet |
| Boot evidence | **No boot on a phone recorded in the repository** | Author reports boot on `y2slte` only; **no boot on `x1s`** |
| ColorOS precedent | Miguel's ColorOS 16.0.5 `x1s` zip uses Samsung `x1s` vendor (EROFS, `RP1A.200720.012/G981BXXSNHYB1` props) and `odm`, plus a 4.19.325-cip119 kernel with the same EROFS backport config; his thread claims boot on `x1s` (his claim, not verified here) | None for ColorOS |

### Decision

Use the **`originos7-s20` route** for the first ColorOS 17 boot:

1. It is the hardware layer already used by the only public ColorOS port for
   this phone (Miguel's 16.0.5 zip flashes a Samsung `x1s` `vendor` and an
   8 KiB Samsung `odm`; see [`docs/SOURCES.md`](SOURCES.md) §2).
2. It has the most complete `x1s` tooling and hardware work to reuse:
   `super` layout, installer, EROFS rebuild/guard, IMS, camera and ColorOS FOD
   modules.
3. EROFS is not a differentiator: both kernels carry the same backport. The
   first build will use the same legacy rebuild step, so the EROFS result does
   not depend on the vendor choice.
4. The `hyperos4-s20` route needs `x1s`-specific vendor configuration that is
   not ready yet, and its boot evidence is on another S20 model.

The `hyperos4-s20` route stays documented as the fallback if the Samsung
Android 11 vendor blocks Android 17 bring-up (for example a VNDK 30 or SELinux
mapping failure that cannot be resolved).

## 3. Risks and checks before the first boot

- **EROFS**: done for the 11 kept ColorOS EROFS partitions (legacy
  `-zlz4hc -E legacy-compress`, `feature_incompat=0`, EROFS guard OK,
  `fsck.erofs` OK, 0 metadata diffs after the recorded neutralisation; see
  [`reports/rebuild-erofs.tsv`](../reports/rebuild-erofs.tsv)). Samsung
  `vendor`/`odm` are kept unchanged, checked by SHA-256 and `fsck.erofs`; the
  strict staging guard reports FAIL for them as expected (layout 3 /
  `feature_incompat=0x1`), which the ArtisanKRNL `fs/erofs` mask `0x3` accepts.
- **super**: 13 partitions built and verified; full-file SHA-256
  `0e483239…7ecf4a`, margin 533.996 MiB under the cut, then deleted for disk
  space; see [`reports/BUILD-super.md`](../reports/BUILD-super.md).
- **Vendor interface**: ColorOS 17 system provides its own VNDK APEX files;
  verify the API 30 VNDK APEX and the `30.0.cil` compiled mapping against the
  ColorOS policy (not measured yet).
- **Qualcomm/Oplus HAL gap**: ColorOS `vendor`/`odm` are removed and the
  system, system_ext and product parts that bound Qualcomm/Oplus HALs were
  neutralised (11 `.rc` renamed, 5 `.rc` edited, 16 packages, 54 permissions
  and 6 VINTF manifests removed; 13 permissions kept); see
  [`reports/neutralize-applied.tsv`](../reports/neutralize-applied.tsv) and
  [`docs/SUPER-PLAN.md`](SUPER-PLAN.md) §5.
- **Page size**: ColorOS 17 is built for 4 KiB (`ro.product.page_size=4096`,
  max 16384); ArtisanKRNL runs 4 KiB pages (`CONFIG_ARM64_PAGE_SHIFT=12`).
- **Boot image**: ColorOS 17 `boot`/`vendor_boot` (96 MiB each) do not fit the
  S20 `boot` partition (61,865,984 B). The boot image comes from the
  ArtisanKRNL 4.19 build, with the first-stage fstab injected
  (`tools/boot/inject_fstab.py`): local `out/boot.img`, 44,994,560 bytes,
  SHA-256 `95934d91…6115`, header v2/1660, page 2048, 12 cpio records, init
  unchanged; see [`hw/boot/README.md`](../hw/boot/README.md). It is not
  committed and not tested on a phone.
- **No boot proof**: no phone test exists for this port. Miguel's ColorOS 16
  boot report is his own; `originos7-s20` records no boot on a phone either.
