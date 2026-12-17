# `super.img` build and verification — ColorOS 17 for Galaxy S20 (`x1s`)

Date: 2026-12-17. Status: **13 logical partitions built and verified in a
9,382,658,048-byte `super.img`; this build includes the applied `system`
fixes (VNDK 30 APEX, VINTF matrix 4, SELinux mapping 30.0, branding) and the
standard liblp metadata correction described in §1.1.** The 13-partition
image was packed into the v1 zip `ColorOS17-S20.zip` (section 5) and then
deleted from `work/` to free disk; it can be rebuilt with
`tools/build/make_super.sh`. No phone was used, no flash was performed and no
boot is proven by this report. This build supersedes the earlier
`0e483239…7ecf4a` image (old `system` 853,069,824 B) and the intermediate
`64b0139b…` file (compact metadata layout, superseded by the corrected
`5def862d…` image).

## 1. Build inputs

- 12 ColorOS 17 partitions rebuilt in legacy EROFS (`mkfs.erofs -zlz4hc -E
  legacy-compress`, `feature_incompat=0`), neutralised where applicable:
  sizes and SHA-256 in [`rebuild-erofs.tsv`](rebuild-erofs.tsv), removals in
  [`neutralize-applied.tsv`](neutralize-applied.tsv).
  - `system` was rebuilt with the fixes described in
    [`APPLIED.md`](APPLIED.md): `com.android.vndk.v30.apex` in
    `/system/apex`, empty VINTF compatibility matrix `level="4"`, SELinux
    mapping `30.0.cil`/`30.0.compat.cil`, and branding in
    `system/build.prop`; the existing neutralisation was kept.
  - `my_stock` was rebuilt trimmed (5 `del-app` packages removed);
    `system_ext` and `product` were neutralised; the other 9 ColorOS
    partitions were rebuilt unchanged.
  - `tools/build/rebuild_one.py` now captures the `meta` command output
    through a pipe to avoid a fakeroot inode collision on a regular-file
    stdout; image contents are unchanged.
- `vendor` and `odm`: Samsung `x1s` `G981BXXSNHYB1` EROFS images from
  `originos7-s20`, copied unchanged, SHA-256 checked before and after the
  write (`1c08aef3…c321a2` and `3036ebe2…c3c8fdad`).
- `lpmake` command used (exact EROFS image sizes as partition sizes):

