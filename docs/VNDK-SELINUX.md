# b. VNDK / APEX et SELinux : framework ColorOS 17 + vendor Samsung API 30

## 1. VNDK / APEX

Mesures par Range :

- ColorOS `/system/apex` : **36 APEX**, aucun `com.android.vndk.v*`.
- `/system_ext/apex` : 2 (`com.android.compos.apex`,
  `com.android.hardware.biometrics.fingerprint.virtual.apex`).
- `/product/apex` : 1 (`com.google.android.gmssystem.prodvic.apex`).
- `/system/lib64` : 938 fichiers ; aucun répertoire/bibliothèque VNDK, sauf
  `libcodec2_vndk.so` et `libvndksupport.so` (bibliothèques framework, pas le
  payload VNDK).
- Vendor Samsung : `ro.vndk.version=30`, 48 HAL + 44 fragments compilés contre
  VNDK 30. Sans VNDK 30 monté, `linkerconfig` ne peut pas fournir
  `/apex/com.android.vndk.v30/lib64` à ces HAL.

### Correctif

Fournir `com.android.vndk.v30.apex` dans `/system/apex/`, nom exact, manifest
`com.android.vndk.v30` version 1 **sans** champ `vndkVersion` :

| Champ | Valeur |
|---|---|
| Taille | 114 761 728 octets |
| SHA256 | `af0c5575e50d067e46bf40a732dc27abbed87c57728d761d08e0c8e9bc6eb97b` |
| Source | pixeldrain `Ue82KWZf`, `images/system.img.gz`, offset 971 401 169, csize 4 486 410 610 |

- `hw/vndk/fetch.sh` + `hw/vndk/pdl.py` (repris d'originos, GPL-3.0-or-later) :
  téléchargement par tranches avec reprise, `debugfs`, contrôle sha256,
  nettoyage des images. Coût mesuré : **1660 s**, **12,2 GiB** temporaires.
  **Non lancé** (contrainte streaming / disque ≥ 2 Go).
- `hw/vndk/install-apex.sh` : `check` / `apply --src ...` / `revert` sur un
  arbre extrait, empreinte imposée, refus d'un fichier différent.
- Impact taille : +114,8 Mo dans system ; vérifier la marge de `super` avant
  le prochain build (non fait ici).

## 2. SELinux

Mesures :

- Politique plate : `plat_sepolicy.cil` 3 306 987 B, SHA256
  `00dce82b92786b04e9d39c18aa91c7479802abe630ce1005fbadb2122b5f09a5`,
  **2 135 types**, **5 686 `neverallow`**, `policycap functionfs_seclabel`,
  un seul type `sec_*` (`sec_key_att_app_id_provider_service`).
- Empreintes attendues :
  - `plat_sepolicy_and_mapping.sha256` =
    `4fa400e7d806246f05f38ea0f6d5e3f6516958bb410cfa4f2680fdc7df075e5b`
  - `system_ext` = `a1e411b53ae61f104d4d6e3cf09ea76bf1b0a01424369ff3ede39928bbf7cd4d`
  - `product` = `790108779ffb40171df31ecb6c2847ffcfe1afcffa99e64f5c17dcab1ea9edb5`
- Mappings présents (`/system/etc/selinux/mapping/`, 13 fichiers) :
  202404 (+`.compat`), 202504 (+`.compat`), 202604, 31.0, 32.0, 33.0, 34.0
  (+`.compat` pour 31–34). **Pas de 30.0.** Mappings `system_ext` (13) et
  `product` (7) : 202404/202504/202604/31.0–34.0, pas de 30.0 non plus.
- Vendor Samsung : `plat_sepolicy_vers.txt=30.0`,
  `plat_pub_versioned.cil` 954 205 B, `vendor_sepolicy.cil` 1 470 342 B ;
  pas de `precompiled_sepolicy` dans le vendor. Un précompilé ODM Android 11
  (994 310 B, SHA `d39d98c3…`) existe mais ses empreintes (`da13f4…`,
  `cdb5…`, `38ac…`) diffèrent de ColorOS : `init` le rejette et compile.
- Domaines : le vendor Samsung définit ses propres domaines (ex.
  `hal_camera_default` dans `vendor_sepolicy.cil`) ; **aucun conflit de nom**
  détecté avec les types de la politique plate ColorOS.

### Correctif

- `hw/sepolicy/mapping/30.0.cil.b64` (gzip 15 736 B, SHA
  `2d0bf60494151ae3dda5ada76d9577c9d70a7c43e34df6355f0e21e2b874fe4d`) et
  `30.0.compat.cil` (2 759 B, SHA
  `b4801a3a99cfa52c22f557eb4ee5814d49eb1a1e0a568933ca9e6910f0960b77`),
  repris non modifiés d'originos (mappings AOSP, Apache-2.0) ;
  `unpack.sh` reconstruit `30.0.cil` (123 876 B, SHA
  `006abf977df336c7f53cce48d1a9fa076f8b73bb2e29334828132cc7732b58fd`) et le
  vérifie.
- `hw/sepolicy/install-mapping.sh` : `check` / `apply` / `revert` sur un arbre
  extrait, cible `system/etc/selinux/mapping/` ; refuse EROFS et tout fichier
  différent ; idempotent.

## 3. Risques réels

1. **Compilation `secilc` non testée** : mapping 30.0 + politique ColorOS
   202604 + `plat_pub_versioned.cil`/`vendor_sepolicy.cil` Samsung n'ont pas
   été compilés ensemble dans ce tour. Types/attributs Android 11 absents de
   la politique Oplus 202604 ou `neverallow` plus stricts = échec possible au
   boot (`init` s'arrête si `secilc` échoue).
2. **Dénis runtime** : même si la compilation passe, les HAL Samsung
   (caméra, empreinte, radio, TEE, EFS, touch) peuvent être refusés par la
   politique ColorOS ; règles candidates seulement dans
   `hw/ims/sepolicy/radio_vendor.te` et
   `hw/fingerprint/coloros-fod/fod-candidates.te` (commentées).
3. **Sans APEX VNDK 30** : aucun HAL vendor Samsung ne peut se lier aux
   bibliothèques VNDK ; c'est un blocage dur, le correctif est prêt mais
   l'APEX de 114,8 Mo n'est pas dans le dépôt ni dans le system actuel.
4. **Précompilé ODM** : ses hashes différents le font rejeter (donc
   compilation), mais si une autre ODM était flashée avec des hashes
   identiques par accident, elle serait utilisée à la place ; ne pas compter
   sur ce précompilé.
5. **Vérification** : aucun boot, aucun `dmesg`/`avc`, aucune image
   reconstruite avec ces correctifs.
