# d. Caméra et empreinte : état des HAL

## Caméra

### Ce qui est présent et prêt

- ColorOS `/system/lib64` contient **toutes les bibliothèques HIDL caméra** :
  `android.hardware.camera.provider@2.4` (187 168 B), `@2.5` (136 216 B),
  `@2.6` (203 120 B), `@2.7` (152 976 B), `camera.device@1.0` (369 696 B) et
  3.2–3.7, `common@1.0`, metadata 3.2–3.6, plus les bibliothèques AIDL
  `provider-V3-ndk`, `device-V3-ndk`, `common-V1-ndk` ;
  `libcameraservice.so` 5 500 928 B.
- Manifest ColorOS `cameraservice` : HIDL
  `android.frameworks.cameraservice.service@2.2` + AIDL v3.
- Vendor Samsung : HIDL `android.hardware.camera.provider@2.6` instance
  `legacy/0` + extension `vendor.samsung.hardware.camera.provider@4.0` (pas de
  provider AIDL).
- Différence clé avec le port vivo de référence : les 10 bibliothèques
  `NEEDED` caméra sont présentes côté system ColorOS (le vivo n'avait pas
  provider 2.4–2.6). La chaîne HIDL provider 2.6 ↔ framework ColorOS est donc
  disponible côté bibliothèques ; la matrice niveau 4 vide évite d'exiger un
  provider caméra AIDL.

### Ce qui manque / risques

1. **Accès du HAL vendor aux bibliothèques system** : le vendor Samsung est
   lié au VNDK 30 ; sans `com.android.vndk.v30.apex` (voir
   `docs/VNDK-SELINUX.md`) ou copie explicite dans `/vendor/lib64`, les
   dépendances hors VNDK peuvent manquer. Le VNDK couvre les bibliothèques
   `camera.provider@2.6`/`device`/metadata nécessaires côté vendor si elles
   sont dans le VNDK ; à confirmer par `ldd`/logcat.
2. **SELinux** : aucun domaine/règle caméra Samsung vérifié contre la
   politique ColorOS 17 (déni `avc` possible pour les nodes caméra, DMA, TEE,
   configs).
3. **Configs/vendor Samsung** : les configs caméra Samsung et dépendances
   propriétaires (libs `libsec*`, firmware) sont dans le vendor, non mesurées
   ici ; pas de test d'ouverture caméra.
4. **Verdict** : prêt côté framework/bibliothèques HIDL (contrairement au
   vivo), **non prouvé** sans VNDK 30 + SELinux + test matériel.

## Empreinte (fingerprint 2.1, FOD)

### Ce qui est prêt

- ColorOS `/system/lib64` contient HIDL `fingerprint@2.1` (219 512 B),
  `@2.2` (202 720 B), `@2.3` (152 416 B) ; le `NEEDED @2.1` du HAL Samsung
  est donc résolu côté system (problème de bibliothèque du vivo résolu).
- `services.jar` contient les classes HIDL 2.1, `HidlToAidlSensorAdapter`,
  `FingerprintSensorConfigurations`, `isHidlDisabled`, et des hooks Oplus
  (`vendor.oplus.hardware.biometrics.fingerprint@2.1`,
  `vendor.fingerprint.aidl.support`).
- Vendor Samsung : HIDL fingerprint 2.1 instance `default` + extension
  Samsung 3.0.
- Features présentes : `android.hardware.fingerprint` et
  `oppo.hardware.fingerprint.optical.support` (dans
  `my_product/etc/permissions/android.hardware.fingerprint.xml` et
  `com.oppo.features_allnet_android.xml`) ; overlays UI
  `SystemUIFingerprintRes_17_0_New_*` présents ; Settings lit
  `persist.vendor.fingerprint.optical.iconlocation/iconsize/sensor_type`.

### Ce qui manque / bloque

1. **`config_biometric_sensors` est vide** : dans `framework-res.apk`,
   l'array `0x01070035` (`config_biometric_sensors`) a un `ARSCComplex`
   count=0 (aucune entrée `0:2:15`), et `config_fingerprintAidlInstances` est
   absent. Sans déclaration du capteur, AuthService ne crée aucun capteur et
   le HAL 2.1 n'est pas utilisé même s'il tourne.
   - Correctif prêt : source RRO statique `hw/fingerprint/rro-config-biometric/`
     (cible `android`, entrée `0:2:15`) — **non compilée** (`aapt2` absent) ;
     l'overlayabilité de la ressource ColorOS n'est pas vérifiée. Si
     l'overlay est rejeté (`not overlayable`), il faudra patcher
     `framework-res.apk`.
2. **Props FOD absentes** : `hw/fingerprint/coloros-fod/10-fod.prop` fournit
   `persist.vendor.fingerprint.sensor_type=ultrasonic`,
   `ro.vendor.fingerprint.type=udfps`,
   `ro.vendor.fingerprint.sensor_location=540|1723|126`,
   `persist.vendor.fingerprint.optical.iconlocation=902`, `iconsize=252`,
   `iconnumber=1` (1080x2400 ; alternative native 1440x3200 :
   `720|2298|168`, `iconsize=336`). Géométrie recalculée depuis z3s, **non
   mesurée** sur x1s. Nécessite `resetprop` ou rebuild vendor/odm.
3. **Feature UI FOD** : `com.oplus.software.fp.ultrasonic_support` n'est pas
   trouvée dans ColorOS 17 (seule `oppo.hardware.fingerprint.optical.support`
   existe). XML prêt :
   `hw/fingerprint/coloros-fod/com.oplus.software.fp.ultrasonic_support.xml`
   à placer dans `/my_product/etc/permissions/` (ou bind-mount), non testé.
4. **EFS / capteur / TEE** : monter `/efs` (lecture seule de préférence),
   copier `sensor_id` vers `/data/vendor/biometrics/meta/`, écrire `cell_id`
   depuis `/sys/class/lcd/panel/cell_id`, permissions `system:system` 770 sur
   `/data/vendor/biometrics` et `/efs/biometrics`, démarrer le HAL Samsung
   (service init ou binaire) et vérifier le trustlet TEE. Non automatisé ici.
5. **Tactile FOD** : `fod_enable,1` dans `/sys/class/sec/tsp/cmd` (avec
   `fix_active_mode`, `aot_enable`, `aod_enable`, `spay_enable`) ; sans cela
   le cercle peut apparaître mais les touches ne sont pas remontées.
6. **SELinux** : règles candidates commentées dans
   `hw/fingerprint/coloros-fod/fod-candidates.te` ; aucune règle active.
7. **Verdict** : HAL et bibliothèques prêts ; **pas opérationnel** sans RRO
   `config_biometric_sensors`, props FOD, EFS/TEE, TSP et SELinux. Aucun test
   d'inscription ni de déverrouillage après reboot.
