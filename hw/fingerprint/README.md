# Empreinte : état et correctifs prêts

Détail complet dans `docs/CAMERA-FINGERPRINT.md`.

- **Prêt** : HIDL `fingerprint@2.1` côté ColorOS `/system/lib64` (219 512 B),
  HAL Samsung 2.1 `default` + extension 3.0 côté vendor, classes HIDL 2.1 et
  adaptateurs dans `services.jar`, features `android.hardware.fingerprint` et
  `oppo.hardware.fingerprint.optical.support`, overlays UI
  `SystemUIFingerprintRes_17_0_New_*`.
- **Manque** : `config_biometric_sensors` vide dans `framework-res.apk`
  (aucune entrée `0:2:15`), props FOD, feature
  `com.oplus.software.fp.ultrasonic_support`, EFS/TEE, commande tactile
  `fod_enable,1`, règles SELinux.
- **Correctifs prêts mais non appliqués/testés** :
  - `rro-config-biometric/` : source RRO statique `0:2:15` (à compiler,
    `aapt2` absent ; overlayabilité non vérifiée) ;
  - `coloros-fod/10-fod.prop` : géométrie x1s 1080x2400 (ou 1440x3200) ;
  - `coloros-fod/com.oplus.software.fp.ultrasonic_support.xml` ;
  - `coloros-fod/fod-candidates.te` : règles SELinux candidates commentées.
