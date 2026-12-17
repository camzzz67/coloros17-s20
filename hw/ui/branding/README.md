# Branding About phone / numéro de version

But : afficher **`for x1s by tt:@flobrg59`** à la place du nom du développeur
(« Miguel » sur le build ColorOS 16.0.5), sans reconstruire d'image.

## Source exacte dans ColorOS 17

Mesures dans `Settings.apk` (`/system_ext/priv-app/Settings/Settings.apk`,
280 126 639 o, sha256 `3d4f8acf…`) et les props de l'OTA :

| Élément | Source lue |
|---|---|
| `OplusSoftwareVersionPreferenceController.getSummary()` | `ro.build.display.id` |
| `ExpUstUtils.getSoftwareVersion()` | `ro.build.display.id` |
| `AboutPhoneDisplayUtils.getPhoneSoftwareVersionSummary()` | `ro.build.display.id.show` si non vide **et** `ro.version.softwareconfidential == "true"` ; sinon `persist.sys.oplus.ota_ver_display` si non vide ; sinon `Build.DISPLAY` = `ro.build.display.id` ; puis replis exp (`ro.vendor.oplus.exp.version`, `ro.build.time.fix`, `sys.build.display.id`, `ro.build.version.display_id_confidential`, `ro.build.display.ota`) |
| `OplusBuildNumberPreferenceController.getSummary()` | appelle `AboutPhoneDisplayUtils.getPhoneSoftwareVersionSummary()` |
| `DeviceInfoUtils.getOplusOSVersionForUi()` / `OplusDeviceInfoUtils.getOplusOSVersion()` | `ro.build.version.oplusrom.display` (ligne version ColorOS, distincte du numéro de build) |

Valeurs stock : `my_manifest/build.prop` porte
`ro.build.display.id=CPH2747_17.0.1.203(EX01)` et
`ro.build.display.id.show=CPH2747_17.0.1.203(EX01)` ; `system/build.prop` et
`product/etc/build.prop` portent `CP2A.260605.016 release-keys` ;
`odm/build.prop` `CPH2745_11_A.01`. Les clés
`persist.sys.oplus.ota_ver_display`, `ro.version.softwareconfidential`,
`ro.build.time.fix`, `sys.build.display.id`, `ro.vendor.oplus.exp.version`
et `ro.build.version.display_id_confidential` sont **absentes** de l'OTA.

## Correctif exact

Poser les deux clés (et rien d'autre) :

```properties
ro.build.display.id=for x1s by tt:@flobrg59
ro.build.display.id.show=for x1s by tt:@flobrg59
```

Ne pas poser `ro.version.softwareconfidential=true` ni de prop `*.confidential`
(la branche `.show` serait prioritaire, mais ces props changent aussi les
libellés de confidentialité). Ne pas toucher à
`ro.build.version.oplusrom=` (niveau API/version) ni à
`ro.build.version.oplusrom.display` (ligne ColorOS). Si l'on veut **aussi**
remplacer la ligne « ColorOS 17.0.1 » par le même texte, ajouter seulement
alors `ro.build.version.oplusrom.display=for x1s by tt:@flobrg59` : ce n'est
pas inclus par défaut.

Point de vigilance : l'ODM ColorOS importait
`/mnt/vendor/my_manifest/build.prop` (`odm/build.prop` lignes 159-160). Le port
remplace cet ODM par celui de Samsung : cet import disparaît sauf ajout
équivalent. D'où le patch de tous les `build.prop` ou l'override runtime.

## 1. Runtime, sans flasher (module Magisk / KernelSU)

Le dossier `module/` est prêt à être copié dans
`/data/adb/modules/coloros17_branding_x1s/` (ou empaqueté plus tard par
l'utilisateur ; aucun zip n'est produit ici) :

- `system.prop` : les deux clés, chargées tôt par le gestionnaire root ;
- `post-fs-data.sh` : repli `resetprop -n` au démarrage (chemins Magisk,
  KernelSU, ou `magisk resetprop`) ;
- `module.prop` : métadonnées.

Vérifier après redémarrage : `getprop ro.build.display.id` et
`getprop ro.build.display.id.show`, puis About phone. **Non testé sur
téléphone.**

## 2. Prochain build : patch de l'arbre system

```sh
sh hw/ui/branding/apply-branding.sh check work/coloros17/system-root
sh hw/ui/branding/apply-branding.sh apply work/coloros17/system-root
```

Le script remplace les deux clés dans chaque `build.prop` qui contient
`ro.build.display.id`, ajoute `.show` dans ce fichier s'il manque, conserve
les permissions et ne modifie aucun autre fichier. À lancer avant la gravure
EROFS ; aucune image n'est reconstruite dans ce tour.
