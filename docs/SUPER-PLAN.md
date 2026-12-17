# `super` plan for the Galaxy S20 (`x1s`)

Date: 2026-12-16. Status: **planned, not built**. No `super.img` has been made
for ColorOS 17 yet. Sizes are the measured partition sizes from the ColorOS 17
EU payload ([`reports/measure-partitions.tsv`](../reports/measure-partitions.tsv))
and the Samsung `x1s` `vendor`/`odm` reference sizes from `originos7-s20`
(`docs/IMAGES.md` §4–5).

## 1. Fixed budget

| Item | Bytes | MiB / note |
|---|---:|---|
| Galaxy S20 `super` device | 9,437,184,000 | 9,000.00 MiB |
| Safety margin kept free | 54,525,952 | 52.00 MiB |
| Usable limit (`super.img` cut) | 9,382,658,048 | device − 52 MiB |
| `lpmake` group `group_basic` maximum | 9,432,989,696 | device − 4 MiB |
| `lpmake` metadata | 65,536 × 2 slots | 128 KiB |

Group maximum and cut follow the `originos7-s20` `super` method
(`ci/make-super.sh`: device 9,437,184,000, group = device − 4 MiB; shipped
`super.img` 9,382,658,048 bytes). The same group maximum appears in Miguel's
ColorOS 16 zip (`dynamic_partitions_op_list`: `add_group group_basic
9432989696`), which confirms the number on a second independent port.

## 2. Decision for each of the 15 base dynamic partitions

| Base partition | Base bytes | Decision | Target partition | Notes |
|---|---:|---|---:|---|
| `system` | 814,927,872 | keep | 814,927,872 | Rebuild with `mkfs.erofs -zlz4hc -E legacy-compress` |
| `system_ext` | 921,280,512 | keep | 921,280,512 | Same rebuild; Settings/SystemUI/Oplus services |
| `product` | 165,396,480 | keep | 165,396,480 | Same rebuild |
| `vendor` | 385,245,184 | **replace** | 1,072,431,104 | Samsung `x1s` `G981BXXSNHYB1` image from `originos7-s20` (SHA-256 `1c08aef3…c321a2`); Qualcomm vendor dropped |
| `odm` | 2,955,120,640 | **replace** | 540,672 | Samsung `x1s` ODM image from `originos7-s20` (SHA-256 `3036ebe2…c3c8fdad`); Qualcomm ODM dropped |
| `vendor_dlkm` | 155,230,208 | **drop** | — | ext4 Qualcomm `canoe` kernel modules; ArtisanKRNL is built-in |
| `system_dlkm` | 14,503,936 | **drop** | — | EROFS Qualcomm/GKI modules; not needed by the S20 kernel |
| `my_product` | 2,890,846,208 | keep | 2,890,846,208 | GMS (`GmsCore`, `Phonesky`) and Oplus apps live here |
| `my_stock` | 2,945,126,400 | keep, **trim** | **≤ 2,676,690,944** | Remove at least 268,435,456 bytes (256 MiB) of non-core preloads; see §4 |
| `my_region` | 67,158,016 | keep | 67,158,016 | EU (`EUEX_all`, `XEU0000`) region content |
| `my_manifest` | 434,176 | keep | 434,176 | Build/fingerprint props; tiny, needed for property injection |
| `my_engineering` | 335,872 | keep | 335,872 | Tiny external partition; keep mount contract |
| `my_heytap` | 335,872 | keep | 335,872 | Empty stub in base; keep mount contract |
| `my_carrier` | 335,872 | keep | 335,872 | Empty stub in base; keep mount contract |
| `my_bigball` | 335,872 | keep | 335,872 | Empty stub in base; keep mount contract |

