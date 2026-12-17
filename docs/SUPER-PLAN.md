# `super` plan for the Galaxy S20 (`x1s`)

Date: 2026-12-17. Status: **11 ColorOS partitions rebuilt and measured in
legacy EROFS; `super.img` not built**. No `super.img` has been made for
ColorOS 17 yet. The rebuilt sizes below are measured on the real images
([`reports/rebuild-erofs.tsv`](../reports/rebuild-erofs.tsv)); the Samsung
`x1s` `vendor`/`odm` sizes come from `originos7-s20` (`docs/IMAGES.md` §4–5).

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

| Base partition | Base bytes | Decision | Rebuilt / target bytes | Notes |
|---|---:|---|---:|---|
| `system` | 814,927,872 | keep, rebuild | 853,073,920 | Legacy EROFS; grew +38,146,048 B |
| `system_ext` | 921,280,512 | keep, rebuild | 985,088,000 | Legacy EROFS; grew +63,807,488 B |
| `product` | 165,396,480 | keep, rebuild | 161,026,048 | Legacy EROFS; shrank −4,370,432 B |
| `vendor` | 385,245,184 | **replace** | 1,072,431,104 | Samsung `x1s` `G981BXXSNHYB1` image from `originos7-s20` (SHA-256 `1c08aef3…c321a2`); Qualcomm vendor dropped |
| `odm` | 2,955,120,640 | **replace** | 540,672 | Samsung `x1s` ODM image from `originos7-s20` (SHA-256 `3036ebe2…c3c8fdad`); Qualcomm ODM dropped |
| `vendor_dlkm` | 155,230,208 | **drop** | — | ext4 Qualcomm `canoe` kernel modules; ArtisanKRNL is built-in |
| `system_dlkm` | 14,503,936 | **drop** | — | EROFS Qualcomm/GKI modules; not needed by the S20 kernel |
| `my_product` | 2,890,846,208 | keep, rebuild | 3,045,736,448 | Legacy EROFS; grew +154,890,240 B; GMS and Oplus apps live here |
| `my_stock` | 2,945,126,400 | keep, rebuild, **trim** | **2,623,320,064** | Stock rebuild was 3,115,487,232 B; 5 `del-app` packages removed; see §4 |
| `my_region` | 67,158,016 | keep, rebuild | 72,994,816 | Legacy EROFS; grew +5,836,800 B |
| `my_manifest` | 434,176 | keep, rebuild | 372,736 | Legacy EROFS; shrank −61,440 B |
| `my_engineering` | 335,872 | keep, rebuild | 20,480 | Legacy EROFS; shrank −315,392 B |
| `my_heytap` | 335,872 | keep, rebuild | 4,096 | Legacy EROFS; shrank −331,776 B |
| `my_carrier` | 335,872 | keep, rebuild | 4,096 | Legacy EROFS; shrank −331,776 B |
| `my_bigball` | 335,872 | keep, rebuild | 4,096 | Legacy EROFS; shrank −331,776 B |

Result: **13 logical partitions** in `super` (11 ColorOS partitions + the 2
Samsung images in the `vendor`/`odm` slots). Two partitions are removed
(`vendor_dlkm`, `system_dlkm`). No merge is proposed: `my_manifest`,
`my_engineering`, `my_heytap`, `my_carrier` and `my_bigball` total 405,504 B
rebuilt, so merging them would save nothing and would break the expected mount
points. `my_preload` and `my_company` are absent from the base payload and stay
absent.

### 2.1 Rebuild verification

All 11 ColorOS partitions were extracted, rebuilt with
`mkfs.erofs -zlz4hc -E legacy-compress`, and checked one at a time (smallest
first: `my_heytap`, `my_carrier`, `my_bigball`, `my_engineering`,
`my_manifest`, `my_region`, `product`, `system`, `system_ext`, `my_product`,
`my_stock`). Every image has `feature_incompat=0`, passes the repository EROFS
guard (`tools/erofs-compat/check-system-erofs.sh`, OK), passes `fsck.erofs`
(rc 0), and has 0 label, owner, mode and capability differences against the
stock image. Full hashes and deltas are in
[`reports/rebuild-erofs.tsv`](../reports/rebuild-erofs.tsv). No partition was
skipped for lack of disk space; each tree and temporary image was deleted
before the next partition.

