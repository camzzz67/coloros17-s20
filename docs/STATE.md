# État du projet ColorOS 17 -> Samsung S20 (`x1s`)

Mise à jour : 2026-12-17. Dépôt :
`https://github.com/camzzz67/coloros17-s20` (branche `main`).

## 1. Acquis des tours précédents

- Port `x1s` basé sur l'OTA ColorOS 17, vendor/ODM Samsung API 30
  (`target-level="4"`, `ro.vndk.version=30`).
- Commit `1374c79` : neutralisation de 11 `.rc`, 5 `.rc` édités, 16 packages,
  54 permissions, 6 fragments VINTF supprimés, 13 permissions conservées pour
  revue ; 13 images EROFS reconstruites et vérifiées.
- Premier `super.img` vérifié (9 382 658 048 octets, SHA
  `0e483239…7ecf4a`) puis supprimé pour l'espace disque ; `out/boot.img`
  SHA `95934d91…6115` (ArtisanKRNL + fstab injecté).
- Outil de lecture Range EROFS : `tools/stream/erofs_range.py`.
- Commit `684227b` : scripts et rapports d'analyse (VINTF, VNDK/SELinux,
  IMS, caméra/empreinte, branding), correctifs prêts mais non appliqués.

## 2. Livré ce tour (2026-12-17)

- **APEX VNDK 30** : `out/com.android.vndk.v30.apex` (114 761 728 o, SHA
  `af0c5575…6eb97b`) vérifié, inspecté (286 `.so` 32 bits + 286 64 bits,
  listes LLNDK/VNDK, pas de `/bin` ni `linkmapper`) et installé dans le
  `system` à `/system/apex/com.android.vndk.v30.apex`. `apexd` ColorOS scanne
  `/system/apex` et monte sous `/apex/com.android.vndk.v30` ; aucun lien ni
  renommage. `ro.vndk.version=30` vient du vendor Samsung.
- **Arbre system** : matrice VINTF vide `level="4"`
  (`/system/etc/vintf/compatibility_matrix.4.xml`), mapping SELinux 30.0
  (`/system/etc/selinux/mapping/30.0.cil` et `30.0.compat.cil`), branding
  About phone `for x1s by tt:@flobrg59` dans `system/build.prop` (clés
  `ro.build.display.id` et `ro.build.display.id.show`). Neutralisation
  existante conservée (`privapp-permissions-qti.xml` retiré).
- **`media.c2`** : rien retiré. Framework ColorOS déclare `software`,
  vendor Samsung déclare `sec_c2` ; noms d'instance différents. Risque de
  message VINTF croisé non bloquant à vérifier dans `logcat` au boot.
- **`system.img`** : 906 604 544 o, SHA
  `f5e2b439f6f0a79e18f858e0a493bd1beb06bb8dcc2233160082eb74620ccb8f`
  (+91 676 672 o vs stock ; +53 534 720 o vs ancien system), EROFS legacy
  `feature_incompat=0`, fsck rc 0, 4 fichiers ajoutés présents, 0 diff.