Result: **13 logical partitions** in `super` (11 ColorOS partitions + the 2
Samsung images in the `vendor`/`odm` slots). Two partitions are removed
(`vendor_dlkm`, `system_dlkm`). No merge is proposed: `my_manifest`,
`my_engineering`, `my_heytap`, `my_carrier` and `my_bigball` total 1.75 MiB, so
merging them would save nothing and would break the expected mount points.
`my_preload` and `my_company` are absent from the base payload and stay absent.

## 3. Budget

| Scenario | Bytes | MiB | Free vs device | Free vs usable limit (52 MiB margin) |
|---|---:|---:|---:|---:|
| Base: all 15 dynamic partitions | 11,316,613,120 | 10,792.36 | **−1,879,429,120** | **−1,933,955,072** |
| Plan without trim | 8,879,484,928 | 8,468.14 | 557,699,072 (531.86 MiB) | 503,173,120 (479.86 MiB) |
| **Plan with 256 MiB `my_stock` trim** | **8,611,049,472** | **8,212.14** | **826,134,528 (787.86 MiB)** | **771,608,576 (735.86 MiB)** |

How the budget is reached:

- Removing ColorOS `vendor` + `odm` + `vendor_dlkm` + `system_dlkm` removes
  3,510,099,968 bytes (3,347.49 MiB).
- Adding Samsung `vendor` + `odm` adds 1,072,971,776 bytes (1,023.27 MiB).
- Net change from the ColorOS full dynamic set: −2,437,128,192 bytes
  (−2,324.21 MiB).
- Trimming 256 MiB from `my_stock` leaves **735.86 MiB** under the 52 MiB
  margin limit. This covers `lpmake` metadata (128 KiB), 4 KiB extent
  alignment, and growth of the rebuilt legacy EROFS images.

The 13 target partitions must not exceed these sizes in the table; if a
rebuilt image is smaller, `lpmake` still takes the rebuilt image size rounded up
to 4 KiB. If a rebuilt image grows, reduce `my_stock` further; do not reduce
the 52 MiB margin.

## 4. Minimal trim (inside `my_stock`, 256 MiB)

The base `my_stock` is 2,945,126,400 bytes of ColorOS preloads (build prop
`ro.oplus.image.my_stock.type=GDPR_OnePlus`). `my_product` is left whole for
the first build so GMS and Oplus core apps are untouched.

Measured trim targets in `my_stock` (listing from a 32 MiB prefix; verify each
size before removal):

1. `/my_stock/del-app` — the base already groups removable preloads here:
   `BackupAndRestore`, `EAOnePlusStore`, `NewSoundRecorder`, `OPBreathMode`,
   `OPForum`, `OPWidget`, `OcrScanner`, `OplusDocumentsReader`, `OppoNote2`,
   `OppoTranslation`, `Pictorial`, `RiderMode`.
2. Non-core preloads in `/my_stock/app` and `/my_stock/priv-app`:
   candidates include `Browser`, `EmailPartnerProvider`, `FileManager`,
   `OplusGames`, `HeyCast`, `LinktoWindows`, `ChildrenSpace`, `OPMemberShip`,
   `OShare`, `MyDevices`, `DeviceHub`, `OplusOperationManual`,
   `OplusPhoneActivation`, `OppoCompass2`, `OppoWeather2`, `OppoWeatherService`,
   `OplusSecurityKeyboard`, `RiderMode`-related services.
3. `/my_stock/media/theme` and `/my_stock/media/audio` (extra themes/sounds)
   only if the first two groups do not reach 256 MiB.

Keep in `my_stock`: `OplusBootReg`, `OplusExSystemService`-dependencies,
`OplusLauncher` (in `system_ext`), `SecurityGuard`/`PhoneManager` unless a boot
dependency check removes them, `ColorfulEngine`, `UMS`, `OShare`-independent
services and anything referenced by an init `.rc` or permission whitelist.
Do not remove a shared `.so` from `lib`/`lib64`.

