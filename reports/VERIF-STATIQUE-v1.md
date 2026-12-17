# Vérification statique de la v1 `ColorOS17-S20.zip` (round 2026-12-17, suite)

Objet : vérifier trois points qui pouvaient bloquer le boot de la v1 (compilation
`secilc`, cohérence `linkerconfig` / VNDK 30, conflit `media.c2`), comparer avec
le port ColorOS 16.0.5 de Miguel (`x1s`) sans télécharger son zip ni l'OTA, et
décider si une v2 est utile.

**Conclusion courte**

- **(a) `secilc` : OK, rien à corriger.** La politique de la v1 compile avec les
  arguments exacts d'`init` Android 17 : code retour 0, aucune erreur, 1 802 267
  octets. Le fichier `genfs` n'est pas utilisé au boot (version par défaut
  202404 absente de l'image, ignorée par `init`).
- **(b) `linkerconfig` / VNDK 30 : cohérent, rien à corriger.** `apexd` 17
  monte `/apex/com.android.vndk.v30` (bootstrap via `ro.vndk.version=30` chargé
  depuis `/vendor/default.prop`), l'APEX est valide (manifeste, AVB, listes
  `llndk/vndkcore/vndkprivate/vndksp.libraries.30.txt` et 286 `.so` présents),
  et `linkerconfig` 17 lit ces fichiers. Un avertissement sans conséquence
  subsiste (`/system/etc/vndkcorevariant.libraries.txt` absent).
- **(c) `media.c2` : aucune erreur VINTF, rien à retirer ni ajouter.** Les deux
  fragments (framework HIDL 1.2 + AIDL 2 instance `software`, vendor HIDL 1.0
  `override="true"` instance `default`) sont dans des manifestes séparés, ne se
  fusionnent pas, et `libvintf` 17 ne vérifie plus la présence des HAL dans les
  matrices. Aucun message `checkvintf`/logcat ne concerne `media.c2`.
- **Découverte réelle : la v1 échoue à `VintfObject.verifyBuildAtBoot()`**, mais
  pour deux autres raisons : `sepolicy 30.0` absent de la matrice framework
  fusionnée et `<vendor-ndk>30</vendor-ndk>` absent du manifeste framework.
  Effet : logcat + dialogue système « There's an internal problem with your
  device », **pas un blocage de boot**. Correctif prêt et testé sur copies :
  `hw/vintf/fix-vintf-check.sh`.
- **Pas de v2 construite** : aucun des trois points ne change la probabilité de
  boot ; le seul correctif concret (VINTF) corrige un log/dialogue non bloquant.
  La chaîne de reconstruction (fakeroot patché, `xattr_spy.so`, `xattr_pass.so`,
  `lpmake`, `lpdumps`) n'existe plus dans `/tmp` et le disque ne laisse pas de
  marge confortable (16 Go libres, zip v1 6,8 Go, images 8,3 Go). Les correctifs
  sont fournis dans le dépôt pour une v2 ultérieure. Probabilité de boot
  honnête révisée : **environ 20–25 %** (contre 10–15 % avant ce round), sans
  aucun test sur téléphone.

---

## 1. Provenance Miguel (`x1s`, ColorOS 16.0.5) — HTTP Range uniquement

Source : zip Google Drive annoncé sur le fil XDA `OnePlus 15 x1s` (5 897 736 122
octets, archive ZIP locale indexée via la fin de fichier uniquement).
Aucun téléchargement complet, aucune OTA téléchargée. Budget respecté :
**201 417 423 octets compressés lus par Range** (table
`reports/miguel-range-budget.tsv`), préfixes décompressés écrits au total
environ 0,4 Go (plafond 1 Go non atteint). Outils : `tools/miguel/grab.py`
(demande de plages HTTP), `tools/miguel/br_prefix.js` (décodage partiel Brotli),
`tools/miguel/unpack_boot.py`, `tools/miguel/erofs_local.py`.