- **Autres partitions** : les 12 autres images EROFS reconstruites
  (`my_stock` avec 5 colis `del-app` retirés, `system_ext` et `product`
  neutralisés, les 9 autres à l'identique) ; `vendor` et `odm` Samsung
  inchangés. Toutes vérifiées `labels=0 owner=0 mode=0 cap=0 struct=0
  size=0`.
- **`super.img`** : 13 partitions, 9 382 658 048 o, SHA
  `64b0139bf25dc911efb27d8a64ee4ffd257c327d866f2c82d7e9e16f969e6d6b`,
  `verify_super.py` sans erreur, marge 514 846 720 o (491,0 MiB) sous la
  coupe et 569 372 672 o (543,0 MiB) sous le device. Conservé dans
  `work/super/super.img` (8 859 582 464 o alloués, 9 382 658 048 o logiques).
- **Outil** : `tools/build/rebuild_one.py` capture maintenant la sortie de
  `meta` par un tube ; cela corrige une collision d'inode fakeroot qui
  faisait échouer le rebuild (`IsADirectoryError` sur stdout). Aucun effet
  sur le contenu des images.
- Détails et preuves : `reports/APPLIED.md`, `reports/BUILD-super.md`,
  `reports/rebuild-erofs.tsv`, `reports/neutralize-applied.tsv`.
- Aucun zip, aucune release, aucun flash.

## 3. Correctifs : état

| Domaine | Fichiers | État |
|---|---|---|
| VINTF | `hw/vintf/compatibility_matrix.4.xml`, `install-matrix4.sh`, `README.md` | **Appliqué** dans `system` ce tour (système + super) ; non testé au boot |
| VNDK 30 | `hw/vndk/fetch.sh`, `pdl.py`, `install-apex.sh`, `README.md` | **Appliqué** : APEX dans `/system/apex/` ; non testé au boot |
| SELinux | `hw/sepolicy/mapping/30.0.cil.b64`, `30.0.compat.cil`, `unpack.sh`, `install-mapping.sh`, `README.md`, `hw/sepolicy/README.md` | Mapping 30.0 **posé dans `system`** ; compilation `secilc` contre ColorOS **non testée** |
| Branding | `hw/ui/branding/module/*`, `apply-branding.sh`, `README.md`, `hw/ui/props/01-branding-coloros17.prop` | **Appliqué** dans `system/build.prop` ; module non testé |
| IMS | `hw/ims/README.md`, `carrierconfig/`, `apns/`, `props/`, `sepolicy/radio_vendor.te` | Ouvert : 9 permissions gardées / 4 retirées ; RRO non compilée ; stack IMS absente |
| Empreinte | `hw/fingerprint/rro-config-biometric/`, `coloros-fod/*`, `README.md` | Ouvert : sources/props prêtes ; RRO non compilée ; non appliqué |

## 4. Limites et risques ouverts

- **Aucun boot réel, aucun flash, aucun test téléphone.** Aucune preuve de
  fonctionnement ; le SHA et les vérifs prouvent seulement l'intégrité des
  fichiers et des images.
- **Probabilité honnête de boot : faible, ~10–15 %.** Estimation raisonnée :
  vendor/ODM Samsung API 30 greffés sur framework ColorOS 17, politique
  SELinux non compilée par `secilc`, HAL/IMS/empreinte non validés, aucun
  retour runtime. Ce n'est pas une mesure.
- **Compilation `secilc` non exécutée** (politique ColorOS 17 202604 + mapping
  30.0 + `plat_pub_versioned.cil`/`vendor_sepolicy.cil` Samsung) : un échec
  ferait échouer `init` avant le framework.
- **`media.c2`** : noms d'instance `software` et `sec_c2` distincts ; un
  contrôle VINTF croisé peut produire un message au boot. À vérifier dans
  `logcat -b all` ; choix de ne rien retirer documenté dans
  `reports/APPLIED.md`.
- **IMS/radio** : pas d'AIDL radio côté vendor Samsung (HIDL 1.5 Samsung
  présent), pas de stack IMS radio complète ; VoLTE non fonctionnel sans
  intégration IMS.
- **Empreinte** : `config_biometric_sensors` vide ; RRO à compiler (`aapt2`
  absent) ; overlayabilité inconnue ; géométrie FOD non mesurée.
- **Branding** : le module RRO n'est pas compilé ; seul `system/build.prop`
  est patché. L'import `/mnt/vendor/my_manifest/build.prop` de l'ODM ColorOS
  est perdu avec l'ODM Samsung.
- **RRO CarrierConfig/empreinte** non compilées ; aucun test appareil.
- **APEX** : `ro.vndk.version=30` fourni par le vendor Samsung ; le montage
  `/apex/com.android.vndk.v30` et les liens linkerconfig restent à confirmer
  au boot.
- **Espace** : `super.img` conservé dans `work/` (non suivi Git) ; aucun zip
  construit ce tour. `df` final : `/workspace` 32 G dont 23 G libres ; `/`
  9,8 G dont 9,5 G libres.

## 5. Suite recommandée

1. Tester `secilc` hors téléphone (politique + mapping + vendor Samsung) et
   corriger les erreurs avant tout boot.
2. Premier boot sur téléphone (uniquement quand demandé) : vérifier
   `/apex/com.android.vndk.v30`, `checkvintf`, `dmesg` et `logcat -b all`
   (`avc: denied`, `vintf`, `media.c2`), About phone, caméra, radio,
   empreinte.
3. Compiler et tester les RRO CarrierConfig et empreinte ; appliquer les props
   FOD via resetprop pour test.
4. Intégrer IMS/radio Samsung puis seulement évaluer data/appels/VoLTE.
5. Ne construire un zip ou une release qu'après validation de ces étapes.