Optional light debloat, not counted in the 256 MiB budget: `/my_product/del-app-pre`
(`Drive_del`, `GoogleFindMyDevice`, `GoogleFitbit`, `GoogleHome`, `GoogleOne`,
`Videos_del`, `YTMusic_del`, ... measured in the 400 MiB prefix) can be reduced
in a later build, keeping GMS (`GmsCore`, `Phonesky`, `TrichromeLibrary64`,
`WebViewGoogle64`, `SpeechServicesByGoogle`).

## 5. Neutralising Qualcomm and Oplus services

### 5.1 Removed by the partition choice

Dropping ColorOS `vendor` and `odm` removes the Qualcomm `canoe` HALs measured
in `/vendor/bin/hw` and `/odm/bin/hw`: `vendor.qti.camera.provider-service_64`,
`vendor.qti.hardware.display.*`, `qcrilNrd`, `audiohalservice.qti`,
`android.hardware.*-qti`, `vendor.oplus.hardware.*`, the ultrasonic face and
fingerprint services, and the Qualcomm firmware. `vendor_dlkm` and
`system_dlkm` are also dropped. The S20 uses the Samsung HIDL `vendor`/`odm`
instead; ColorOS 17's own `/vendor`/`/odm` files are never shipped.

### 5.2 Packages and files in the kept ColorOS partitions

These measured packages/files in `system_ext` and `product` depend on the
removed Qualcomm/Oplus hardware or firmware. They are candidates to disable
or remove in the first build (check dependencies before deleting; prefer
renaming init `.rc` files and removing the package directory only when it has
no framework dependency):

| Partition | Item (measured) | Reason |
|---|---|---|
| `system_ext/app` | `QtiTelephonyService`, `atfwd`, `SubsysPlugins_plugin_AppSense`, `SubsysPlugins_plugin_BorderPreSearch`, `SubsysPlugins_plugin_CellMap`, `SubsysPlugins_plugin_CellularQoe`, `SubsysPlugins_plugin_MotionSense`, `SubsysPlugins_plugin_WifiQoe` | Qualcomm telephony/modem plugin stack |
| `system_ext/app` | `OplusCommercialEngineerCamera`, `OplusCommercialEngineerMode`, `OplusEngineerNetwork`, `OplusAtlasService`, `OplusLocationService`, `OplusMultiApp`, `NfcEngineerTest` | Oplus/Qualcomm engineering and hardware services absent on S20 |
| `system_ext/priv-app` | `com.qualcomm.location`, `qcrilmsgtunnel`, `dcf`, `dpmserviceapp`, `SubsysInterfacePlugin`, `OplusNearComm`, `OplusVirtualComm`, `VirtualCommService`, `OplusNrMode` | Qualcomm location/RIL and Oplus virtual/near communication |
| `product/app` | `uimremoteclient`, `uimremoteserver`, `uimgbaservice` | Qualcomm UIM telephony services |
| `product/etc/permissions` | `qti_telephony_hidl_wrapper_prd.xml`, `qti_telephony_utils_prd.xml`, `telephony_product_privapp-permissions-qti.xml`, `vendor.qti.hardware.data.connectionaidl-V1-java.xml`, `UimGba.xml`, `UimGbaManager.xml`, `UimService.xml` | QTI permission whitelists for absent services |
| `product/lib64` | `libvendor_qti_qvirt_V2.dylib.so`, `libvendor_qti_qvirtvendor_V1.dylib.so`, `vendor.qti.hardware.radio.qcrilhook@1.0.so`, `vendor.qti.qvirt-V1-ndk.so` | QTI RIL/virt libraries |
| `product/etc/vintf/manifest` | Qualcomm/Oplus HAL entries | Must be reconciled with the Samsung vendor VINTF manifest before boot |

Keep the generic Android/ColorOS framework parts: `Settings`, `SystemUI`,
`OplusLauncher`, `TeleService`, `Telecom`, `TelephonyProvider`, `CarrierConfig`,
`ContactsProvider`, `MmsService`, `BlockedNumberProvider`, `DownloadProvider`,
`Shell`, `PermissionController` and shared libraries.