| Entrée Miguel | Offset données | Lu | Constat |
|---|---:|---:|---|
| `boot.img` | 2 397 263 | 44 861 440 B (entier) | En-tête v2, page 2048. Noyau 43 821 072 B, bannière `4.19.325-cip119-st3-gfd38342acfce-dirty` (red@Alessandro). Ramdisk gzip 693 602 B, 13 enregistrements cpio : **`init` identique octet pour octet à notre v1** (SHA-256 `cbc52ccc…07032`). `fstab.exynos990` (2 917 B, SHA `58c67df3…f394`) : seulement `system`, `vendor`, `product`, `odm` (erofs/ext4/f2fs), pas de `system_ext` ni de `my_*`. |
| `dtbo.img` | 47 258 741 | 1 115 448 B (entier) | SHA-256 `7200573f…ceea`, **identique** à notre `work/art/dtbo.img`. |
| `META-INF/com/android/metadata` | 192 | 275 B | `pre-device=x1s`, build OnePlus/PJX110/OP5D06L1:16/UKQ1.231108.001, SDK 36, patch 2026-07-01. |
| `META-INF/com/google/android/updater-script` | 2 394 403 | 2 822 B | Vérifie `SM-G980F`/`SM-G981B` ; pas de sauvegarde ; `update_dynamic_partitions` ; `block_image_update` sur `system`, `vendor`, `product`, `odm` (Brotli) ; extrait `dtbo.img` et `boot.img`. |
| `dynamic_partitions_op_list` | 48 374 245 | 709 B | **4 partitions seulement** : `system` 4 365 832 192, `vendor` 1 232 957 440, `product` 1 601 945 600, `odm` 8 192 ; groupe `group_basic` max 9 432 989 696. |
| `odm.new.dat.br` | 48 374 998 | 1 909 B (entier → 8 192 B EROFS) | ODM Samsung stock (`ro.odm.build.fingerprint=samsung/x1sxxx/x1s:11/RP1A.200720.012/G981BXXSNHYB1`, 27/02/2025). **Pas de `precompiled_sepolicy`** (notre ODM de 540 672 B en a un). |
| `vendor.new.dat.br` | 4 871 714 639 | préfixe 50 331 648 B (flux 1 026 012 874 B) → 62 197 662 B bruts | `/default.prop` : `ro.vndk.version=30`. `/build.prop` : `ro.product.first_api_level=29`, SDK vendor 30, fingerprint `G981BXXSNHYB1`, `ro.apex.updatable=true`. `/etc/linker.config.pb` 81 B (2 libs Oplus : `libscenedetector.uniplugin@1.0.so`, `libsocial_image_enhancement.uniplugin@1.0.so`). `/vendor/apex` : 5 APEX Samsung. Taille vendor 1 232 957 440 B (notre v1 : 1 072 431 104 B). |
| `product.new.dat.br` | 48 377 063 | préfixe 25 165 824 B (flux 1 382 625 189 B) → 31 717 126 B bruts | `/etc/build.prop` : `oplus/ossi/ossi:16/BP2A.250605.015/1784517970393:user/release-keys`, build `Ported.Using.MysticGSI.Tool`, Android 16 SDK 36, `ro.vndk.lite=false`, page 4096. `/etc/selinux/product_sepolicy.cil` 64 355 B ; `/etc/selinux/mapping/` **vide**. `/etc/vintf/manifest` : qvirt seulement. Pas de `/etc/apex`. |
| `system.new.dat.br` | 1 431 009 833 | préfixe 83 886 080 B (flux 3 440 679 175 B) → 107 502 635 B bruts | `/init.environ.rc` (variables `MY_*`), `/my_manifest/build.prop` 4 097 B, dossier `/my_stock`. Arborescence `/system` à partir de l'offset brut 2 373 998 208 : **non inspectée** (hors budget Range de 1 Go). |

### Ce que Miguel avait que nous n'avions pas (et inversement)