## 3. Budget with measured rebuilt sizes

| Scenario | Bytes | MiB | Free vs device | Free vs usable limit (52 MiB margin) |
|---|---:|---:|---:|---:|
| Base: all 15 dynamic partitions | 11,316,613,120 | 10,792.36 | **−1,879,429,120** | **−1,933,955,072** |
| Rebuilt, no `my_stock` trim | 9,306,783,744 | 8,875.63 | 130,400,256 (124.36 MiB) | 75,874,304 (72.36 MiB) |
| **Rebuilt with 5-package `my_stock` trim** | **8,814,616,576** | **8,406.27** | **622,567,424 (593.73 MiB)** | **568,041,472 (541.73 MiB)** |
| Same, each partition rounded up to 1 MiB | 8,822,718,464 | 8,414.00 | 614,465,536 (586.00 MiB) | 559,939,584 (534.00 MiB) |

The previous plan with a 256 MiB trim was 8,611,049,472 B. The real rebuilt
images are 203,567,104 B (194.14 MiB) larger, mainly because `system_ext`
(+63.8 MB), `system` (+38.1 MB) and `my_product` (+154.9 MB) grew under
legacy EROFS. The 5-package trim leaves **541.73 MiB** under the usable limit
(593.73 MiB under the device size), so the 52 MiB margin is preserved with
room for `lpmake` metadata and 4 KiB alignment.

## 4. `my_stock` trim (measured)

Measured uncompressed directory sizes on the extracted tree (`du -sb`):

| Directory | Bytes | MiB |
|---|---:|---:|
| `/my_stock/del-app` | 950,682,650 | 906.64 |
| `/my_stock/app` | 1,530,629,514 | 1,459.72 |
| `/my_stock/priv-app` | 2,355,708,110 | 2,246.58 |

The base already groups removable preloads in `del-app`. Five packages were
removed (all from `del-app`), totaling **679,442,048 B (648.00 MiB)**
uncompressed:

| Package | Package ID | Bytes | MiB | References (my_product / system_ext / product / system) |
|---|---|---:|---:|---|
| `OppoNote2` | `com.oneplus.note` | 229,742,982 | 219.1 | 13 / 8 / 0 / 0 |
| `OplusDocumentsReader` | `andes.oplus.documentsreader` | 145,678,609 | 138.9 | 8 / 7 / 0 / 0 |
| `OcrScanner` | `com.coloros.ocrscanner` | 118,156,796 | 112.7 | 7 / 7 / 1 / 0 |
| `OppoTranslation` | `com.coloros.translate` | 113,967,028 | 108.7 | 8 / 8 / 0 / 0 |
| `EAOnePlusStore` | `com.oneplus.store` | 71,896,633 | 68.6 | 6 / 2 / 0 / 0 |

Result: `my_stock` rebuilt **2,623,320,064 B**, which is 53,370,880 B
(50.90 MiB) below the plan target of 2,676,690,944 B. Reduction is
492,167,168 B (469.37 MiB) against the stock rebuild (3,115,487,232 B) and
321,806,336 B (306.90 MiB) against the stock partition (2,945,126,400 B).
The 256 MiB target was not enough once the real rebuilt growth was known, so
five packages were removed instead of four.

Dependency check (static scan of `system`, `system_ext`, `product` and
`my_product` XML/rc/config files; full results in
[`reports/rebuild-my_stock.tsv`](../reports/rebuild-my_stock.tsv)):

- No hard init `.rc` service or permission-provider dependency was found for
  any of the five packages.