Use the Samsung IMS/VoLTE work from `originos7-s20` (`hw/ims`, `hw/carrierconfig`)
instead of the Qualcomm `qcril` stack once telephony is tested.

### 5.3 Init and property neutralisation

1. After the legacy rebuild, search `system`, `system_ext` and `product` for
   init `.rc` files with `service ... /vendor/bin/hw/vendor.qti.*`,
   `vendor.oplus.*`, `android.hardware.*-qti`, `qcril*` or `subsys_*`; rename
   those `.rc` files to `.rc.disabled` without deleting shared `.so` files.
2. Check the ColorOS VINTF fragments in `system/etc/vintf`,
   `system_ext/etc/vintf` and `product/etc/vintf/manifest` against the Samsung
   `vendor/etc/vintf` manifest; remove only entries whose HAL is absent.
3. Keep `ro.build.oplus_ext_partitions` and mount the 8 `my_*` logical
   partitions (`my_product`, `my_stock`, `my_region`, `my_manifest`,
   `my_engineering`, `my_heytap`, `my_carrier`, `my_bigball`) in the boot
   ramdisk's first-stage fstab; `my_preload` and `my_company` stay unmounted as
   in the base.
4. Branding (`camzzz` / `for x1s by tt:@flobrg59`, version line) is a later
   step; the base properties `ro.vendor.oplus.market.name` and
   `ro.oplus.vendor.market.name` are in `my_manifest/build.prop`

## 6. `lpmake` command template (not yet run)

Sizes below are the target sizes from §2 (the `my_stock` value assumes the
256 MiB trim is done; replace each value by the real rebuilt image size
rounded up to 4096 bytes):

```sh
lpmake --device super:9437184000 \
  --metadata-size 65536 --super-name super --metadata-slots 2 \
  --group group_basic:9432989696 \
  --partition system:readonly:814927872:group_basic \
  --partition system_ext:readonly:921280512:group_basic \
  --partition product:readonly:165396480:group_basic \
  --partition vendor:readonly:1072431104:group_basic \
  --partition odm:readonly:540672:group_basic \
  --partition my_product:readonly:2890846208:group_basic \
  --partition my_stock:readonly:2676690944:group_basic \
  --partition my_region:readonly:67158016:group_basic \
  --partition my_manifest:readonly:434176:group_basic \
  --partition my_engineering:readonly:335872:group_basic \
  --partition my_heytap:readonly:335872:group_basic \
  --partition my_carrier:readonly:335872:group_basic \
  --partition my_bigball:readonly:335872:group_basic \
  --output super.img
```

Checks after `lpmake`: read the table back with `lpdump`/`tools/super/lp-read.py`
(device 9,437,184,000 bytes, group `group_basic` maximum 9,432,989,696 bytes,
13 partitions at their expected sizes), cut the raw image to 9,382,658,048
bytes only if the removed tail is zero, and keep the 52 MiB margin.

## 7. Open measurements before building `super`

- Exact rebuilt size of each legacy EROFS image (target values above are stock
  sizes; `my_stock` target depends on the trim).
- Directory sizes inside `my_stock` to choose the 256 MiB of candidates, and a
  package-dependency check for any removed preload.
- Whether first-stage init requires `my_stock` and the 8 `my_*` partitions to
  be mounted at boot, and which `.rc` files reference absent Qualcomm/Oplus
  HALs.
- ColorOS 17 VNDK APEX / SELinux mapping needs against the Samsung API 30
  vendor (not measured yet).
- Whether the Samsung `vendor` (1,072,431,104 B) and `odm` (540,672 B) from
  `originos7-s20` are byte-identical to the Samsung `x1s` images flashed by
  Miguel's zip (his `vendor` is 1,232,957,440 B and his `odm` 8,192 B; their
  origins are not fully extracted yet).
