# APN opérateurs français

`apns-conf-fr.xml` est un fragment à **fusionner** dans le fichier
`/product/etc/apns-conf.xml` de ColorOS 17 (ne pas le remplacer : les APN
d'itinérance doivent être gardés). Données seulement (`type="default,supl"`),
MMS non fournis (proxy/port variables selon l'offre).

Vérifier sur le téléphone :

```sh
adb shell content query --uri content://telephony/carriers \
  --projection name:apn:mcc:mnc:type:numeric
adb shell dumpsys telephony.registry | grep -iE 'apn|data'
adb logcat -b radio -d | grep -i apn
```

Provenance : `camzzz67/originos7-s20` `hw/ims/apns` (GPL-3.0-or-later),
adapté à ColorOS 17 ; valeurs APN publiques.