```sh
lpmake --device super:9437184000 \
  --metadata-size 65536 --super-name super --metadata-slots 2 \
  --group group_basic:9432989696 \
  --partition system:readonly:906604544:group_basic \
  --partition system_ext:readonly:976515072:group_basic \
  --partition product:readonly:161021952:group_basic \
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
`54,525,952`). All partitions are allocated at their exact image size, so
there is **zero padding** inside every partition; `fill_super.py` writes the
image bytes and checks the read-back SHA-256.

### 1.1 Standard liblp metadata correction

`lpmake` invoked without `--image` (the table-only call above) writes a compact
layout with the geometry at offset 0 and the header at offset 4096. Android
liblp and the installer scripts require the standard layout: 4096 reserved
zero bytes, primary and backup geometry at 4096 and 8192, then two 65,536-byte
metadata slots at 12288 and 77824. Partition extents start at 1 MiB in both
layouts and were not changed. `tools/build/normalize-super-meta.py` rebuilt the
first 1 MiB from the compact metadata (validating the geometry, header and
tables checksums, writing two geometry copies and two slot copies); the 13
partition extents were verified again with `verify_super.py` (all partition
SHA-256 read-back checks pass, `errors: []`). `tools/build/make_super.sh` runs
this normalizer automatically. The earlier compact file
(`64b0139b…e6d6b`) is superseded and must not be used.

## 2. Final partition layout (read back from `lpdumps`)

| Partition | Offset (bytes) | Partition size (bytes) | EROFS image size (bytes) | Padding (bytes) | SHA-256 of image bytes |
|---|---:|---:|---:|---:|---|
| `system` | 1,048,576 | 906,604,544 | 906,604,544 | 0 | `f5e2b439f6f0a79e18f858e0a493bd1beb06bb8dcc2233160082eb74620ccb8f` |
| `system_ext` | 908,066,816 | 976,515,072 | 976,515,072 | 0 | `5b05970e5401ac749442172f7bba11f6e1181c702e7b2a9e8b5fb662405bab8c` |
| `product` | 1,885,339,648 | 161,021,952 | 161,021,952 | 0 | `80db3b93b7675d865a0f6d309905bd0d13d7c866e4c735989d250088cb363a2d` |
| `vendor` | 2,046,820,352 | 1,072,431,104 | 1,072,431,104 | 0 | `1c08aef3b437d3b0356b958285d6960f85aa331015ad7a425d754dea48c321a2` |
| `odm` | 3,119,513,600 | 540,672 | 540,672 | 0 | `3036ebe2d5265e24296e4b05bdcd043ae3372d85490efe3be1755d3263c8fdad` |
| `my_product` | 3,120,562,176 | 3,045,736,448 | 3,045,736,448 | 0 | `577bbd84c4d8074d224e94f61cf4b8d89b0d2f5116d667abf4f2455a1d940a19` |
| `my_stock` | 6,166,675,456 | 2,623,320,064 | 2,623,320,064 | 0 | `b490fb043ad7bc34f477565d5349482c175c2cb76ae6b3d7f506e6296bac9e47` |
| `my_region` | 8,790,212,608 | 72,994,816 | 72,994,816 | 0 | `ac250cd67b3cea8b889cbf261dac4ce06e681ea67e7e4c83b0e2b4aebad682c8` |
| `my_manifest` | 8,863,612,928 | 372,736 | 372,736 | 0 | `908dfa4e2d619e50b3c6e043307c2a59dde9b87d5c66ed589062ab9d849c9664` |
| `my_engineering` | 8,864,661,504 | 20,480 | 20,480 | 0 | `996fdcc03e07bc7f69b0966dcc9399b52825121aab1d909753a313163575dea0` |
| `my_heytap` | 8,865,710,080 | 4,096 | 4,096 | 0 | `630eb8f9f147716cb732a9c4e2d83daf6ace127062f13f5947b5f7a50a87ec66` |
| `my_carrier` | 8,866,758,656 | 4,096 | 4,096 | 0 | `d0e303aecb9d535efb1fb3f50749c0b7320e036d9a53647aaa610b4fcadb79b7` |
| `my_bigball` | 8,867,807,232 | 4,096 | 4,096 | 0 | `b89a156b8a3754c722f279b942d59d36cee3d692bc00593916389f4a4e036ea1` |

Sum of EROFS image bytes: **8,859,570,176 B (8,449.14 MiB)**. Sum of allocated
partition sizes: **8,859,570,176 B (8,449.14 MiB)**. Last extent end:
**8,867,811,328 B** (offset + size of `my_bigball`), including the 1 MiB
metadata offset and alignment gaps.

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
  **`5def862dd71479d667587dae96db4da81d2a0e3e24e14b34cfb49e4e8f3b6c13`**
  (standard liblp layout: geometry 4096/8192, slots 12288/77824; cross-checked
  with the independent `tools/super/lp-read.py` parser and `lpdumps`).
- **Margin:** last extent end 8,867,811,328 B → **514,846,720 B (490.996 MiB)**
  under the 9,382,658,048 B cut, **569,372,672 B (542.996 MiB)** under the
  9,437,184,000 B device. Required margin is 52 MiB (54,525,952 B): **OK**.
  Counting only the final EROFS image bytes, the theoretical margin is
  523,087,872 B (498.86 MiB).
- **Every partition extent** starts with the EROFS magic `e2e1f5e0` at offset
  1024, hashes to the expected SHA-256 above (read back from `super.img`), and
  has all-zero padding (zero padding bytes for every partition).
- **Last non-zero byte:** offset **8,867,809,514** (inside the `my_bigball`
  extent, last extent). The final byte at offset 9,382,658,047 is `0x00`:
  the 514.8 MB between the last extent and the 52 MiB cut is zero-filled
  safety margin (sparse holes).
- `verify_super.py` errors: **none**.

## 4. Disk space and cleanup

All trees, stock images and intermediate partition images were deleted as
each image was embedded; `work/images/` is empty. After `ColorOS17-S20.zip`
was built, streamed-verified and uploaded, `work/super/super.img` (9,382,658,048
B logical, 8,859,582,464 B allocated), the `work/pkg-v1` staging directory,
`work/system-rebuilt.img` (865 MiB), `work/dtbo-probe` and the
`work/originos7-s20` reference clone were deleted. About 9 GiB were freed. The
root `ColorOS17-S20.zip` (7,287,911,598 B, gitignored) is kept, together with
the small proofs `work/super/verify.json`, `lpdumps-final.txt`, `lp-read.txt`
and `expected.json`.

Disk after cleanup (measured with `df -h /workspace`): 7.0 GiB used, 25 GiB
available on `/dev/vdc` (32 GiB total).

## 5. v1 zip and rebuilding super.img

`tools/zip/build-rom-zip.sh` pins the three input images and produces
`ColorOS17-S20.zip`: 7,287,911,598 bytes, SHA-256
`e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495`, MD5
`ad52dc8a633e540dd13da7a6574a806d`, 13 entries, `super.img` deflate. The zip was
verified with `tools/verify/verify-zip.sh --streaming` (PARTIAL, exit 3, 92
checks passed; see `reports/VERIFY-v1.md`) and the installer bench
`tools/verify/test-installer.sh` (41 passed). It is published on GoFile and in
GitHub release `v1` (see `docs/DOWNLOAD.md`).

To rebuild `super.img` from the 13 partition images:

1. Tools: `lpmake` and `lpdumps` from the Rprop aosp15 partition tools
   (`https://raw.githubusercontent.com/Rprop/aosp15_partition_tools/main/linux_glibc_x86_64/lpmake`
   and `lpdumps`); set `LPMAKE` and `LPDUMPS` to their paths.