- References are launcher, theme, config and whitelist XML entries: 43 hits in
  `my_product`, 32 in `system_ext`, 1 in `product` (`OcrScanner` in
  `etc/permissions/sys_input_gesture_package_list.xml`) and 0 in `system`.
- Across all 12 `del-app` packages the scan found 106 hits in `my_product`,
  72 in `system_ext`, 1 in `product` and 0 in `system`.
- This is a static check only; the removed packages can still be referenced
  by launcher/theme configuration and must be checked after the first boot.

Remaining `del-app` packages kept: `BackupAndRestore`, `NewSoundRecorder`,
`OPBreathMode`, `OPForum`, `OPWidget`, `Pictorial`, `RiderMode`.
`my_product` is left whole for the first build so GMS and Oplus core apps are
untouched.

## 5. Neutralising Qualcomm and Oplus services

### 5.1 Removed by the partition choice

Dropping ColorOS `vendor` and `odm` removes the Qualcomm `canoe` HALs measured
in `/vendor/bin/hw` and `/odm/bin/hw`: `vendor.qti.camera.provider-service_64`,
`vendor.qti.hardware.display.*`, `qcrilNrd`, `audiohalservice.qti`,
`android.hardware.*-qti`, `vendor.oplus.hardware.*`, the ultrasonic face and
fingerprint services, and the Qualcomm firmware. `vendor_dlkm` and
`system_dlkm` are also dropped. The S20 uses the Samsung HIDL `vendor`/`odm`
instead; ColorOS 17's own `/vendor`/`/odm` files are never shipped.

### 5.2 Init `.rc` files that launch absent Qualcomm/Oplus HALs

Exact list in [`reports/neutralize-rc.tsv`](../reports/neutralize-rc.tsv).
`system` has no Qualcomm/Oplus HAL `.rc`; its `init.rc` only imports the
Samsung vendor rc. `my_product` has no `.rc` files.