1. **Base ColorOS 16 + outil MysticGSI.** Son `product/build.prop` porte la
   signature `Ported.Using.MysticGSI.Tool` ; le fil XDA crédite MysticGSI et
   mentionne un SELinux permissif (étape « Permissive → Enforcing »). Le zip ne
   contient pas de trace directe de `permissiver.rc` (patch générique de
   l'outil, non vérifiable sans le sous-arbre `/system`). C'est la différence la
   plus probable avec notre v1 : lui laissait probablement le SELinux permissif
   au premier boot, alors que notre v1 est enforcing et doit compiler la
   politique au boot (vérifié OK au point (a)).
2. **Quatre partitions seulement** (`system`, `vendor`, `product`, `odm`) et un
   `fstab.exynos990` réduit à ces quatre partitions ; sa `dynamic_partitions_op_list`
   ne crée ni `system_ext` ni `my_*`. Notre v1 garde 13 partitions et un fstab
   qui ajoute `system_ext` et 8 `my_*`.
3. **ODM stock sans `precompiled_sepolicy`** : son ODM est celui de Samsung
   (8 192 B, un seul fichier utile), pas un ODM reconstruit.
4. **Même noyau, même `init`, même DTBO, même `ro.vndk.version=30`**
   (`/vendor/default.prop`) et même `linker.config.pb` vendor que notre v1 :
   sur ces points, notre v1 ne diffère pas de Miguel.

Ce que Miguel n'avait pas / que nous avons : `system_ext` + `my_*`, APEX VNDK 30
dans `/system/apex`, politique ODM précompilée (rejetée par les hashes, donc
recompilation), et un zip publié avec super 13 partitions.

Limite : le sous-arbre `/system` de Miguel (offsets ≥ 2,37 Go) n'a pas été lu ;
impossible de confirmer la présence de son APEX VNDK ou de son `sepolicy` system
sans téléchargement complet (refusé).

---

## 2. (a) Compilation `secilc` — OK, aucun changement

Preuves : `reports/secilc-v1.log`, `reports/secilc-genfs-test.log`.

- Dans Android 17, la politique est compilée par le second étage d'`init`
  (`/system/bin/init`, `system/core/init/selinux.cpp`), pas par le ramdisk
  (identique à Miguel). Arguments exacts d'`init` 17 :
  `secilc system/plat_sepolicy.cil -m -M true -G -N -v -c 30 system/30.0.cil -o <tmp> -f /sys/fs/selinux/null [30.0.compat.cil] [system_ext_sepolicy.cil] [system_ext/mapping/30.0.cil] [system_ext/30.0.compat.cil] [product_sepolicy.cil] [product/mapping/30.0.cil] [plat_pub_versioned.cil] [vendor_sepolicy.cil] [odm_sepolicy.cil] [plat_sepolicy_genfs_<ver>.cil]`.
- Fichiers réellement présents dans la v1 : `plat_sepolicy.cil`, `30.0.cil`,
  `30.0.compat.cil`, `system_ext_sepolicy.cil`, `product_sepolicy.cil`,
  `plat_pub_versioned.cil`, `vendor_sepolicy.cil`. Absents (donc ignorés par
  `init`) : `system_ext/mapping/30.0.*`, `product/mapping/30.0.*`,
  `odm/etc/selinux/odm_sepolicy.cil`.
- **Genfs** : `vendor` n'a pas `genfs_labels_version.txt` ;
  `get_genfs_labels_version()` (bibliothèque Rust AOSP 17
  `libgenfslabelsversion`) renvoie **202404** par défaut, or
  `plat_sepolicy_genfs_202404.cil` est absent de l'image (seuls 202504, 202604,
  202704 existent). `init` logue `Missing .../plat_sepolicy_genfs_202404.cil; skipping`
  et compile sans fichier genfs. Aucun impact au boot.
- **Precompiled policy rejetée** : l'ODM fournit `precompiled_sepolicy`
  (994 310 B, SHA `d39d98c3…8809`) et trois fichiers de hash. Comparaison avec
  les hash réels de l'image :
  - plat : ODM `ce604792…4078` ≠ system `4fa400e7…7e5b` ;
  - system_ext : ODM `91879628…779d` ≠ system_ext `a1e411b5…cd4d` ;
  - product : ODM `e3b0c442…b855` (hash du vide) ≠ system_ext `79010877…edb5`.

  `init` recompile donc bien toute la politique (comportement attendu).
- **Résultat avec `secilc` Debian 3.12 x86_64** et les arguments exacts
  d'`init` (`-m -M true -G -N -v -c 30`, `-f /dev/null`, 7 fichiers listés
  ci-dessus) : **code retour 0, log vide, binaire 1 802 267 octets, SHA-256
  `69ed969e64057eb1067524e3d06f6a0845448a25013cee9cfede92f6385e6e79`**.
- **Hors chemin `init`** : ajouter `plat_sepolicy_genfs_202504.cil` compile
  (rc 0, 1 802 373 B). Ajouter `plat_sepolicy_genfs_202604.cil` ou `202704.cil`
  échoue avec `secilc` 3.12 (`Problems processing genfscon rules`, `Failed post
  db handling`, `Failed to compile cildb: -1`) sur la règle
  `proc /sys/kernel/firmware_config` (les règles 1–5 passent). Ces fichiers ne
  sont **pas** passés par `init` aujourd'hui ; risque seulement si quelqu'un
  ajoute `genfs_labels_version.txt` avec 202604/202704.

