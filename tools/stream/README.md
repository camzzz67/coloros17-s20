# Streaming measurement tools

These scripts measure the OnePlus 15 EU OTA without storing the 8.99 GB zip.
They read the package as a virtual file over HTTP Range parts or an existing
local copy.

## Method

1. Get the package size and an ephemeral CDN URL from the catalog or the
   `downloadCheck` URL (see `docs/BASE.md`).
2. Fetch four contiguous byte ranges with `curl -r`, one small file per range,
   or keep the file as HTTP-Range segments. Example sizes for this OTA:
   2248622465, 2248622465, 2248622465, 2248622463 bytes.
3. `feed.py` reads the ZIP local header at offset 0, the `payload.bin` header
   `CrAU`, the protobuf manifest (hand decoder), and any operation data blob by
   offset. It rebuilds only a prefix of a partition (for example 160 MiB) or
   a superblock (4 KiB), never the whole partition.
4. A prefix image is extended to the full partition size as a sparse file
   (`truncate`), then read with erofs-utils 1.9.4 `dump.erofs` (`-s`, `--ls`,
   `--cat`) from `/tmp/erofs/root/usr/bin` with `libdeflate.so.0` in
   `LD_LIBRARY_PATH`.

## Commands

```sh
export OTA_PARTS=/tmp/ota_parts/part_0,/tmp/ota_parts/part_1,/tmp/ota_parts/part_2,/tmp/ota_parts/part_3
python3 tools/stream/feed.py super
python3 tools/stream/feed.py prefix system 167772160 system_prefix.bin
truncate -s 814927872 system_prefix.bin
/tmp/erofs/root/usr/bin/dump.erofs -s system_prefix.bin
/tmp/erofs/root/usr/bin/dump.erofs --cat --path=/system/build.prop system_prefix.bin
```

`analyze.py` loops over the EROFS partitions and writes text facts into
`work/measure/`. `gms_vintf.py` lists selected directories to check GMS,
VINTF, HIDL and HAL services. Both need the `LD_LIBRARY_PATH` of
`libdeflate.so.0` and erofs-utils 1.9.4; the exact paths are set at the top of
each script.

`extract.py` rebuilds one full partition image from the OTA payload, operation
by operation, without holding the partition in memory:

```sh
export OTA_PARTS=/tmp/ota_parts/part_0,/tmp/ota_parts/part_1,/tmp/ota_parts/part_2,/tmp/ota_parts/part_3
python3 tools/stream/extract.py system work/system.img
```

It handles REPLACE, REPLACE_BZ, ZERO and REPLACE_ZSTD operations, pre-sizes
the output, leaves ZERO blocks sparse and prints the partition size and
SHA-256. It was used for the legacy EROFS rebuilds in
[`reports/rebuild-erofs.tsv`](../../reports/rebuild-erofs.tsv).

`http_extract.py` extracts one full partition directly from the OTA over HTTP
Range requests using a `downloadCheck` URL (`OTA_CHECK`), without storing the
zip:

```sh
export OTA_CHECK='<downloadCheck URL>'
python3 tools/stream/http_extract.py my_product work/stock/my_product.img
```

It prints the partition size, payload blob range and verified SHA-256. The
stock images it produced were used for the final rebuilds of `system`,
`system_ext`, `product`, `my_product`, `my_stock`, `my_region`, `my_manifest`,
`my_engineering`, `my_heytap`, `my_carrier` and `my_bigball`.

`erofs_range.py` reads EROFS partitions directly over HTTP Range requests from
the OTA (`OTA_CHECK` URL, payload manifest in memory). It keeps only a small
operation cache and exposes `listdir`, `lookup`, `get` and `stat` on any
partition, so files and directory listings can be inspected without storing a
full image or rebuilding a tree:

```sh
export OTA_CHECK="$(cat /tmp/ota_url.txt)"
python3 tools/stream/erofs_range.py list system /system/etc/vintf
python3 tools/stream/erofs_range.py get system /system/etc/vintf/manifest.xml /tmp/manifest.xml
```

It was used for the static ColorOS 17 -> x1s analysis (`docs/`, `reports/`):
raw EROFS reads over Range only, no partition image written.

## Requirements

- `python3` (standard library only), `zstd`, `curl`, `truncate`
- erofs-utils 1.9.4 (`dump.erofs`; 1.8.10 does not decode the newest feature
  strings)
- `libdeflate.so.0` (not present by default in the container; take it from
  the `libdeflate0` package)

## Limits

- A prefix image holds only the blocks covered by the first N MiB of the
  partition; directory listings and file contents outside the prefix appear
  empty or truncated. A full-size check is noted in the report where done.
- Operations of type MOVE, BSDIFF, SOURCE_COPY and SOURCE_BSDIFF are not
  supported: a full OTA does not use them, but a delta OTA would.