| Partition | `.rc` file | Service(s) | Executable | Action |
|---|---|---|---|---|
| `product` | `/product/etc/init/vendor.qti.qvirt-service.rc` | `vendor.qvirtservice` | `/product/bin/vendor.qti.qvirt-service` | rename `.rc.disabled` |
| `product` | `/product/etc/init/vendor.qti.qvirt-service_rs.rc` | `vendor.qvirtservice_rs` | `/product/bin/vendor.qti.qvirt-service_rs` | rename `.rc.disabled` |
| `product` | `/product/etc/init/init.qti.display.rc` | `vendor_sys_qti_display` | `/product/bin/init.qti.display.sh` | rename `.rc.disabled` |
| `product` | `/product/etc/init/init.oplus.nandswap.rc` | `init.oplus.nandswap_post-fs-data.sh`, `init.oplus.nandswap.sh` | `/product/bin/init.oplus.nandswap.sh` | rename `.rc.disabled` |
| `product` | `/product/etc/init/init.aging.anti.ddr.rc` | `rf_ddr_aging_sys` | `/system/bin/sh /system/bin/init.oplus.rf_ddr_aging.sh` | review (disabled by default) |
| `system_ext` | `/system_ext/etc/init/com.qualcomm.qti.sigma_miracast@1.0-service.rc` | `sigmahal`, `sigmahal64` | `/system_ext/bin/sigma_miracasthalservice`, `…64` | rename `.rc.disabled` |
| `system_ext` | `/system_ext/etc/init/com.qualcomm.qti.sigma_miracast_aidl-service.rc` | `sigmahal_aidl` | `/system_ext/bin/sigma_miracasthalservice_aidl` | rename `.rc.disabled` |
| `system_ext` | `/system_ext/etc/init/vendor.qti.hardware.qccsyshal@1.2-service.rc` | `qccsyshal@1.2-service` | `/system/system_ext/bin/qccsyshal@1.2-service` | rename `.rc.disabled` |
| `system_ext` | `/system_ext/etc/init/vendor.qti.qccsyshal_aidl-service.rc` | `qccsyshal_aidl-service` | `/system_ext/bin/qccsyshal_aidl-service` | rename `.rc.disabled` |
| `system_ext` | `/system_ext/etc/init/init.oplus.rootdir.rc` | `oplus_sensor_fb` | `/odm/bin/oplus_sensor_fb` | edit: disable service block |
| `system_ext` | `/system_ext/etc/init/init.oplus.rootdir.rc` | `qmi_master_stats_service` | `/odm/bin/qmi-framework-tests/qmi_master_stats_service` | edit: disable service block |
| `system_ext` | `/system_ext/etc/init/init.oplus.debug.rc` | `wifidriverlog_on`, `wifidriverlog_off`, `wifidriverlog_always_on` | `/vendor/bin/cnss_diag` | edit: disable service blocks |
| `system_ext` | `/system_ext/etc/init/init.oplus.debug.rc` | `sensorAdspLogOn`, `sensorSlpiLogOn`, `ssrSlpiDump` | `/odm/bin/oplus_sensor_ssr` | edit: disable service blocks |
| `system_ext` | `/system_ext/etc/init/init.oplus.video.rc` | `videologqcomc2on`, `videologqcomc2off` | `/system/system_ext/bin/debugvideo_common.sh` | review |
| `system_ext` | `/system_ext/etc/init/init.otranslator.zygote.rc` | `zygote_tango` | `/system/bin/app_process32` | review (binary absent) |
| `system_ext` | `/system_ext/etc/init/init.sys.oplus.mem.rc` | `mem_test_tools` | `/system_ext/bin/mem_test_tools` | review (binary absent) |
| `system_ext` | `/system_ext/etc/init/init.sys.oplus.connectivity.rc` | `rusWifiFileTransfer`, `rusWifiBootCheck`, `rusWifiObjsUpgrade` | `/system_ext/bin/init.sys.oplus.wifi.RusUpgrade.sh` | review (binary absent) |
| `system_ext` | `/system_ext/etc/init/wfdservice.rc` | `wfdservice` | `/system_ext/bin/wfdservice` | review (binary absent; `wfdservice64` exists) |

Rename list (8 files to `.rc.disabled`): the four `product` files
`vendor.qti.qvirt-service.rc`, `vendor.qti.qvirt-service_rs.rc`,
`init.qti.display.rc`, `init.oplus.nandswap.rc`, and the four `system_ext`
files `com.qualcomm.qti.sigma_miracast@1.0-service.rc`,
`com.qualcomm.qti.sigma_miracast_aidl-service.rc`,
`vendor.qti.hardware.qccsyshal@1.2-service.rc`,
`vendor.qti.qccsyshal_aidl-service.rc`. `init.oplus.rootdir.rc` and
`init.oplus.debug.rc` are edited in place to keep their other services.

### 5.3 Packages, permissions and VINTF to remove

Exact list in [`reports/neutralize-remove.tsv`](../reports/neutralize-remove.tsv)
(16 packages, 54 permissions, 6 VINTF manifests as remove candidates; 13
permissions kept for review).

**VINTF manifests (remove, 6):**

- `product`: `/product/etc/vintf/manifest/vendor.qti.qvirt-service.xml`
- `system_ext`: `/system_ext/etc/vintf/manifest/atcmdfwd-saidl.xml`,
  `vendor.qti.hardware.sigma_miracast.xml`,
  `vendor.qti.hardware.sigma_miracast_aidl.xml`,
  `vendor.qti.qccsyshal_aidl-service.xml`,
  `vendor.qti.qesdsys.service.xml`

**Packages (remove candidates, 16, all in `system_ext`):**

- `app`: `QtiTelephonyService`, `SubsysPlugins_plugin_AppSense`,
  `SubsysPlugins_plugin_BorderPreSearch`, `SubsysPlugins_plugin_CellMap`,
  `SubsysPlugins_plugin_CellularQoe`, `SubsysPlugins_plugin_MotionSense`,
  `SubsysPlugins_plugin_WifiQoe`, `SubsystemApp`, `QCC`, `atfwd`
