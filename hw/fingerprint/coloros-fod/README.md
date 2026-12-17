# Empreinte sous écran (FOD) ColorOS 17 / x1s

État mesuré : voir `docs/CAMERA-FINGERPRINT.md`. En résumé, le HAL Samsung
HIDL 2.1 et ses bibliothèques sont prêts côté vendor/system, mais ColorOS
déclare `config_biometric_sensors` vide et il manque les props FOD, la
commande tactile, l'accès EFS/TEE et les règles SELinux.

## Fichiers prêts (non appliqués, non testés)

- `10-fod.prop` : props OPPO/ColorOS pour un écran 1080x2400 (coordonnées
  recalculées depuis z3s pour x1s : `540|1723|126`, icône 902/252). Pour un
  écran natif 1440x3200, utiliser `720|2298|168` et `iconsize=336` (même
  distance physique supposée, non mesurée sur le capteur). `ro.*` nécessite
  `resetprop` ou un rebuild vendor/odm, pas un simple fichier `.prop`.
- `com.oplus.software.fp.ultrasonic_support.xml` : feature lue par Settings
  ColorOS pour l'interface FOD. ColorOS 17 ne la déclare pas (seule
  `oppo.hardware.fingerprint.optical.support` est présente) ; à placer dans
  `/my_product/etc/permissions/` (ou bind-mount) après test.
- `fod-candidates.te` : règles SELinux candidates, toutes commentées, à
  n'ajouter que sur déni `avc` réel.

## Non fourni / non vérifié

- `config_biometric_sensors` : RRO source dans
  `../rro-config-biometric/` (à compiler ; overlayabilité non vérifiée).
- Montage EFS, copie `sensor_id`/`cell_id`, `fod_enable,1` dans
  `/sys/class/sec/tsp/cmd`, démarrage du HAL et trustlet TEE : décrits dans
  `docs/CAMERA-FINGERPRINT.md`, non automatisés ici.
- Aucun test d'inscription ni de déverrouillage après reboot.

Provenance : valeurs et XML repris de `camzzz67/originos7-s20`
(`hw/fingerprint/coloros-fod`, GPL-3.0-or-later) et du hotfix ColorOS 16
(`@sushnac`) ; géométrie x1s recalculée, non mesurée.
