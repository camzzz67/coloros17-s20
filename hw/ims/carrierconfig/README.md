# RRO CarrierConfig France (VoLTE)

Source Android d'un overlay statique (RRO) pour `com.android.carrierconfig` :
Orange, SFR, Bouygues Telecom et Free Mobile (MCC 208). Il met
`carrier_volte_available_bool=true`, laissant WFC/VT à `false` faute de
stack ePDG/VT. Voir `res/xml/vendor.xml`.

## Compilation (non faite ici, `aapt2` absent)

```sh
aapt2 compile --dir res -o res.zip
aapt2 link -o CarrierConfigFrRRO.apk --manifest AndroidManifest.xml \
  -I "$ANDROID_HOME/platforms/android-37/android.jar" res.zip
```

Adapter le chemin de `android.jar` à la plateforme installée. Installer
l'APK dans `/system_ext/overlay/` ou `/product/overlay/` (pas `/vendor`),
puis vérifier que l'overlay est activé (`cmd overlay list | grep -i carrier`).
L'APK doit être signé de façon acceptée par le système ; non testé ici.

Provenance : `camzzz67/originos7-s20` `hw/ims/carrierconfig` (GPL-3.0-or-later),
adapté (package `org.coloros17s20.carrierconfig.fr`, cible ColorOS 17).