- `priv-app`: `SubsysInterfacePlugin`, `WfdService`, `com.qualcomm.location`,
  `OplusNearComm`, `OplusNrMode`, `OplusVirtualComm`

**Permissions (remove candidates, 54):**

- `system_ext` QTI/Qualcomm (21): `com.qti.dpmframework.xml`,
  `com.qti.location.sdk.xml`, `com.qti.qcc.vendor_qcc.xml`,
  `com.qualcomm.location.xml`, `com.qualcomm.qmapbridge.xml`,
  `com.qualcomm.qti.VENDORSSGTZD.xml`,
  `com.qualcomm.qti.imscmservice-V2.0-java.xml`, `…V2.1-java.xml`,
  `…V2.2-java.xml`, `com.qualcomm.qti.izattools.xml`,
  `com.wapi.wapicertstore-qcom.xml`,
  `embms-noship_product_privapp_permissions_qti.xml`,
  `privapp-permissions-com.qualcomm.location.xml`,
  `privapp-permissions-qti-system-ext.xml`, `qti_libpermissions.xml`,
  `qti_permissions.xml`, `qti_telephony_hidl_wrapper.xml`,
  `qti_telephony_utils.xml`,
  `telephony_system-ext_privapp-permissions-qti.xml`,
  `wfd-system-ext-privapp-permissions-qti.xml`,
  `vendor.qti.hardware.c2pa-V1-java.xml`
- `system_ext` Oplus feature (11): `oplus-subsys-tool.xml`,
  `oplus-subsystem-service.xml`, `oplus-smart-sidebar.xml`,
  `oplus-feature-systemui-listen-state-from-playstore.xml`,
  `com.oplus.features_config.xml`, `com.oplus.features_secrecy.xml`,
  `privapp-permissions-oplus-common-ext.xml`,
  `privapp-permissions-oplus-common.xml`,
  `privapp-permissions-oplus-export.xml`,
  `oplus.system.features_multimedia.xml`, `oplus_feature_multiapp.xml`
- `system_ext` Oplus hardware (17): `vendor-oplus-hardware-biometrics-fido.xml`,
  `…-fido2.xml`, `…-fingerprintpay.xml`, `…-charger.xml`, `…-cryptoeng.xml`,
  `…-engineer.xml`, `…-keymint.xml`, `…-misc.xml`, `…-oplusSensor.xml`,
  `…-pogo_keyboard.xml`, `…-riskdetect.xml`, `…-rpmh.xml`,
  `…-stability-oproject.xml`, `…-touch.xml`, `…-transmessage-aidl.xml`,
  `…-transmessage.xml`, `…-weaver.xml`
- `product` QTI (4): `qti_telephony_hidl_wrapper_prd.xml`,
  `qti_telephony_utils_prd.xml`,
  `telephony_product_privapp-permissions-qti.xml`,
  `vendor.qti.hardware.data.connectionaidl-V1-java.xml`
- `system` QTI (1): `privapp-permissions-qti.xml`

**Kept for review (13):** `system` `platform-oplus.xml` and
`privapp-permissions-oplus.xml`; `product` `UimGba.xml`, `UimGbaManager.xml`,
`UimService.xml`, `lpa.xml`, `ims_ext_common.xml`,
`com.android.imsserviceentitlement.xml`; `system_ext`
`android.hardware.telephony.gsm.xml`, `android.hardware.telephony.ims.xml`,
`com.android.carrierconfig.xml`, `vendor.qti.imsdatachannel.xml`,
`vendor.qti.imsdcservice.xml`. Keep the generic Android/ColorOS framework
parts (`Settings`, `SystemUI`, `OplusLauncher`, `TeleService`, `Telecom`,
`TelephonyProvider`, `CarrierConfig`, `ContactsProvider`, `MmsService`,
`BlockedNumberProvider`, `DownloadProvider`, `Shell`, `PermissionController`
and shared libraries). Use the Samsung IMS/VoLTE work from `originos7-s20`
(`hw/ims`, `hw/carrierconfig`) instead of the Qualcomm `qcril` stack once
telephony is tested.

