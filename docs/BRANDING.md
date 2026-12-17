# e. Branding : source du texte About phone / numéro de version

But : afficher **`for x1s by tt:@flobrg59`** au lieu du nom du développeur
(« Miguel » sur le build ColorOS 16.0.5), sans reconstruire d'image.

## 1. Où le texte est lu (preuves)

`Settings.apk` = `/system_ext/priv-app/Settings/Settings.apk`, 280 126 639 B,
SHA256 `3d4f8acf…` ; props lues par Range dans l'OTA.

| Classe / méthode (dex) | Propriété lue |
|---|---|
| `OplusSoftwareVersionPreferenceController.getSummary()` | `ro.build.display.id` |
| `ExpUstUtils.getSoftwareVersion()` | `ro.build.display.id` |
| `AboutPhoneDisplayUtils.getPhoneSoftwareVersionSummary(Context)` | `ro.build.display.id.show` **si** non vide et `ro.version.softwareconfidential == "true"` ; sinon `persist.sys.oplus.ota_ver_display` si non vide ; sinon `resolveBuildNumber()` → `Build.DISPLAY` = `ro.build.display.id` ; puis replis exp : `ro.vendor.oplus.exp.version`, `ro.build.time.fix`, `sys.build.display.id`, `ro.build.version.display_id_confidential`, `ro.build.display.ota` ; suffixe `_LOG` selon `ro.oplusupgrade.*` |
| `OplusBuildNumberPreferenceController.getSummary()` | appelle `AboutPhoneDisplayUtils.getPhoneSoftwareVersionSummary()` |
| `DeviceInfoUtils.getOplusOSVersionForUi(Context)` / `OplusDeviceInfoUtils.getOplusOSVersion()` | `ro.build.version.oplusrom.display` (ligne version ColorOS, distincte du numéro de build) |

Valeurs stock mesurées :

- `my_manifest/build.prop` : `ro.build.display.id=CPH2747_17.0.1.203(EX01)` et
  `ro.build.display.id.show=CPH2747_17.0.1.203(EX01)` (seul fichier avec
  `.show`).
- `system/build.prop` et `product/etc/build.prop` :
  `CP2A.260605.016 release-keys`.
- `odm/build.prop` : `CPH2745_11_A.01`.
- `ro.build.version.oplusrom.display` : `17.0.1` (my_manifest) / `17.0`
  (my_product).
- **Absentes** de l'OTA : `persist.sys.oplus.ota_ver_display`,
  `ro.version.softwareconfidential`, `ro.build.time.fix`,
  `sys.build.display.id`, `ro.vendor.oplus.exp.version`,
  `ro.build.version.display_id_confidential`.

## 2. Correctif exact

Poser **deux clés** et rien d'autre :

```properties
ro.build.display.id=for x1s by tt:@flobrg59
ro.build.display.id.show=for x1s by tt:@flobrg59
```

Ne pas poser `ro.version.softwareconfidential=true` ni aucune prop
`*.confidential` (la branche `.show` serait prioritaire, mais ces props
changent aussi les libellés de confidentialité). Ne pas modifier
`ro.build.version.oplusrom=` ni `ro.build.version.oplusrom.display` : ce
dernier porte la ligne « ColorOS 17.0.1 » et n'est pas la source du nom du
développeur. Optionnel seulement si l'on veut aussi remplacer cette ligne
ColorOS par le même texte :
`ro.build.version.oplusrom.display=for x1s by tt:@flobrg59` (non inclus par
défaut). Les autres props de version/OTA ne sont pas touchées.

Vigilance : l'ODM ColorOS importait `/mnt/vendor/my_manifest/build.prop`
(`odm/build.prop` lignes 159–160). Le port remplace cet ODM par celui de
Samsung : cet import disparaît sauf ajout équivalent. D'où le patch de tous
les `build.prop` ou l'override runtime.

## 3. Correctifs prêts

### Runtime, sans flasher (module Magisk / KernelSU)

`hw/ui/branding/module/` est prêt à être copié dans
`/data/adb/modules/coloros17_branding_x1s/` (aucun zip/rélease produit ici) :

- `system.prop` : les deux clés, chargées tôt par le gestionnaire root ;
- `post-fs-data.sh` : repli `resetprop -n` au démarrage (chemins Magisk,
  KernelSU, ou `magisk resetprop`) ;
- `module.prop` : métadonnées du module.

Vérifier après redémarrage : `getprop ro.build.display.id`,
`getprop ro.build.display.id.show`, puis About phone. **Non testé sur
téléphone.**

### Prochain build : patch de l'arbre system

`hw/ui/branding/apply-branding.sh` :

```sh
sh hw/ui/branding/apply-branding.sh check work/coloros17/system-root
sh hw/ui/branding/apply-branding.sh apply work/coloros17/system-root
```

Il remplace les deux clés dans chaque `build.prop` contenant
`ro.build.display.id`, ajoute `.show` dans ce fichier s'il manque, conserve
les permissions et ne modifie aucun autre fichier. À lancer avant gravure
EROFS ; aucune image n'est reconstruite dans ce tour.
`hw/ui/props/01-branding-coloros17.prop` est la copie de référence des deux
clés pour un build qui agrège des fragments `.prop`.

## 4. Limites

Aucun affichage réel sur téléphone n'a été observé ; le nom « Miguel » du
build ColorOS 16.0.5 venait très probablement de `ro.build.display.id` (ou
`.show`) surchargé par son auteur, mais la valeur exacte de son build n'est
pas dans notre OTA. Le correctif couvre les deux clés lues par Settings et le
repli `.show` ; tester sur l'appareil.
