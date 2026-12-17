# Boot first-stage fstab (ArtisanKRNL, x1s)

The first-stage fstab for the ColorOS 17 port is
[`hw/ref/fstab.exynos990.x1s-artisan`](../ref/fstab.exynos990.x1s-artisan).
It is the ArtisanKRNL x1s fstab used by `originos7-s20`, with the eight
ColorOS `my_*` logical partitions added:

| source | mount point | type | fs_mgr flags |
|---|---|---|---|
| `my_product` | `/my_product` | `erofs` | `wait,logical,first_stage_mount` |
| `my_stock` | `/my_stock` | `erofs` | `wait,logical,first_stage_mount` |
| `my_region` | `/my_region` | `erofs` | `wait,logical,first_stage_mount` |
| `my_manifest` | `/my_manifest` | `erofs` | `wait,logical,first_stage_mount` |
| `my_engineering` | `/my_engineering` | `erofs` | `wait,logical,first_stage_mount` |
| `my_heytap` | `/my_heytap` | `erofs` | `wait,logical,first_stage_mount` |
| `my_carrier` | `/my_carrier` | `erofs` | `wait,logical,first_stage_mount` |
| `my_bigball` | `/my_bigball` | `erofs` | `wait,logical,first_stage_mount` |

The existing `system`, `product`, `vendor` and `odm` rows are unchanged.
`system_ext` is added too (the ArtisanKRNL reference fstab has no row for it,
but ColorOS keeps `hwservicemanager` and core services in `system_ext`):

```
system_ext	/system_ext	erofs	ro	wait,logical,first_stage_mount
```

## Applying it

`tools/boot/inject_fstab.py` replaces `fstab.exynos990` in the ArtisanKRNL
boot ramdisk with `hw/ref/fstab.exynos990.x1s-artisan` (same method as
`originos7-s20/hw/boot/05-ramdisk-fstab.sh`, but without that port's vivo
init patch, root rc files or `ro.sf.lcd_density=600`). It keeps every other
ramdisk entry, the kernel, the second stage and the dtb unchanged, then
re-reads the output and checks the header, gzip cpio and hashes:

```sh
python3 tools/boot/inject_fstab.py \
  --boot <boot-ArtisanKRNL-v5.0.0-44994560.img> \
  --fstab hw/ref/fstab.exynos990.x1s-artisan \
  --out out/boot.img
```

Built image (2026-12-17, kept locally as `out/boot.img`, not committed):

| Item | Value |
|---|---|
| Source boot | 44,994,560 B, SHA-256 `3521f615624f182a12c5104c6711f33352ea6ee9857286aca359e75dd9013652` (ArtisanKRNL v5.0.0) |
| Output boot | 44,994,560 B, SHA-256 `95934d91d85ee8361b7fa3cf500c3a1e59dca95a32510e3c25704143e40e6115` |
| Boot partition limit | 61,865,984 B (output fits) |
| Header | version 2, size 1660, page size 2048, ID `db79d1507b649537420fc4ffdde208311d9e0fe2` |
| Kernel | 43,954,192 B, SHA-256 `5c49b6df565315d78c1c37a2ae181426bbb7d60d50e82b5f54dab8ad53c16715` |
| DTB | 340,940 B, SHA-256 `9596875233beaf42706c3427aded6b981f4844e4f05b75ddd5f390c70c51b276` |
| Ramdisk | 693,100 B, SHA-256 `301b51315eb4e024a36f8f6c796efe4657272d92eb46583bd29c4ec9eda07749` |
| cpio records | 12 (`debug_ramdisk`, `dev`, `fstab.exynos990`, `init`, `mnt`, `proc`, `sys` + `.gitkeep`) |
| `init` | unchanged, SHA-256 `cbc52cccb51c35e45936894192d6b8caf0802073b682331eb828c3f84db07032` |
| fstab | 3128 B, SHA-256 `845e429d7a6f7f7aa5899ab5038526985b6d4d89bb9bc41d1541cf8dd56fc538` |
| Auto-verification errors | 0 |

The `originos7-s20` boot editor is tailored to vivo (non-SAR init patch, vivo
root rc files, density 600); it was not copied. The boot image is not tested
on a phone and does not prove that ColorOS 17 boots.

## Provenance

The base fstab is copied from `originos7-s20`
(`hw/ref/fstab.exynos990.x1s-artisan`, GPL-3.0-or-later). The eight `my_*`
rows are the ColorOS 17 addition.