Limite : `secilc` hôte x86_64 3.12 au lieu du binaire ARM64 ColorOS
(`/system/bin/secilc`, 371 104 B) ; le noyau 4.19 ArtisanKRNL accepte la version
de politique 30. La compilation réussie ne prouve pas l'absence de dénis
SELinux à l'exécution.

---

## 3. (b) `linkerconfig` / VNDK 30 — cohérent, aucun changement

1. **Propriété** : `/vendor/default.prop` contient `ro.vndk.version=30` ;
   `PropertyLoadBootDefaults()` d'Android 17 charge `/vendor/default.prop`
   (`property_service.cpp`), donc la propriété est posée avant `apexd-bootstrap`.
2. **Montage APEX** : `apexd` 17 ajoute `com.android.vndk.v<ro.vndk.version>` à
   `kBootstrapApexes` (`apexd.cpp`) quand la propriété est non vide ;
   `init.rc` fait `exec_start apexd-bootstrap` puis `perform_apex_config` →
   `/apex/com.android.runtime/bin/linkerconfig --target /linkerconfig`.
3. **APEX** : `/system/apex/com.android.vndk.v30.apex`, 114 761 728 B, SHA-256
   `af0c5575…97b`.
   - `apex_manifest.pb` : 24 B = nom `com.android.vndk.v30`, version 1, pas de
     champ `vndkVersion` (donc `VerifyVndkVersion` d'`apexd` 17 renvoie OK) ;
     nom non vide et version ≠ 0 (`apex_manifest.cpp`) : valide.
   - Pied AVB « AVBf » présent dans `apex_payload.img` (ext4, 114 651 136 B).
   - Listes dans `/etc` du payload : `llndk.libraries.30.txt` (335 B),
     `vndkcore.libraries.30.txt` (8 124 B), `vndkprivate.libraries.30.txt`
     (65 B), `vndkproduct.libraries.30.txt` (vide), `vndksp.libraries.30.txt`
     (854 B) ; 286 `.so` dans `/lib` et 286 dans `/lib64`.
4. **`linkerconfig` 17** (sources `system/linkerconfig` Android 17) :
   `LoadVndkVersionVariable` lit `ro.vndk.version` ;
   `LoadVndkLibraryListVariables("VENDOR")` lit
   `/apex/com.android.vndk.v30/etc/{vndksp,vndkcore,vndkprivate}.libraries.30.txt`
   (tous présents) ; `LoadLlndkLibraryListVariables` lit
   `llndk.libraries.30.txt` (présent) ; `BuildVndkNamespace` ajoute
   `/apex/com.android.vndk.v30/${LIB}` au namespace `vndk`. Les listes
   `vndkproduct` et `llndk.libraries.txt` système (`/system/etc/llndk.libraries.txt`
   présent) complètent le graphe.
5. **Avertissement sans conséquence** : `/system/etc/vndkcorevariant.libraries.txt`
   est absent. `linkerconfig` logue un avertissement, `Variables::GetValue`
   ignore la valeur vide, le namespace optionnel `vndk_in_system` n'est pas créé.
   Pas d'échec.
6. **`vendor/etc/linker.config.pb`** (81 B) ne déclare que deux libs Oplus non
   VNDK ; identique à celui de Miguel. Compatible avec les namespaces VNDK
   construits depuis l'APEX.

Conclusion : la chaîne est **cohérente statiquement** si l'APEX est monté
(vérification de signature AVB par `apexd` non exécutée ici, pas de téléphone).
Risques résiduels : refus AVB/signature improbable (APEX AOSP officiel), règles
SELinux d'accès vendor à `/apex/com.android.vndk.v30`, et dépendances réelles
des binaires Samsung non testées.

---

## 4. (c) `media.c2` et échecs VINTF réels

### `media.c2` : aucune erreur, aucun changement

- Framework : `/system/etc/vintf/manifest/manifest_media_c2_software.xml` (HIDL
  `android.hardware.media.c2@1.2::IComponentStore/software`, AIDL
  `android.hardware.media.c2.IComponentStore/software` version 2 via APEX
  `com.android.media.swcodec`).
- Vendor : `/vendor/etc/vintf/manifest/sec_c2_manifest_default.xml` (HIDL 1.0,
  `override="true"`, instance `default`). `/vendor/etc/vintf/manifest.xml` ne
  contient pas `media.c2` et aucun autre fragment vendor ne le déclare : le
  `override="true"` n'a rien à écraser et s'ajoute proprement.
- APEX `com.android.media.swcodec` : son payload n'a pas de répertoire
  `/etc/vintf` (vérifié par extraction) ; aucun fragment framework ne le
  concurrence.
- `libvintf` Android 17 : `VintfObject::checkCompatibility` ne vérifie que
  sepolicy, vendor-ndk/system-sdk, kernel et RuntimeInfo. La fonction
  `checkIncompatibleHals` est déclarée mais **jamais définie ni appelée** dans
  les sources 17 et dans `/system/lib64/libvintf.so`. `checkUnusedHals` est
  ignoré car `target-level=4 < Level::R(5)`.
- **Donc aucun message `checkvintf`/logcat pour `media.c2`**, et il ne faut
  retirer ni l'instance `software` (codecs logiciels) ni l'instance `default`
  (codecs Samsung `sec_c2`). Les noms d'instances/services diffèrent
  (`software` vs `default`), pas de collision de service.

### Deux échecs VINTF réels de la v1 (non bloquants pour le boot)

Chaîne au boot : `Build.isBuildConsistent()` → `VintfObject.verifyBuildAtBoot()`
(flags `ENABLE_ALL_CHECKS.disableAvb().disableKernel()`, RuntimeInfo actif).
La v1 échoue sur :

1. **SELinux** : `/system/etc/vintf/compatibility_matrix.device.xml` (matrice
   ColorOS sans `level`, 370 HAL) est affiliée automatiquement au niveau 4
   (`CompatibilityMatrix::combine()` remplit `level=4`) et fusionnée (`addAll`)
   avec notre `compatibility_matrix.4.xml` vide. Sa liste
   `<sepolicy-version>` (31.0, 32.0, 33.0, 34.0, 202404, 202504, 202604) ne
   contient pas 30.0.
   Message exact (`libvintf.so` contient la faute d'origine) :
   `Device manifest and framework compatibility matrix are incompatible: Sepolicy version 30.0 doesn't satisify the requirements.`
2. **Vendor-ndk** : `/system/etc/vintf/manifest.xml` (framework) n'a aucun
   `<vendor-ndk>`, alors que la matrice device Samsung
   (`/vendor/etc/vintf/compatibility_matrix.xml`) exige `<vendor-ndk>30</vendor-ndk>`
   et `<system-sdk>29</system-sdk>` (29 est bien dans la liste framework
   29..37). Message exact :
   `Framework manifest and device compatibility matrix are incompatible: Vndk version 30 is not supported. Supported versions in framework manifest are: []`

Effet au boot : logcat `W VintfObject: VintfObject.verifyBuildAtBoot() returns 1: ...`
puis `E Build: Vendor interface is incompatible, error=1` ; le système affiche
un dialogue non bloquant « There's an internal problem with your device… »
(`ActivityTaskManagerService.showSystemReadyErrorDialogsIfNeeded()`).
`/system/bin/checkvintf` n'existe pas dans l'image ColorOS 17 (seul
`/system/bin/vintf`) ; `libvintf` Java est appelé par `system_server`. La v1
continue donc son boot au-delà de cette erreur.

### Correctif prêt : `hw/vintf/fix-vintf-check.sh`

Deux insertions idempotentes dans l'arbre `system` (avant gravure EROFS) :

- `etc/vintf/compatibility_matrix.device.xml` : ajouter
  `<sepolicy-version>30.0</sepolicy-version>` dans `<sepolicy>` ;
- `etc/vintf/manifest.xml` : ajouter
  `<vendor-ndk><version>30</version></vendor-ndk>` avant `<system-sdk>`.

Ne pas ajouter `<sepolicy>` dans `compatibility_matrix.4.xml` (conflit
`mergeField` avec `device.xml`). Le script gère `check`, `apply`, `revert`,
valide le XML avec `xml.etree.ElementTree` et n'écrit rien si les marqueurs
sont déjà présents. Testé sur copies des deux fichiers :

- `check` avant : marqueurs absents (rc 1) ;
- `apply` : les deux fichiers modifiés, XML valides, SHA avant/après différents ;
- `apply` une seconde fois : inchangé (idempotent) ;
- simulation des deux vérifications : avant → deux erreurs ci-dessus ; après →
  `Sepolicy version 30.0` acceptée, `vendor-ndk: ['30']`, `system-sdk` 29
  accepté → **COMPATIBLE** ;
- `revert` : fichiers restaurés octet pour octet à l'identique.

Le correctif n'est **pas** dans le zip v1 (SHA inchangé) : il est prêt pour une
future reconstruction.

---

## 5. Décision v2 : pas de reconstruction

Motifs :

- Les trois points demandés ne révèlent aucun correctif de boot : (a) compile,
  (b) cohérent, (c) aucune erreur. Supprimer/ajouter `media.c2` serait nuisible
  ou inutile.
- Le correctif VINTF réel corrige un logcat et un dialogue non bloquants ; gain
  de probabilité de boot jugé nul/faible. Reconstruire tout le super et le zip
  pour ce seul changement n'est pas justifié au regard du disque et du risque
  d'erreur.
- La chaîne de reconstruction v1 n'est plus disponible : `/tmp` a été vidé
  (`fakeroot-patched`, `/tmp/fakeroot`, `xattr_spy.so`, `xattr_pass.so`,
  `lpmake`, `lpdumps`) et `tools/build/rebuild_one.py` pointe dessus en dur ; il
  faudrait reconstruire fakeroot patché + shims `LD_PRELOAD` + télécharger
  `lpmake`/`lpdumps` avant de reconstruire les 13 images EROFS et le super.
- Disque : 16 Go libres sur 32 Go ; zip v1 6,8 Go, images 8,3 Go ; une v2
  exigerait temporairement super + nouveau zip en plus (≥ 11,5 Go libres selon
  `tools/zip/build-rom-zip.sh`). Marge insuffisante sans supprimer la v1.

La v1 reste donc l'artefact publié : `ColorOS17-S20.zip`, 7 287 911 598 octets,
SHA-256 `e805fea2…b3b495`, release `v1`, GoFile
`https://gofile.io/d/BjciSkyF`, `origin/main` = `b508888` avant ce round. Ce
round ne pousse que documentation, rapports, outils d'analyse et script de
correctif.

---

## 6. Probabilité de boot honnête et limites

Estimation raisonnée : **20–25 %** (précédente : 10–15 %). La réussite de la
compilation `secilc` retire un gros risque fatal (échec d'`init` avant le
framework) ; `linkerconfig`/VNDK 30 et `media.c2` ne présentent pas
d'incohérence statique ; l'échec VINTF restant n'arrête pas le boot.

Limites qui empêchent toute certitude :

- **Aucun téléphone, aucun flash, aucun boot testé.** Aucune preuve que le port
  démarre.
- `secilc` x86_64 hôte ≠ binaire ARM64 de l'image ; dénis SELinux à l'exécution
  (enforcing, domaines vendor API 30 sur framework 17) non évalués. Le port de
  Miguel utilisait probablement un SELinux permissif.
- Signature/montage APEX VNDK par `apexd` non exécutés ; `vndkcorevariant.libraries.txt`
  absent ; accès SELinux aux fichiers de l'APEX non testés.
- Interface vendor API 30 / framework Android 17 : services, HAL graphiques,
  audio, caméra, radio/IMS, capteurs, Wi-Fi/BT non validés ; IMS/radio et RRO
  non intégrés (voir `docs/STATE.md`).
- `dtbo` Artisan choisi par raisonnement, non testé ; noyau/modules non testés.
- Dialogue VINTF encore présent dans la v1 (corrigé seulement dans le script
  prêt pour v2).
- Sous-arbre `/system` de Miguel non inspecté (budget Range).

## 7. Fichiers livrés dans ce round

- `hw/vintf/fix-vintf-check.sh` : correctif VINTF prêt (check/apply/revert),
  testé sur copies.
- `reports/VERIF-STATIQUE-v1.md` : ce rapport.
- `reports/secilc-v1.log`, `reports/secilc-genfs-test.log` : commandes,
  résultats, sorties d'erreur genfs.
- `reports/miguel-range-budget.tsv` : provenance des plages HTTP Range lues
  chez Miguel.
- `tools/miguel/grab.py`, `tools/miguel/br_prefix.js`,
  `tools/miguel/unpack_boot.py`, `tools/miguel/erofs_local.py`,
  `tools/build/extract_v1_parts.py` : outils d'analyse ajoutés.
- `docs/VINTF.md`, `hw/vintf/README.md`, `docs/STATE.md` : mises à jour.
