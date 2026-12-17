# `super.img` build and verification — ColorOS 17 for Galaxy S20 (`x1s`)

Date: 2026-12-17. Status: **13 logical partitions built and verified in a
9,382,658,048-byte `super.img`; the image was deleted right after verification
to restore the 2 GiB free-space floor.** No phone was used; no flash was
performed, and no boot is proven by this report.

## 1. Build inputs

- 11 ColorOS 17 partitions rebuilt in legacy EROFS (`mkfs.erofs -zlz4hc -E
  legacy-compress`, `feature_incompat=0`), neutralised where applicable:
  sizes and SHA-256 in [`rebuild-erofs.tsv`](rebuild-erofs.tsv), removals in
  [`neutralize-applied.tsv`](neutralize-applied.tsv).
- `vendor` and `odm`: Samsung `x1s` `G981BXXSNHYB1` EROFS images from
  `originos7-s20`, copied unchanged, SHA-256 checked before and after the
  write (`1c08aef3…c321a2` and `3036ebe2…c3c8fdad`).
- `lpmake` command used (same `originos7-s20` budget method):

```sh
lpmake --device super:9437184000 \
  --metadata-size 65536 --super-name super --metadata-slots 2 \
  --group group_basic:9432989696 \
  --partition system:readonly:853073920:group_basic \
  --partition system_ext:readonly:985088000:group_basic \
  --partition product:readonly:161026048:group_basic \
  --partition vendor:readonly:1072431104:group_basic \
  --partition odm:readonly:540672:group_basic \
  --partition my_product:readonly:3045736448:group_basic \
  --partition my_stock:readonly:2623320064:group_basic \
  --partition my_region:readonly:72994816:group_basic \
  --partition my_manifest:readonly:372736:group_basic \
  --partition my_engineering:readonly:20480:group_basic \
  --partition my_heytap:readonly:4096:group_basic \
  --partition my_carrier:readonly:4096:group_basic \
  --partition my_bigball:readonly:4096:group_basic \
  --output super.img
```

The image was cut to **9,382,658,048 bytes** (device `9,437,184,000` − 52 MiB
`54,525,952`). `lpmake` allocated the three neutralised partitions at their
pre-neutralisation rebuilt sizes: `system` +4,096 B, `system_ext`
+8,572,928 B and `product` +4,096 B. The final EROFS images are smaller; the
difference is zero padding inside the logical partition ("padding bytes" in
the table), verified all-zero. `fill_super.py` writes only the image bytes and
checks the read-back SHA-256.

## 2. Final partition layout (read back from `lpdumps`)

| Partition | Offset (bytes) | Partition size (bytes) | EROFS image size (bytes) | Padding (bytes) | SHA-256 of image bytes |
|---|---:|---:|---:|---:|---|
| `system` | 1,048,576 | 853,073,920 | 853,069,824 | 4,096 | `f5fcb5f34edbe8c7f0cc727bd00b8945b69216185cb433f3615e1c26dbe843c7` |
| `system_ext` | 854,589,440 | 985,088,000 | 976,515,072 | 8,572,928 | `fb5e9a8fc63f22c21550a16dd681548b53ade1d4a2739f3179610aeb895a667f` |
| `product` | 1,840,250,880 | 161,026,048 | 161,021,952 | 4,096 | `367c222a2ede388f167d165568c018863b0a85d4cd80ae9cfcef11b0e9721b06` |
| `vendor` | 2,001,731,584 | 1,072,431,104 | 1,072,431,104 | 0 | `1c08aef3b437d3b0356b958285d6960f85aa331015ad7a425d754dea48c321a2` |
| `odm` | 3,074,424,832 | 540,672 | 540,672 | 0 | `3036ebe2d5265e24296e4b05bdcd043ae3372d85490efe3be1755d3263c8fdad` |
| `my_product` | 3,075,473,408 | 3,045,736,448 | 3,045,736,448 | 0 | `b5885e0f137d11919192a039f4c4f535174226a4579004350fe20814f82b362c` |
| `my_stock` | 6,121,586,688 | 2,623,320,064 | 2,623,320,064 | 0 | `fc1fdb3e0708cba1af22a58421070b9495cbb013b7458a5ce0e8cff6e2de905a` |
| `my_region` | 8,745,123,840 | 72,994,816 | 72,994,816 | 0 | `b757fe794178581de5458feab9d4c531eb5f1c19d61f33a27fa2f5af431cc50b` |
| `my_manifest` | 8,818,524,160 | 372,736 | 372,736 | 0 | `55b330ce9e794ed032f40073e922601053a7a2481d5569488437d68bf3fca776` |
| `my_engineering` | 8,819,572,736 | 20,480 | 20,480 | 0 | `7a3ffe321463acf37745ae39a7291253f10a7aebd4917a11cdbcb74a18cce5d0` |
| `my_heytap` | 8,820,621,312 | 4,096 | 4,096 | 0 | `a194e358c75a4c9cd16549386cbb765ae9d408020d05a90b9ff5216fe9cd4d81` |
| `my_carrier` | 8,821,669,888 | 4,096 | 4,096 | 0 | `6587ed1ecbdae9aa424ae73fc0b6beda386a8e55a89f3439a2c6a4638bcd65e7` |
| `my_bigball` | 8,822,718,464 | 4,096 | 4,096 | 0 | `909451eb179aae86432ff979214a817f12bb941a66f50d143aa5b087e8ffc700` |

