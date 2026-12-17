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

This repository does not carry the ArtisanKRNL `boot.img` yet, so no boot image
is built or modified here. To apply the fstab, replace `fstab.exynos990` in the
boot ramdisk with `hw/ref/fstab.exynos990.x1s-artisan` (same method as
`originos7-s20/hw/boot/05-ramdisk-fstab.sh`, but without that port's vivo
init patch, root rc files or `ro.sf.lcd_density=600`). Keep every other ramdisk
entry, the kernel, the second stage and the dtb unchanged.

The `originos7-s20` boot editor is tailored to vivo (non-SAR init patch, vivo
root rc files, density 600); it was not copied here. A ColorOS-specific editor
can be added once the ArtisanKRNL boot image is available to test against.

## Provenance

The base fstab is copied from `originos7-s20`
(`hw/ref/fstab.exynos990.x1s-artisan`, GPL-3.0-or-later). The eight `my_*`
rows are the ColorOS 17 addition.