2. Inputs: place the 13 rebuilt images in `work/images/<name>.img` exactly as
   listed in section 2 (`vendor` and `odm` are the Samsung `x1s` EROFS images
   from `originos7-s20`; the other 11 come from the ColorOS 17 OTA and the
   rebuild pipeline `tools/stream/extract.py` + `tools/build/rebuild_one.py`,
   with the `system` fixes and neutralisation described in section 1 and the
   hashes recorded in `reports/rebuild-erofs.tsv`). `work/images/` is empty
   after the build because `fill_super.py` punches each source image as it is
   embedded.
3. Run:

   ```sh
   LPMAKE=/path/to/lpmake LPDUMPS=/path/to/lpdumps tools/build/make_super.sh
   ```

   The script hashes the inputs into `work/super/expected.json`, creates the
   table with `lpmake`, truncates to 9,382,658,048 bytes, fills each extent
   with `fill_super.py` (read-back SHA-256 per partition; `--keep-images` keeps
   the source images), rewrites the metadata to the standard liblp layout with
   `normalize-super-meta.py`, then runs `lpdumps` and
   `tools/build/verify_super.py` into `work/super/verify.json`. The expected
   `super.img` SHA-256 is
   `5def862dd71479d667587dae96db4da81d2a0e3e24e14b34cfb49e4e8f3b6c13`.
4. Repack the zip with `tools/zip/build-rom-zip.sh` (it checks the pinned
   sizes/SHA-256 of `super.img`, `boot.img` and `dtbo.img`; update the pinned
   SHA-256 in that script only if the inputs changed).

No zip existed when this report was first written; the v1 zip and release were
produced in the same round after the metadata correction.
