# Analyse statique ColorOS 17 -> Samsung x1s (API 30), par Range

Date : 2026-12-17. Aucun téléphone, aucun flash, aucune reconstruction super
ou zip. Source : OTA ColorOS 17 lue via HTTP Range avec
`tools/stream/erofs_range.py` (EROFS, blocs de 4096, 65 partitions).
Seuls les fichiers nécessaires ont été lus/streamés ; gros APK temporaires
supprimés après mesure. Les conclusions sont dans `docs/VINTF.md`,
`docs/VNDK-SELINUX.md`, `docs/IMS.md`, `docs/CAMERA-FINGERPRINT.md`,
`docs/BRANDING.md`.

## 1. VINTF

- Manifest system ColorOS : `/system/etc/vintf/manifest.xml` 2 704 B, SHA256
  `de4a641a2dfe54a75f05ee0c8ec7374c836464cf1670ad15952094bc021864c0`,
  `version="9.0" type="framework"`, 13 entrées HAL.
- 10 fragments system = 12 entrées ; manifest system_ext = 2 entrées ;
  fragments system_ext restants = 2 (allocator, mosey) ; fragments product
  restants = 0. Stock 35 entrées, 6 retirées, 29 restantes.
  Détail complet dans `reports/vintf-fragments.tsv`.
- Matrices framework : 202404 (86 HAL), 202504 (88), 202604 (92 entrées,
  90 noms uniques, 91 AIDL + 1 native `mapper 5.0`, toutes requises), 7 (99),
  8 (89), 6.android17 (level 6, 0 HAL), device.xml (370 HAL, sans level).
  Aucune matrice level 4.
- Vendor Samsung : manifest 2.0 `type="device" target-level="4"`, 48 HAL +
  44 fragments = 92 HAL ; matrice device 12 HAL toutes optionnelles,
  vendor-ndk 30, system-sdk 29 ; `ro.vndk.version=30`. FCM 202604 : 63/90
  noms non servis par Samsung, 27/90 servis par nom. Conflit de nom :
  `android.hardware.media.c2` (framework `software` vs vendor `sec_c2`).
- Preuve des fichiers HAL : `/tmp/coloros_probe/xml` (extraits supprimés
  après rédaction) et `work/probe/listing2.txt`.

## 2. VNDK / APEX et SELinux

- `/system/apex` : 36 APEX, aucun `com.android.vndk.v*` ; system_ext 2 ;
  product 1. `/system/lib64` : 938 fichiers, aucun VNDK hors
  `libcodec2_vndk.so`/`libvndksupport.so`.
- APEX VNDK 30 référence : 114 761 728 B, SHA256
  `af0c5575e50d067e46bf40a732dc27abbed87c57728d761d08e0c8e9bc6eb97b`.
- SELinux plateau : `plat_sepolicy.cil` 3 306 987 B, SHA256
  `00dce82b92786b04e9d39c18aa91c7479802abe630ce1005fbadb2122b5f09a5` ;
  2 135 types, 5 686 `neverallow`, `policycap functionfs_seclabel` ; un type
  `sec_*` (`sec_key_att_app_id_provider_service`).
- Hashes mapping : plate `4fa400e7…5b`, system_ext `a1e411b5…4d`, product
  `79010877…b5`.
- Mappings présents : 202404(+compat), 202504(+compat), 202604, 31.0–34.0
  (+compat 31–34). **Aucun 30.0** dans system, system_ext ou product.
- Vendor Samsung : `plat_sepolicy_vers.txt=30.0`, `plat_pub_versioned.cil`
  954 205 B, `vendor_sepolicy.cil` 1 470 342 B, pas de précompilé vendor ;
  précompilé ODM A11 994 310 B SHA `d39d98c3…`, empreintes `da13f4…`
  `cdb5…` `38ac…` ≠ ColorOS → rejeté par init, compilation nécessaire.
- Mapping 30.0 : `30.0.cil.b64` 15 736 B (gzip), SHA
  `2d0bf60494151ae3dda5ada76d9577c9d70a7c43e34df6355f0e21e2b874fe4d` →
  `30.0.cil` 123 876 B SHA
  `006abf977df336c7f53cce48d1a9fa076f8b73bb2e29334828132cc7732b58fd` ;
  `30.0.compat.cil` 2 759 B SHA
  `b4801a3a99cfa52c22f557eb4ee5814d49eb1a1e0a568933ca9e6910f0960b77`.
  `unpack.sh` testé : reconstruit et vérifie le SHA.

## 3. IMS / téléphonie

- 13 permissions tranchées dans `reports/ims-permissions-13.tsv` : 9
  gardées, 4 retirées (`UimService.xml`, `lpa.xml`,
  `vendor.qti.imsdatachannel.xml`, `vendor.qti.imsdcservice.xml`).