Sum of EROFS image bytes: **8,806,035,456 B (8,398.09 MiB)**. Sum of allocated
partition sizes: **8,814,616,576 B (8,406.27 MiB)**. Last extent end:
**8,822,722,560 B** (offset + size of `my_bigball`), including the 1 MiB
metadata offset and 4 KiB/1 MiB alignment gaps.

## 3. Verification results

Command: `python3 tools/build/verify_super.py --super super.img --lpdumps
lpdumps-final.txt --expected expected.json --out verify.json`.

- `lpdumps` re-read from the final file: **13 partitions** in the expected
  order (`system`, `system_ext`, `product`, `vendor`, `odm`, `my_product`,
  `my_stock`, `my_region`, `my_manifest`, `my_engineering`, `my_heytap`,
  `my_carrier`, `my_bigball`), one linear extent each, no overlap, all
  extents before the cut.
- Block device `super`: size **9,437,184,000 B**; group `group_basic` maximum
  **9,432,989,696 B**; metadata 65,536 B × 2 slots.
- `super.img` size: **9,382,658,048 B**; full-file SHA-256:
  **`0e483239f53d1d22685c9e45005f2658fc67eab48a106a35d69ff5ec967ecf4a`**.
- **Margin:** last extent end 8,822,722,560 B → **559,935,488 B (533.996 MiB)**
  under the 9,382,658,048 B cut, **614,461,440 B (585.996 MiB)** under the
  9,437,184,000 B device. Required margin is 52 MiB (54,525,952 B): **OK**.
  If only the final EROFS image bytes are counted, the theoretical margin is
  576,622,592 B (549.91 MiB).
- **Every partition extent** starts with the EROFS magic `e2e1f5e0` at offset
  1024, hashes to the expected SHA-256 above (read back from `super.img`), and
  has all-zero padding where the partition is larger than its image.
- **Last non-zero byte:** the last non-zero data byte of the file is at offset
  **8,822,720,746** (inside the `my_bigball` extent, last extent). The final
  byte of the file at offset 9,382,658,047 is `0x00`: the 559.9 MB between the
  last extent and the 52 MiB cut is zero-filled safety margin (sparse holes).
- `verify_super.py` errors: **none**.

The build/check pipeline is in `tools/build/rebuild_one.py`,
`tools/build/fill_super.py` and `tools/build/verify_super.py`. Rebuilding the
same tree gives images with identical file/metadata/xattr checks and sizes,
but not always the same SHA-256 byte-for-byte (mkfs UUID/time): the hashes
above are the final images actually written into `super.img` and read back.

## 4. Disk space and cleanup

The final `super.img` occupies about 8.4 GiB of allocated blocks on `/`
(9,382,658,048 bytes logical, sparse holes for zero regions). During the last
fills and verification, `/` had only **1.5 GiB free** (total 9.8 GiB), below
the 2 GiB floor. `super.img` was therefore deleted immediately after
verification; `/` returned to 9.7 GiB free and `/workspace` to 7.8 GiB free.
All trees, stock images and intermediate files were deleted. Keeping
`super.img` with at least 2 GiB free requires about **10.5 GiB free** (8.4 GiB
allocated super + 2 GiB) on a single filesystem, or 9.38 GB logical + 2 GiB
on a non-sparse copy; the current `/` (9.75 GiB total) cannot hold both.
