# EROFS compatibility guard (Linux 4.19)

Copied from `camzzz67/originos7-s20` (`tools/erofs-compat/` and
`kernel/config/erofs.config`, GPL-2.0) to check that a rebuilt ColorOS image
can be read by the ArtisanKRNL 4.19 `fs/erofs` backport.

| File | Source | Local change |
|---|---|---|
| `check-system-erofs.sh` | `originos7-s20/tools/erofs-compat/check-system-erofs.sh` | none |
| `erofs_check_419.py` | `originos7-s20/tools/erofs-compat/erofs_check_419.py` | `mmap` the image instead of reading it into RAM; checks unchanged |
| `kernel-4.19-erofs.config` | `originos7-s20/kernel/config/erofs.config` | none |

Usage:

```sh
sh tools/erofs-compat/check-system-erofs.sh <image> tools/erofs-compat/kernel-4.19-erofs.config
```

Exit 0 means the image format matches the 4.19 kernel config. All 11 rebuilt
ColorOS images passed with `feature_incompat=0`; see
[`reports/rebuild-erofs.tsv`](../../reports/rebuild-erofs.tsv).