### 5.4 First-stage fstab (ArtisanKRNL boot)

The first-stage fstab is
[`hw/ref/fstab.exynos990.x1s-artisan`](../hw/ref/fstab.exynos990.x1s-artisan),
same path as `originos7-s20`. It keeps the ArtisanKRNL `system`, `product`,
`vendor` and `odm` rows, adds `system_ext` (needed by ColorOS), and adds the
eight `my_*` logical partitions:

```
my_product      /my_product      erofs ro wait,logical,first_stage_mount
my_stock        /my_stock        erofs ro wait,logical,first_stage_mount
my_region       /my_region       erofs ro wait,logical,first_stage_mount
my_manifest     /my_manifest     erofs ro wait,logical,first_stage_mount
my_engineering  /my_engineering  erofs ro wait,logical,first_stage_mount
my_heytap       /my_heytap       erofs ro wait,logical,first_stage_mount
my_carrier      /my_carrier      erofs ro wait,logical,first_stage_mount
my_bigball      /my_bigball      erofs ro wait,logical,first_stage_mount
```

`hw/boot/README.md` documents the rows and how to inject them into the
ArtisanKRNL boot ramdisk. No `boot.img` is present in this repository yet, so
no boot image was modified or built; the `originos7-s20` boot editor was not
copied because it is vivo-specific (non-SAR init patch, vivo root rc files,
density 600). `originos7-s20` and `hyperos4-s20` were not touched.

## 6. `lpmake` command template (not yet run)

Sizes are the measured rebuilt image sizes from
[`reports/rebuild-erofs.tsv`](../reports/rebuild-erofs.tsv), all multiples of
4096 bytes. `vendor` and `odm` are the Samsung images from `originos7-s20`.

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

`super.img` is **not built yet**: the rebuilt images were deleted after
measurement (only sizes and hashes are recorded), the Samsung `vendor`/`odm`
images are not in this workspace, and the neutralisation edits above are not
applied to the images yet. Building all 13 images plus `super.img` needs about
9 GB free; `/workspace` has 16 GB free now, so the blocker is the missing
assembled data, not disk space.

Checks after `lpmake`: read the table back with `lpdump`/`tools/super/lp-read.py`
(device 9,437,184,000 bytes, group `group_basic` maximum 9,432,989,696 bytes,
13 partitions at their expected sizes), cut the raw image to 9,382,658,048
bytes only if the removed tail is zero, and keep the 52 MiB margin.

## 7. Open items before building `super` and booting

- Apply the neutralisation edits (`.rc` renames/blocks, package/permission/
  VINTF removals) to the rebuilt images, then rebuild and re-measure them.
- Obtain the Samsung `x1s` `vendor`/`odm` images from `originos7-s20` and
  verify their hashes before `lpmake`.
- Inject the first-stage fstab into the ArtisanKRNL boot ramdisk and build a
  ColorOS-specific boot editor once the boot image is available.
- ColorOS 17 VNDK APEX / SELinux mapping against the Samsung API 30 vendor
  (not measured yet); reconcile ColorOS VINTF fragments with the Samsung
  vendor manifest.
- Telephony/IMS: decide the 13 review permissions and test Samsung IMS/VoLTE
  from `originos7-s20`.
- Camera (GCam + Open Camera, maximum sensor/VINTF/HIDL support), fingerprint
  (real in-display FOD), and branding (`camzzz` / `for x1s by tt:@flobrg59`,
  version line; base properties in `my_manifest/build.prop`).
- First real boot test on a phone; nothing in this repository proves that the
  port boots.
