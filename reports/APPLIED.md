# Correctifs appliqués au `system` ColorOS 17 (x1s) — 2026-12-17

Ce rapport décrit ce qui a été appliqué dans l'arbre `system`, l'image
reconstruite et les preuves mesurées. Aucun téléphone n'a été utilisé, aucun
flash et aucun zip n'ont été produits.

## 1. APEX VNDK 30

### Téléchargement et empreinte

- `sh hw/vndk/fetch.sh out` : archive pixeldrain `Ue82KWZf`,
  `images/system.img.gz` (4 486 410 610 octets) lue par tranches puis
  supprimée avec `system.img` par le script. Téléchargement terminé en 60 s.
- `out/com.android.vndk.v30.apex` : **114 761 728 octets**, SHA-256
  **`af0c5575e50d067e46bf40a732dc27abbed87c57728d761d08e0c8e9bc6eb97b`**
  (taille et hash conformes à l'attendu).

### Contenu inspecté

- `AndroidManifest.xml` : paquet `com.android.vndk.v30`, `versionCode="1"`,
  `android:hasCode="false"`.
- `apex_manifest.pb` (24 octets) : uniquement le nom
  `com.android.vndk.v30` (champ 1) et la version `1` (champ 2). Aucun champ
  `vndkVersion` ; le manifeste ne déclare donc pas de version VNDK
  supplémentaire.
- Racine du payload `apex_payload.img` : `/etc`, `/lib`, `/lib64`,
  `/apex_manifest.pb` (plus `lost+found`). **Pas de répertoire `/bin` ni de
  fichier `linkmapper`** dans cet APEX ; le mapping de liaison est porté par
  les listes `/etc/*.libraries.30.txt`.
- Listes VNDK :
  - `/etc/llndk.libraries.30.txt` : 22 bibliothèques ;
  - `/etc/vndkcore.libraries.30.txt` : 254 ;
  - `/etc/vndksp.libraries.30.txt` : 36 ;
  - `/etc/vndkprivate.libraries.30.txt` : 5 ;
  - `/etc/vndkproduct.libraries.30.txt` : 0 (fichier vide).
- Bibliothèques : **286 fichiers `.so` dans `/lib64`** et **286 dans `/lib`**
  (32 et 64 bits). Exemples : `libbase.so` (254 048 o),
  `libcutils.so` (70 344 o), `libutils.so` (122 920 o),
  `libhidlbase.so` (694 976 o), `libc++.so` (710 816 o), `libsqlite.so`
  (1 196 344 o), `libz.so` (90 720 o).

### Version `ro.vndk.version` et chemin de chargement

- `ro.vndk.version=30` n'est pas défini par l'APEX ni par le system ColorOS :
  il est fourni par le vendor Samsung x1s (`/default.prop` du `vendor.img` :
  `ro.vndk.version=30` ; `ro.vendor.build.version.sdk=30`). Le manifeste VINTF
  vendor est `version="2.0" type="device" target-level="4"`.
- `apexd` ColorOS (`/system/bin/apexd`, service `/system/etc/init/apexd.rc`)
  scanne `/system/apex`, `/system_ext/apex`, `/product/apex` et monte chaque
  APEX sous `/apex/%s` (chaînes `/apex/%s`, `/system/apex`,
  `/apex/apex-info-list.xml`). `apexd` connaît aussi
  `apex.proto.ApexManifest.vndkVersion` et la propriété `ro.vndk.version`.
- `/system/etc/linker.config.pb` (1 207 o, SHA-256
  `f9782b93cc1e7bd9989fd145380850ff2df5196cb1a314b6a8a41fe78eec076c`)
  contient les bibliothèques plate `libvndksupport.so` et `libapexsupport.so`
  (champs protobuf 3/4) ; il ne contient pas de chemin `/apex` en dur.
  `/linkerconfig` est vide dans l'image : les liens sont générés au boot par
  `apexd`/linkerconfig à partir des manifestes APEX et de
  `/apex/apex-info-list.xml`.
- Conclusion : le fichier doit être placé exactement dans
  **`/system/apex/com.android.vndk.v30.apex`** ; `apexd` l'active sous
  **`/apex/com.android.vndk.v30`**. Aucun lien symbolique ni renommage n'est
  nécessaire.

Le script `hw/vndk/install-apex.sh apply --tree work/tree-system --src
out/com.android.vndk.v30.apex` a posé le fichier (mode 0644) et vérifié son
empreinte dans l'arbre.

## 2. Arbre `system` : correctifs appliqués

Commandes exécutées sur l'arbre extrait du `system` stock
(`work/tree-system`, puis image relue par `fsck.erofs`) :

```sh
sh hw/vndk/install-apex.sh apply --tree work/tree-system --src out/com.android.vndk.v30.apex
sh hw/vintf/install-matrix4.sh apply --tree work/tree-system
sh hw/sepolicy/install-mapping.sh --apply --tree work/tree-system
sh hw/ui/branding/apply-branding.sh apply work/tree-system
```

- `hw/vndk/install-apex.sh` : `/system/apex/com.android.vndk.v30.apex`.
- `hw/vintf/install-matrix4.sh` :
  `/system/etc/vintf/compatibility_matrix.4.xml` (matrice vide `level="4"`).
- `hw/sepolicy/install-mapping.sh` :
  `/system/etc/selinux/mapping/30.0.cil` et `30.0.compat.cil`.
- `hw/ui/branding/apply-branding.sh` : `system/build.prop` modifié :
  - `ro.build.display.id=for x1s by tt:@flobrg59`
  - `ro.build.display.id.show=for x1s by tt:@flobrg59`
  (seul `build.prop` avec `ro.build.display.id` dans l'arbre ; 11 373 →
  11 417 octets).
- Neutralisation `system` existante conservée :
  `/system/etc/permissions/privapp-permissions-qti.xml` retiré
  (`tools/neutralize/apply.py`).

### Fichiers ajoutés et labels SELinux

| Chemin dans l'image | Taille | SHA-256 | Label |
|---|---:|---|---|
| `/system/apex/com.android.vndk.v30.apex` | 114 761 728 | `af0c5575e50d067e46bf40a732dc27abbed87c57728d761d08e0c8e9bc6eb97b` | `u:object_r:system_file:s0` |
| `/system/etc/vintf/compatibility_matrix.4.xml` | 1 142 | `1c8ed2a3cda9b4defeed680c50933cd98f18eb7c9f8a8bfa67e49f655a353ced` | `u:object_r:system_file:s0` |
| `/system/etc/selinux/mapping/30.0.cil` | 123 876 | `006abf977df336c7f53cce48d1a9fa076f8b73bb2e29334828132cc7732b58fd` | `u:object_r:sepolicy_file:s0` |
| `/system/etc/selinux/mapping/30.0.compat.cil` | 2 759 | `b4801a3a99cfa52c22f557eb4ee5814d49eb1a1e0a568933ca9e6910f0960b77` | `u:object_r:sepolicy_file:s0` |

Les mappings `30.0*.cil` reçoivent `sepolicy_file` comme les mappings
existants (`31.0`–`34.0`, `202404`–`202604`) ; l'APEX et la matrice reçoivent
`system_file`, comme les APEX et fichiers VINTF voisins. Ces labels ont été
ajoutés aux `file_contexts` générés avant `mkfs.erofs` à partir des xattrs
stock, puis vérifiés sur l'image reconstruite (`label_diffs=0`).

## 3. Conflit `android.hardware.media.c2`

- Manifest framework ColorOS : `/system/etc/vintf/manifest/manifest_media_c2_software.xml`
  déclare `android.hardware.media.c2` en HIDL 1.2 et AIDL 2 avec l'instance
  **`software`** (décodeurs logiciels ColorOS).
- Manifest vendor Samsung : `android.hardware.media.c2` en HIDL avec
  l'instance **`sec_c2`** (décodeurs Samsung).
- Au boot, avec la matrice `level="4"` vide, `checkvintf` n'exige aucun HAL du
  vendor pour le framework. Les deux manifestes partagent le nom
  `android.hardware.media.c2` mais déclarent des instances différentes
  (`software` et `sec_c2`) et des versions d'interface différentes ; il n'y a
  pas de collision de nom de service attendue. Les deux HAL peuvent
  s'enregistrer (le framework utilise `software`, le vendor `sec_c2`). Un
  contrôle VINTF croisé pourrait néanmoins signaler le nom commun dans
  logcat/`dmesg` ; ce n'est pas un bloquant du boot sur cette génération et ce
  n'est pas prouvé sans téléphone.
- **Choix : ne rien retirer.** Supprimer `software` casserait les décodeurs
  logiciels ColorOS ; supprimer `sec_c2` retirerait le C2 Samsung. On garde les
  deux et on vérifiera `logcat -b all` (`vintf`, `media.c2`) au premier boot.

## 4. `system.img` reconstruite

- Stock : 814 927 872 o, SHA-256
  `5f055431888b659f4aa43b5bc262019b0f75f767766085c40dcaa4d6da2dce16`.
- Reconstruite : **906 604 544 o**, SHA-256
  **`f5e2b439f6f0a79e18f858e0a493bd1beb06bb8dcc2233160082eb74620ccb8f`**
  (+91 676 672 o vs stock ; +53 534 720 o vs l'ancien system reconstruit).
- `mkfs.erofs -zlz4hc -E legacy-compress --mount-point=/system
  --file-contexts=...` ; `feature_incompat=0`, `feature_compat` =
  `sb_csum mtime xattr_filter` (pas de `compr_cfgs`/big pcluster).
- Guard EROFS 4.19 : `OK` ; `fsck.erofs` 1.9.4 : rc 0.
- Vérification après extraction : labels 0 diff, owner 0, mode 0, cap 0,
  structure 0, taille 0. Les 4 fichiers ajoutés sont présents dans l'image
  extraite avec les SHA-256 ci-dessus, et `build.prop` porte bien les deux
  clés de branding.

## 5. `super.img` 13 partitions

- Images construites : `system` ci-dessus, `system_ext` et `product`
  neutralisés, `my_stock` allégé de 5 colis `del-app`, 9 autres partitions
  reconstruites à l'identique ; `vendor` et `odm` Samsung inchangés.
  Toutes les images EROFS sont en legacy `feature_incompat=0`, `fsck` OK,
  avec 0 diff de labels/owner/mode/cap/structure/taille
  (`reports/rebuild-erofs.tsv`).
- `super.img` reconstruit avec les 13 tailles exactes des images
  (`work/make_super.sh`), coupé à **9 382 658 048 o**. Taille :
  **9 382 658 048 o** ; SHA-256 :
  **`64b0139bf25dc911efb27d8a64ee4ffd257c327d866f2c82d7e9e16f969e6d6b`**.
- `verify_super.py` : 13 partitions dans l'ordre, magics EROFS, SHA et
  padding vérifiés, `errors: []`. Dernière fin d'extent : 8 867 811 328 o ;
  marge **514 846 720 o (491,0 MiB)** sous la coupe et 569 372 672 o
  (543,0 MiB) sous le device (minimum requis 52 MiB : OK).
- Détail complet dans `reports/BUILD-super.md`.
- Correction outil associée : `tools/build/rebuild_one.py` capture la sortie
  de `meta` par un tube (collision d'inode fakeroot sur stdout fichier
  régulier) ; aucun changement de contenu des images.
- Disque final : `super.img` conservé dans `work/super/` (8 859 582 464 o
alloués, 9 382 658 048 o logiques) ; `/workspace` 32 G dont 23 G libres ;
`/` 9,8 G dont 9,5 G libres. Arbres, images stock et images de partition
intermédiaires supprimés. Aucun zip ni release.

## 6. Limites ouvertes

- Compilation `secilc` complète (politique ColorOS 17 202604 + mapping 30.0 +
  `plat_pub_versioned.cil`/`vendor_sepolicy.cil` Samsung) **non exécutée** ;
  un échec ferait échouer `init` avant le framework.
- IMS/radio : pas d'AIDL radio côté vendor Samsung (HIDL 1.5 Samsung présent),
  pas de stack IMS radio complète ; VoLTE non fonctionnel sans intégration.
- Empreinte : RRO `config_biometric_sensors` non compilée (`aapt2` absent),
  overlayabilité inconnue ; props FOD/TSP/EFS/TEE non testés.
- Aucun boot réel, aucun `dmesg`/`avc: denied`, aucun test caméra/radio/
  empreinte/About phone sur téléphone.
- **Probabilité honnête de boot : faible, ~10–15 %** (estimation raisonnée,
  pas une mesure) : vendor/ODM Samsung API 30 sur framework ColorOS 17,
  politique SELinux non compilée par `secilc`, IMS/empreinte non validés,
  aucun retour runtime.
