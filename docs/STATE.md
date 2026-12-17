# État du projet ColorOS 17 -> Samsung S20 (`x1s`)

Mise à jour : 2026-12-17. Dépôt :
`https://github.com/camzzz67/coloros17-s20` (branche `main`).

## 1. Acquis des tours précédents

- Port `x1s` basé sur l'OTA ColorOS 17, vendor/ODM Samsung API 30
  (`target-level="4"`, `ro.vndk.version=30`).
- Commit `1374c79` : neutralisation de 11 `.rc`, 5 `.rc` édités, 16 packages,
  54 permissions, 6 fragments VINTF supprimés, 13 permissions conservées pour
  revue ; 13 images EROFS reconstruites et vérifiées.
- `super.img` vérifié (9 382 658 048 octets, SHA
  `0e483239…7ecf4a`) puis supprimé pour l'espace disque ; `out/boot.img`
  SHA `95934d91…6115` (ArtisanKRNL + fstab injecté).
- Outil de lecture Range EROFS : `tools/stream/erofs_range.py`.

## 2. Analyse statique de ce tour (sans téléphone, sans flash)

- a. VINTF : `docs/VINTF.md`, `reports/vintf-fragments.tsv`.
- b. VNDK/APEX + SELinux : `docs/VNDK-SELINUX.md`,
  `reports/ANALYSE-RANGE.md`.
- c. Téléphonie/IMS : `docs/IMS.md`, `reports/ims-permissions-13.tsv`.
- d. Caméra/empreinte : `docs/CAMERA-FINGERPRINT.md`.
- e. Branding : `docs/BRANDING.md`.

## 3. Correctifs prêts dans le dépôt

| Domaine | Fichiers | État |
|---|---|---|
| VINTF | `hw/vintf/compatibility_matrix.4.xml`, `install-matrix4.sh`, `README.md` | Prêt à appliquer sur arbre system ; non appliqué/testé |
| VNDK 30 | `hw/vndk/fetch.sh`, `pdl.py`, `install-apex.sh`, `README.md` | Scripts prêts ; APEX 114,8 Mo non téléchargé (coût 1660 s / 12,2 GiB) |
| SELinux | `hw/sepolicy/mapping/30.0.cil.b64`, `30.0.compat.cil`, `unpack.sh`, `install-mapping.sh`, `README.md`, `hw/sepolicy/README.md` | Mapping prêt et vérifié par SHA ; compilation `secilc` contre ColorOS non testée |
| IMS | `hw/ims/README.md`, `carrierconfig/`, `apns/`, `props/`, `sepolicy/radio_vendor.te` | 9 permissions gardées / 4 retirées ; RRO non compilée ; stack IMS absente |
| Empreinte | `hw/fingerprint/rro-config-biometric/`, `coloros-fod/*`, `README.md` | Sources/props prêtes ; RRO non compilée ; non appliqué |
| Branding | `hw/ui/branding/module/*`, `apply-branding.sh`, `README.md`, `hw/ui/props/01-branding-coloros17.prop` | Module + patch d'arbre prêts ; non testé sur téléphone |

## 4. Limites et risques ouverts

- Aucun boot/flash avec ces correctifs ; aucune preuve de fonctionnement.
- Sans `com.android.vndk.v30.apex`, aucun HAL vendor Samsung ne se lie au VNDK.
- Mapping 30.0 + politique ColorOS 17 + vendor Samsung : compilation `secilc`
  non exécutée ; dénis runtime possibles.
- Matrice niveau 4 vide requise pour `checkvintf` ; conflit de nom
  `android.hardware.media.c2` (software vs sec_c2) à vérifier au boot.
- AIDL radio absent du vendor (HIDL 1.5 Samsung présent) ; pas de stack IMS
  radio -> VoLTE non fonctionnel sans intégration IMS.
- `config_biometric_sensors` vide ; RRO empreinte à compiler et
  overlayabilité inconnue ; géométrie FOD recalculée non mesurée.
- Branding : import `/mnt/vendor/my_manifest/build.prop` de l'ODM ColorOS
  perdu avec l'ODM Samsung ; utiliser le module ou patcher tous les
  `build.prop`.
- RRO CarrierConfig/empreinte non compilées (`aapt2` absent) ; aucun test
  appareil.

## 5. Suite recommandée

1. Télécharger l'APEX VNDK 30 (`hw/vndk/fetch.sh`), vérifier la place dans
   `super` et l'injecter dans l'arbre system.
2. Appliquer `compatibility_matrix.4.xml`, le mapping 30.0 et le patch
   branding sur l'arbre system avant gravure EROFS ; vérifier `secilc` au
   boot (`dmesg`), `checkvintf` si disponible.
3. Compiler et tester les RRO CarrierConfig et empreinte ; appliquer les props
   FOD via resetprop pour test.
4. Tester sur téléphone : boot, logcat radio/caméra/empreinte, `avc: denied`,
   About phone, puis seulement ensuite data/appels/VoLTE.