- Jars `/product/framework` : `uimgbalibrary.jar` 8 394 B,
  `uimgbamanagerlibrary.jar` 7 142 B, `uimservicelibrary.jar` 104 898 B,
  `ims-ext-common.jar` 205 998 B, `qti-telephony-hidl-wrapper-prd.jar`
  29 978 B ; **`uimlpalibrary.jar` absent** ; `qti-telephony-utils-prd.jar`
  absent. `/system_ext/framework` : `vendor.qti.imsdatachannel.jar` 66 634 B,
  `vendor.qti.ims.datachannelservice-V3-java.jar` 70 344 B.
- Apps : `CarrierConfig.apk` 308 591 B, `ImsServiceEntitlement.apk`
  6 793 924 B, `ImsDataChannelService.apk` 139 678 B, `uimgbaservice.apk`
  29 086 B, `uimremoteclient.apk` 127 264 B, `uimremoteserver.apk`
  114 976 B ; `EuiccGoogle`, `GoogleDialer`, `Messages`.
- Vendor Samsung : HIDL `android.hardware.radio@1.5` (slot1/2),
  `radio.config@1.1`, `ISap@1.2`, `vendor.samsung.hardware.radio@2.2`,
  bridge, channel. ColorOS garde HIDL radio 1.0–1.6, deprecated@1.0,
  config@1.0, radio-V2-ndk dans `/system/lib64`. Aucune stack IMS radio
  Samsung/AOSP dans ColorOS.

## 4. Caméra / empreinte

- Caméra ColorOS `/system/lib64` : HIDL provider@2.4 187 168 B, @2.5
  136 216 B, @2.6 203 120 B, @2.7 152 976 B ; device@1.0 369 696 B,
  device 3.2–3.7, common@1.0, metadata 3.2–3.6 ; AIDL provider-V3-ndk,
  device-V3-ndk, common-V1-ndk ; `libcameraservice.so` 5 500 928 B. Manifest
  cameraservice : HIDL 2.2 + AIDL 3. Vendor Samsung : HIDL
  camera.provider@2.6 `legacy/0` + `vendor.samsung.hardware.camera.provider@4.0`.
- Empreinte ColorOS `/system/lib64` : HIDL fingerprint@2.1 219 512 B, @2.2
  202 720 B, @2.3 152 416 B. Vendor Samsung : HIDL 2.1 default + extension
  Samsung 3.0. `services.jar` contient classes HIDL 2.1,
  `HidlToAidlSensorAdapter`, `FingerprintSensorConfigurations`,
  `isHidlDisabled`, hooks Oplus.
- `framework-res.apk` : array `config_biometric_sensors` (0x01070035)
  **vide** (ARSCComplex count=0, aucune entrée `0:2:15`) ;
  `config_fingerprintAidlInstances` absent. Aucun overlay testé ne le déclare
  (product/my_product/my_stock/vendor/odm ; `oplus-framework-res.apk` sans
  token).
- Features : `android.hardware.fingerprint`,
  `oppo.hardware.fingerprint.optical.support` présentes ;
  `com.oplus.software.fp.ultrasonic_support` absente ; overlays
  `SystemUIFingerprintRes_17_0_New_*` présents ; Settings lit
  `persist.vendor.fingerprint.optical.iconlocation/iconsize/sensor_type`.

## 5. Branding

- `Settings.apk` : 280 126 639 B, SHA256 `3d4f8acf…` ; lecture par
  `AboutPhoneDisplayUtils.getPhoneSoftwareVersionSummary`, relais par
  `OplusBuildNumberPreferenceController` /
  `OplusSoftwareVersionPreferenceController.getSummary()` et
  `ExpUstUtils.getSoftwareVersion()`.
- Props stock : `my_manifest/build.prop` `ro.build.display.id` et
  `ro.build.display.id.show` = `CPH2747_17.0.1.203(EX01)` ;
  `system/build.prop` et `product/etc/build.prop` =
  `CP2A.260605.016 release-keys` ; `odm/build.prop` = `CPH2745_11_A.01` ;
  `ro.build.version.oplusrom.display` = 17.0.1 / 17.0. Absentes :
  `persist.sys.oplus.ota_ver_display`, `ro.version.softwareconfidential`,
  `ro.build.time.fix`, `sys.build.display.id`,
  `ro.vendor.oplus.exp.version`, `ro.build.version.display_id_confidential`.
- `odm/build.prop` lignes 159–160 importe `/odm/etc/${ro.boot.prjname}/build.prop`
  et `/mnt/vendor/my_manifest/build.prop` : import perdu si l'ODM est
  remplacé par l'ODM Samsung.

## 6. Nettoyage / espace

Fichiers temporaires supprimés après rédaction (`/tmp/coloros_probe`,
`/tmp/oplus_fp_perm.xml`, etc.) ; images EROFS et APEX non conservées ;
espace libre vérifié ≥ 2 Go (voir sortie finale).
