# Vérification du flux de boot de la v1 `ColorOS17-S20.zip` (round 2026-12-17, suite)

Objet : traquer les derniers points d'arrêt durs de la v1 avant le test TWRP de
Matt : validité et montabilité de l'APEX VNDK 30 prélevé sur ColorOS, flux de
boot (rc, props, fstab, ramdisk, chiffrement, SELinux), conflits vendor Samsung
API 30 / framework ColorOS 17, et correctif limité / v2 éventuel. Tout est fait
en lecture seule sur le zip v1 et les images extraites ou via Range ; aucun
flash, aucun téléphone.

**Conclusion courte**

- **Verdict APEX VNDK 30 : montable statiquement par `apexd` 17 enforcing.**
  Clé et signature AOSP `com.android.vndk` vérifiées, pied AVB
  `SHA256_RSA4096` + hashtree vérifié par `avbtool`, `apex_pubkey` identique
  octet pour octet à la clé AOSP, manifeste `apex_manifest.pb` version 1 sans
  `min_sdk_version` (comme les APEX natifs ColorOS), `AndroidManifest.xml`
  `minSdkVersion 36` / `targetSdkVersion 36` ≤ SDK 37, aucun `vndkVersion`
  bloquant. ColorOS 17 n'a **aucun** dossier `/system/etc/security/apex` ni
  fichier `.avbpubkey` : pour un APEX **préinstallé**, `apexd` vérifie la clé
  embarquée `apex_pubkey` (auto-signature AVB), pas une liste blanche externe.
  Le placement dans `/system/apex` est scanné par `apexd` (pas besoin de
  `/system_ext/apex`). Risque résiduel : montage ARM64 réel et SELinux non
  exécutés ici.
- **Point d'arrêt dur certain trouvé : `netbpfload` (Android 17) exige un noyau
  ≥ 5.4 (25Q2) et ≥ 5.10 (25Q4), or le boot v1 utilise le noyau Artisan
  4.19.325.** `netbpfload` sort avec le code 6 ; le service APEX
  `bpfloader` a `reboot_on_failure reboot,bpfloader-failed`, et sinon
  `init` reste bloqué sur `wait_for_prop bpf.progs_loaded 1` **avant
  `trigger zygote-start`**. La v1 ne peut donc pas atteindre zygote /
  `system_server` sur ce noyau. Ce n'est pas corrigeable par un petit
  correctif de partition : il faut un noyau 5.4/5.10 avec support BPF
  (ou un backport noyau équivalent), hors périmètre.
- **Autres points** : `adbd` n'est pas absent (l'APEX `com.android.adbd` le
  fournit et `init` lit `/apex/*/etc/*rc`) ; `init_dev_config` a un chemin vide
  (erreur d'init probable non bloquante) ; `keystore2`/Keymaster 4.0 compat est
  présent et le saut des KeyMint < V4 pour `keystore.module_hash.sent` est
  prévu par le code 17 ; `odsign` pose ses propriétés même en erreur ; le wait
  TEEGRIS de `on post-fs` reste un risque conditionnel ; les HAL AIDL
  ColorOS 17 (audio.core, composer3, allocator, camera.provider, sensors,
  keymint) ne sont pas déclarées côté vendor Samsung HIDL (VINTF ne les
  vérifie plus, mais le runtime est exposé).
- **Pas de correctif concret limité, pas de v2.** Le seul obstacle certain
  nouvellement identifié est le noyau/BPF ; reconstruire le super et le zip
  n'y changerait rien. La v1 reste inchangée : `ColorOS17-S20.zip`,
  7 287 911 598 octets, SHA-256
  `e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495`.
- **Probabilité de boot honnête révisée : ≈ 0 % (0–2 %).** Elle était de
  20–25 % avant ce round ; l'échec `netbpfload` est déterministe sur le noyau
  4.19.325 fourni.

---

## 1. Périmètre, disque et extraction

- Mesure initiale : `/workspace` 22 Gio libres (32 Gio, 9,8 Gio utilisés),
  `/tmp` overlay 5,2 Gio libres. Aucun rebuild, aucun gros fichier créé.
- Partition extraites du zip v1 en lecture seule dans `work/v1parts/` :
  `system`, `system_ext`, `product`, `vendor`, `odm` (3,0 Go, SHA-256 conformes
  à `work/super/expected.json`). Arbres extraits dans `/tmp/sysx`,
  `/tmp/vendorx`, `/tmp/odmx`, `/tmp/productx`, `/tmp/systemextx` (temporaires).
- `out/boot.img` (SHA-256
  `95934d91d85ee8361b7fa3cf500c3a1e59dca95a32510e3c25704143e40e6115`)
  décompressé dans `/tmp/bootrd/` : noyau, ramdisk et fstab vérifiés.
- Les `my_*` ne sont pas ré-extraits individuellement : la table liblp de
  `work/super/verify.json` (lue à la construction de la v1) donne les 13
  partitions avec tailles/SHA et `errors: []`.
- Aucun fichier du dépôt n'a été modifié pour le zip ; seuls ce rapport et la
  documentation de statut sont mis à jour dans ce round.

---

## 2. APEX VNDK 30 : signature, clé, format, compatibilité `apexd` 17

### 2.1 Fichier et format

- Chemin dans la v1 : `/system/apex/com.android.vndk.v30.apex`.
- Taille : 114 761 728 octets. SHA-256 :
  `af0c5575e50d067e46bf40a732dc27abbed87c57728d761d08e0c8e9bc6eb97b`.
- 10 entrées zip, même structure que les APEX natifs ColorOS
  (`com.android.runtime.apex`, `com.android.i18n.apex`, etc.) :
  `apex_payload.img` (114 651 136 B), `apex_pubkey` (1 032 B),
  `apex_manifest.pb` (24 B), `AndroidManifest.xml`, `apex_build_info.pb`,
  `META-INF/CERT.{SF,RSA}`, `META-INF/MANIFEST.MF`, `resources.arsc`,
  `assets/NOTICE.html.gz`.
- `apex_payload.img` : ext4 avec pied AVB ; taille image 114 651 136 B dont
  image d'origine 113 741 824 B.
- `apex_pubkey` : SHA-256
  `19d2131d80d4238098af9969233ab821199f0cfd059d817bc01c028ddf03e2f1`,
  identique octet pour octet à la clé publique AOSP `com.android.vndk.pubkey`
  (branche main). `META-INF/CERT.RSA` a pour sujet `CN=com.android.vndk`,
  identique au certificat AOSP `com.android.vndk.x509.pem` (numéro de série
  `12E3A3541A784BB4ED05456D57319A1A8364779C`).

### 2.2 Manifeste et versions

- `apex_manifest.pb` (24 B) = hex
  `0a14 636f6d2e616e64726f69642e766e646b2e763330 1001` : nom
  `com.android.vndk.v30`, `version = 1`. Aucun champ `min_sdk_version`,
  `target_sdk_version` ni `vndkVersion`.
- Les APEX natifs ColorOS inspectés (`com.android.runtime`, `com.android.i18n`)
  ont aussi `version = 1` (`1001`) dans leur `apex_manifest.pb` : la version 1
  est la version courante attendue par `apexd` 17, ce n'est pas un ancien
  format refusé.
- `AndroidManifest.xml` binaire du payload : package `com.android.vndk.v30`,
  `versionCode=1`, `minSdkVersion=36`, `targetSdkVersion=36`,
  `compileSdkVersion=36`, codename 16. Le SDK de l'appareil est 37
  (`ro.build.version.sdk=sdk_full=37.0`, `ro.build.version.release=17` dans
  `system` et `product`) : `minSdkVersion 36 ≤ 37`, `targetSdkVersion 36`
  compatible.
- `apexd` 17 ne contient pas de chaîne de rejet `min_sdk`/`target_sdk` pour les
  APEX ; le contrôle manifeste porte sur le nom et la version
  (`apex_manifest.cpp`), et `VerifyVndkVersion` accepte l'absence de
  `vndkVersion` (champ optionnel) pour `com.android.vndk.v30`. Le nom
  `com.android.vndk.v` est explicitement ajouté au bootstrap par `apexd` 17
  quand `ro.vndk.version=30` (`/vendor/default.prop`).

### 2.3 Signature AVB

- `avbtool verify_image --image apex_payload.img` :
  - `Successfully verified footer and SHA256_RSA4096 vbmeta struct`
  - `Successfully verified sha256 hashtree ... for image of 113741824 bytes`.
- `avbtool info_image` : format AVB0/AVBf 1.0, `Algorithm=SHA256_RSA4096`,
  `auth=576`, `aux=1344`, `Release String='avbtool 1.3.0'`,
  `Prop: apex.key -> 'com.android.vndk'`, hashtree sha256 (salt
  `041b9a73ccf530693ebe82982f9a62fd63d1d487a3985f2b58e78db4d83d5088`,
  root digest
  `ebfb93f36312cd9f51e8e4375a11622b28994a9a0aecbaad06205810b5c6c30e`),
  clé vbmeta = `apex_pubkey` (même SHA-256).
- La chaîne de confiance est donc cohérente : clé embarquée = clé de signature
  AVB du payload = clé du certificat APK `com.android.vndk`.

### 2.4 Clés autorisées par ColorOS 17

- Aucun dossier `/system/etc/security/apex` dans `system`, `system_ext` ou
  `product`; aucun fichier `*.avbpubkey` dans les cinq partitions extraites;
  pas de dossier `/system/etc/brand_new_apex`. `/system/etc/security` ne
  contient que `cacerts`, `fsverity` et `otacerts.zip`.
- Chaînes de `apexd` 17 : répertoires scannés `/system/apex`,
  `/system_ext/apex`, `/product/apex`, `/vendor/apex`, `/odm/apex` ;
  `brand_new_apex` (`/system/etc/brand_new_apex`, etc.) et `.avbpubkey` sont
  réservés aux APEX **brand-new** (`--enable-brand-new-apex` /
  `apexd.config.brand_new_apex`) et aux mises à jour ; les APEX préinstallés
  sont validés par leur `apex_pubkey` embarqué et leur pied AVB.
- Notre APEX est préinstallé dans `/system/apex` (pas une mise à jour dans
  `/data/apex/active`) : aucune clé externe n'est requise, et l'absence de
  `/system/etc/security/apex` est normale sur ColorOS (les APEX ColorOS
  préinstallés fonctionnent sans ce dossier).
- `apexd` accepte `/system/apex` comme emplacement des APEX ; la mention AOSP
  `system_ext_specific: true` du module VNDK décrit l'image de build, pas une
  condition de scan. Aucun doublon `com.android.vndk.v30` n'existe dans les
  autres répertoires.

### 2.5 Verdict APEX

**Montable (statiquement) par `apexd` 17 en enforcing : OUI, très probable.**
Toutes les vérifications que `apexd` fait hors exécution réelle sont bonnes
(clé/clé embarquée, AVB footer + hashtree, nom/version, absence de
`min_sdk_version` bloquant, SDK 36 ≤ 37, emplacement scanné, bootstrap VNDK 30
depuis `ro.vndk.version=30`). Restent non prouvés sur téléphone : exécution
ARM64 de `apexd`, montage loop/dm-verity sous SELinux enforcing, accès vendor
aux fichiers montés `/apex/com.android.vndk.v30`, et l'avertissement sans
conséquence `/system/etc/vndkcorevariant.libraries.txt` absent. Rien dans les
images ne justifie un changement d'APEX ni une v2 pour ce point.

---

## 3. Flux de boot v1 : points d'arrêt

### 3.1 Premier étage (ramdisk / fstab / super)

| Point | Preuve | Verdict |
|---|---|---|
| Ramdisk boot | `/tmp/bootrd/ramdisk/init` statique aarch64, SHA-256 `cbc52ccc…07032`, identique au boot de Miguel ; contient `/system/bin/init`, `first_stage_mount`, `logical` ; `fstab.exynos990` 3 128 B, SHA-256 `845e429d…c538` = `hw/ref/fstab.exynos990.x1s-artisan` | OK |
| Noyau / cmdline | bannière `Linux version 4.19.325-cip119-st3-ArtisanKRNL-v5.0.0-stock+` ; cmdline `androidboot.hardware=exynos990 loop.max_part=7` → `ro.hardware=exynos990` | OK au premier étage ; voir §3.5 pour BPF |
| Table des partitions | 13 entrées logiques `system`, `system_ext`, `product`, `vendor`, `odm`, `my_product`, `my_stock`, `my_region`, `my_manifest`, `my_engineering`, `my_heytap`, `my_carrier`, `my_bigball` ; `work/super/verify.json` : `errors: []`, SHA/tailles OK, magic EROFS `e2e1f5e0` pour les 13 | OK |
| fstab premier étage | 13 lignes logiques `erofs ro wait,logical,first_stage_mount` ; `metadata` ext4 `wait,first_stage_mount,formattable,check` ; `prism`/`optics` `nofail` ; `data` f2fs `latemount,wait,check,quota,checkpoint=fs` ; `cache`/`efs`/`cpefs`/`keydata`/`keyrefuge` | Probable OK |
| EROFS / noyau 4.19 | 11 images ColorOS reconstruites en EROFS legacy (`feature_incompat=0`, layout 1) ; vendor/odm EROFS d'origine ; vérification fsck/legacy dans `reports/APPLIED.md` et `docs/STATE.md` | OK (déjà en v1) |

### 3.2 Second étage : init, imports, SELinux, services critiques

- `init` système ColorOS : `/system/bin/init` SHA-256 `61ac86…5abc`, ARM64
  PIE ; normalement distinct du `init` du ramdisk (celui-ci bascule la racine
  et exécute `/system/bin/init`). Chaînes de l'init système : parse
  `/system/etc/init`, `/system_ext/etc/init`, `/product/etc/init`,
  `/vendor/etc/init`, `/odm/etc/init` et `/apex/*/etc/*rc`.
- Imports de `/system/etc/init/hw/init.rc` avec `ro.hardware=exynos990`,
  `ro.zygote=zygote64` :
  - présents : `/init.environ.rc`, `init.usb.rc`, `init.usb.configfs.rc`,
    `init.zygote64.rc`, `init.boringssl.zygote64.rc`, `init-perfetto.rc`,
    `mediaserver.zygote64.rc` ;
  - absents : `/init.exynos990.rc` et
    `/vendor/etc/init/hw/init.exynos990.rc` → simples messages d'init ;
    `/vendor/etc/init/init.exynos990.rc` est bien lu par le scan du dossier
    `/vendor/etc/init` (confirmé par les chaînes de l'init système) ;
  - imports OPLUS conditionnels absents (`/odm/init.oplus.*`, Mediatek/Unisoc) :
    non bloquants ; `qspa_default.rc` présent.
- **SELinux** : mapping 30.0 dans `system` ; la politique compile hors appareil
  avec les arguments exacts d'init 17 (`secilc` 3.12 hôte) : code retour 0,
  1 802 267 octets ; `precompiled_sepolicy` ODM rejetée par les hashes → init
  recompile ; `plat_sepolicy_genfs_202404.cil` absent → ignoré. Le binaire ARM64
  `/system/bin/secilc` (371 104 B) est présent dans l'image. **Probable OK** ;
  l'exécution ARM64 et les dénis runtime sous enforcing restent non testés.
- **Services critiques** : `ueventd` (`/system/bin/ueventd`), `lmkd`
  (`/system/bin/lmkd`), `servicemanager` (`/system/bin/servicemanager`),
  `hwservicemanager` (`/system_ext/bin/hwservicemanager`), `vndservicemanager`
  (`/vendor/bin/vndservicemanager`), `keystore2` (`/system/bin/keystore2`),
  `zygote` (`/system/bin/app_process64`) : binaires présents.
  `hwservicemanager` est démarré dans l'action `on init` (ligne 1014) et pose
  `hwservicemanager.ready` (chaîne présente dans le binaire) ; le
  `wait_for_prop hwservicemanager.ready true` de vendor `on late-fs` est donc
  satisfait en temps normal. **Probable OK**.
- **`init_dev_config`** : service `service init_dev_config
  ${ro.vendor.init_dev_config.path}` dans `init.rc` ; la propriété
  `ro.vendor.init_dev_config.path` n'existe dans aucun build.prop des cinq
  partitions Samsung/ColorOS extraites et aucun binaire `init_dev_config`
  n'est présent ; `exec_start init_dev_config` dans `on early-init` échouera
  donc par chemin vide. **Erreur d'init probable mais non bloquante** (commande
  `exec_start` suivie d'autres commandes ; à confirmer par logcat si elle est
  atteinte). C'est un conflit OPLUS/vendor Samsung typique.
- **`adbd`** : `/system/bin/adbd` est absent des cinq partitions, mais ce n'est
  **pas** un binaire manquant : l'APEX `com.android.adbd` (fichier
  `com.google.android.adbd_compressed.apex`, package `com.android.adbd`) porte
  `/bin/adbd` et `/etc/init.rc` qui redéfinit `service adbd
  /apex/com.android.adbd/bin/adbd ... override` ; l'init système lit
  `/apex/*/etc/*rc` (chaîne présente). Donc `adbd` existe une fois l'APEX
  monté (fin du post-fs-data), et les triggers USB le démarreront. **Non
  bloquant** ; dépend du montage APEX.
- **`vold` / `vdc` / `init_user0` / FBE** : `vold` est démarré dans
  `on early-fs`, `vdc checkpoint` dans `post-fs-data`, `installkey /data` et
  `init_user0` plus loin. Aucune ligne `fileencryption=` ni
  `metadata_encryption=` dans le fstab boot ou
  `/vendor/etc/fstab.exynos990` (même situation que le fstab vendor Samsung) ;
  le vendor fournit `ro.crypto.volume.filenames_mode=aes-256-cts`,
  `ro.crypto.allow_encrypt_override=true`,
  `ro.crypto.metadata_init_delete_all_keys.enabled=false`, et les services
  Keymaster 4.0 / strongbox / gatekeeper sont présents. Si Keymaster/keystore2
  échoue, `init_user0` et le montage CE/DE échouent aussi ; **non prouvé,
  risque résiduel** (le blocage BPF arrive de toute façon avant zygote).

### 3.3 `wait_for_prop` et propriétés de blocage

| Propriété / action | Émetteur | Verdict |
|---|---|---|
| `ro.casefolding.adjusted 1` (`on post-fs-data`, ligne 1602) | `casefolding_remover` démarré juste avant ; binaire présent, chaînes `ro.casefolding.adjusted`, `1`, `casefolding_remover` | Probable OK |
| `apexd.status activated` (`post-fs-data`, ligne 1663) | `apexd` (chaîne `activated` dans le binaire) ; APEX valide (§2), bootstrap puis activation | Probable OK (conditionné au montage APEX) |
| `keystore.module_hash.sent true` (`post-fs-data`, ligne 1666) | `keystore2` ; voir §3.4 | Probable OK, dépend de Keymaster 4.0 |
| `odsign.key.done 1` (`post-fs-data`, ligne 1707) | `odsign` ; le `scope_guard` de `odsign_main.cpp` 17 pose `odsign.key.done=1`, `odsign.verification.done=1` et `odsign.verification.success=0` **même en cas d'erreur** ; binaire et `ro.apex.updatable=true` présents | Improbable bloquant (sauf blocage/hang de keystore) |
| `odsign.verification.done 1` (`zygote-start`, ligne 1862) | même `odsign` | Improbable bloquant |
| `vendor.tzdaemon Ready` et `vendor.tzts_daemon Ready` (`vendor on post-fs`) | services vendor `tz_service` (`/vendor/bin/tzdaemon`, présent) et `tzts_service` (`/vendor/bin/tzts_daemon`, présent, chaînes `vendor.tzts_daemon` + `Ready`) ; firmware `/vendor/tee` présent ; `tz_message_receiver` absent mais service non critique | **Conditionnel** : si TEEGRIS/tzdaemon ne démarre pas sous le noyau Artisan+SELinux 17, `on post-fs` reste bloqué (wait_for_prop global) ; non prouvé ici ; pas le premier obstacle connu |
| `hwservicemanager.ready true` (`vendor on late-fs`) | `hwservicemanager` démarré `on init`, chaîne `.ready` présente | Probable OK |
| `bpf.progs_loaded 1` (`on load-bpf-programs`, `netbpfload.rc` ligne 51) | `bpfloader` → APEX `com.android.tethering/bin/netbpfload` | **BLOQUANT CONFIRMÉ**, voir §3.5 |
| `kcmdline.loaded 1` (`kcmdlinectrl.rc`, trigger `kcmdline.binder=*`) | non déclenché si la propriété n'existe pas (ce n'est pas le cas sur Samsung) | Improbable / hors chemin |
| `arm64.memtag.bootctl_loaded 1` (`mtectrl.rc`, trigger `ro.arm64.memtag.bootctl_supported=1`) | non déclenché sans support MTE sur Exynos 990 | Improbable / hors chemin |

Aucun `wait_for_file` bloquant n'a été trouvé dans les rc scannés.
`wait_for_prop` non listés ci-dessus : `odsign`/`apexd`/`keystore` couverts ;
les autres sont des triggers conditionnels OPLUS/QCOM absents sur ce vendor.

### 3.4 Keystore2, Keymaster 4.0 et `keystore.module_hash.sent`

- `keystore2` (2 560 568 B) dépend de `libkm_compat_service.so`,
  `libkeystore2_apc_compat.so`, `libhidlbase.so` (tous présents dans
  `system/lib64`) ; `libkeymaster4support.so`, `libkeymaster4_1support.so`,
  `libkeymaster_messages.so`, `libkeymint_support.so` et
  `libkeymint_fake_latest.so` sont présents.
- Vendor Samsung : services `android.hardware.keymaster@4.0-service` (façade
  HIDL Keymaster 4.0, `libkeymaster4.so` + `libskeymaster4device.so`) et
  `android.hardware.keymaster@4.0_strongbox-service` tous deux `class
  early_hal`, binaires présents ; `gatekeeper@1.0-service` présent ; le
  manifeste vendor déclare `@4.0::IKeymasterDevice/default` et `/strongbox`.
- Code AOSP 17 de `keystore2` : `Maintenance::check_send_module_info()` attend
  `apexd.status=activated`, lit les modules via `IApexService`, puis
  `set_module_info()` appelle `setAdditionalAttestationInfo` avec
  `min_version = KEYMINT_V4 (400)` ; `call_with_watchdog()` **ignore avec
  `Ok(())`** un HAL dont `hw_info.versionNumber < 400` (un Keymaster 4.0
  compat est exposé en KeyMint V1). `keystore.module_hash.sent` est ensuite
  posé à `true`. Donc le wait n'est pas bloqué par l'absence de KeyMint V4+ :
  il dépend surtout de l'initialisation de `keystore2` et de la connexion au
  service Keymaster 4.0 (via `libkm_compat_service`). **Probable OK** ; si le
  service vendor Keymaster ne démarre pas (SELinux/VNDK/HIDL), alors
  `keystore.module_hash.sent` et `init_user0` bloquent — dépendance forte à
  surveiller dans les logs.
- `odsign` a besoin de ce Keymaster via keystore ; en cas d'échec il pose quand
  même `odsign.key.done`/`odsign.verification.done` (scope guard) et retombe
  en JIT zygote ; il ne bloque donc pas le wait, mais l'ART précompilé peut
  être absent.

### 3.5 Point d'arrêt dur certain : `netbpfload` vs noyau 4.19.325

Preuves :

1. **Noyau réellement fourni** : bannière du noyau dans `out/boot.img` :
   `Linux version 4.19.325-cip119-st3-ArtisanKRNL-v5.0.0-stock+` (et
   `4.19.325-cip119-st3-ArtisanKRNL-v5.0.0-stock+ SMP preempt mod_unload
   modversions aarch64`). Version 4.19 < 5.4 et < 5.10.
2. **APEX tethering ColorOS 17** : `/system/apex/com.google.android.tethering_compressed.apex`
   (compressé) contient `original_apex` dont le manifeste est
   `com.android.tethering` ; son payload ext4 contient `/bin/netbpfload`
   (102 400 B) et `/etc/netbpfload.35rc` (3 798 B), ainsi que
   `/etc/netbpfload.rc` et `/etc/netbpfload.33rc`.
3. **Service surchargé** : `/etc/netbpfload.35rc` de l'APEX définit
   `service bpfloader /apex/com.android.tethering/bin/netbpfload` avec
   `disabled`, `oneshot`, `reboot_on_failure reboot,bpfloader-failed`,
   `override`. L'init système lit `/apex/*/etc/*rc` (chaîne dans
   `/system/bin/init`) : le service par défaut `/system/bin/false` de
   `/system/etc/init/netbpfload.rc` est remplacé par l'APEX.
4. **Action qui bloque zygote** : `/system/etc/init/netbpfload.rc` :
   `on load-bpf-programs` → `exec_start bpfloader` → `wait_for_prop
   bpf.progs_loaded 1` (commentaire du fichier : « this will hang if bpfloader
   fails »), avant `exec_start netd1shot`, `start netd`. Dans `init.rc`,
   `trigger load-bpf-programs` (ligne 1093) est déclenché dans `on late-init`
   **avant** `trigger zygote-start` (ligne 1096).
5. **Refus du noyau dans le binaire** : `strings` de
   `/bin/netbpfload` contient :
   - `Android 25Q2 requires kernel 5.4.`
   - `Android 25Q4 requires kernel 5.10.`
   - `Android 26Q3 requires kernel 5.15.`
   - `Android U requires kernel 4.14.` / `Android V requires kernel 4.19.`
   Source AOSP `packages/modules/Connectivity/bpf/loader/NetBpfLoad.cpp`
   (branche android17-release) :
   ```
   if (isAtLeast25Q2 && !isAtLeastKernelVersion(5, 4)) {
       ALOGE("Android 25Q2 requires kernel 5.4.");
       return 6;
   }
   if (isAtLeast25Q4 && !isAtLeastKernelVersion(5, 10)) {
       ALOGE("Android 25Q4 requires kernel 5.10.");
       return 7;
   }
   ```
   Le SDK et `ro.build.version.sdk_full` valent 37 / `37.0`, `codename=REL`
   (`system/build.prop` et `product/etc/build.prop`, identiques) et le
   `netbpfload.rc` système porte l'en-tête `# 2026 2 37 0 0 # 26q2 sdk/api
   level 37.0 - Android 17 Cinnamon Bun QPR0` : les paliers 25Q2 et 25Q4 sont
   actifs. Le noyau 4.19.325 échoue au premier contrôle (5.4) et `netbpfload`
   retourne 6.
6. **Conséquence init** : service `bpfloader` oneshot avec
   `reboot_on_failure reboot,bpfloader-failed` → init redémarre avec le motif
   `bpfloader-failed` (boucle de reboot ou retour bootloader selon le
   bootloader) ; si le reboot ne se fait pas, `init` reste en attente de
   `bpf.progs_loaded=1` et n'atteint jamais `trigger zygote-start`. Dans les
   deux cas, pas de zygote, pas de `system_server`, pas d'écran de boot.

**Verdict : BLOQUANT (certain) pour la v1 sur le noyau Artisan 4.19.325.**
Aucun changement de `.rc`, de SELinux permissif, d'APEX ou de propriété ne
contourne ce contrôle sans modifier le noyau ou le couple tethering/BPF.
Même en retirant le contrôle de version dans le binaire (ce qui invaliderait
la signature AVB de l'APEX), les programmes BPF/maps Android 17 demandent des
capacités noyau 5.4/5.10 absentes de 4.19 et `netd`/`system_server` échouent
ensuite (cas documenté sur les ports Android 17 à noyau 4.9/4.19). La vraie
correction est un noyau ≥ 5.4 (idéalement ≥ 5.10) avec support BPF, ou un
backport noyau équivalent — pas un rebuild de partitions.

### 3.6 Divers services/commandes manquants (non bloquants)

L'audit des 247 fichiers `.rc` des cinq partitions ne montre aucun binaire manquant pour les services `critical`
ou pour les waits listés §3.3, à l'exception du cas BPF. Les manques relevés
sont des services/commandes non critiques ou conditionnels :

- vendor Samsung : `/system/bin/prepare_param.sh`, `/system/bin/sswap`,
  `/system/bin/heimdalld`, `/system/bin/pageboostd`, `/vendor/bin/qfp-daemon`,
  `/vendor/bin/vcd` (`VC-daemon`), `/vendor/bin/tz_message_receiver`
  (`tz_msg_recv`), `/system/bin/mafpc_write` (action `on fs`),
  `/system/bin/move_widevine_data.sh`, `/system/bin/wlandutservice` ;
  `tz_msg_recv` est démarré par vendor `on post-fs` mais son échec n'affecte
  pas le wait (qui porte sur `tzdaemon`) ;
- ColorOS : `sys_opex_postinstall` / `vnd_opex_postinstall`
  (`/system/bin/opex_postinstall.sh`, `/vendor/bin/opex_postinstall.sh`),
  déclenchés seulement sur `oplus.opex.done=1` ; `drm` désactivé/gaté QCOM ;
  `boringssl_self_test32`/`media32`/`snap_utility_32` absents sur une image
  64 bits unique (`ro.zygote=zygote64`, `abilist=arm64-v8a`), non démarrés ;
  `traced_relay` optionnel ; scripts OPLUS de debug dans `system_ext` absents
  mais services non critiques.
- Doublons de noms de service sans gravité : `horae` (init.rc / horae.rc),
  `tz_service`/`tzts_service` (init.exynos990.rc / teegris_v4.rc),
  `console` (init.recovery.exynos990.rc / init.rc), `onbootlog`,
  `mm_set_feature_disable1` ; à noter que `zygote` n'est pas un vrai doublon
  au runtime : seul `init.zygote64.rc` est importé par `ro.zygote=zygote64`.

---

## 4. Conflits vendor Samsung Android 11 vs framework ColorOS 17

### 4.1 HAL et VINTF

- Le manifeste vendor Samsung déclare 92 HAL ; les principales interfaces
  exposées sont HIDL : `android.hardware.audio@6.0` /
  `audio.effect@6.0`, `graphics.composer@2.3`,
  `graphics.allocator@2.0`, `camera.provider@2.6` (+
  `vendor.samsung.hardware.camera.provider@4.0`), `sensors@2.0`,
  `keymaster@4.0` (default + strongbox), `gatekeeper@1.0`, `health@2.0/2.1`,
  `wifi@1.4`, `bluetooth@1.0`, `gnss@2.1`, etc. ; côté AIDL vendor :
  `power` (IPower/default), `light` (ILights/default), `media` Samsung.
- La matrice de compatibilité ColorOS 17 (`compatibility_matrix.device.xml` et
  `compatibility_matrix.202404.xml`) attend des HAL **AIDL** absentes du
  vendor Samsung : `android.hardware.audio.core` (v1–3),
  `audio.effect` AIDL, `graphics.allocator` AIDL (v1–2),
  `graphics.composer3` AIDL (v3), `camera.provider` AIDL (v1–3),
  `sensors` AIDL (v2), `health` AIDL (v3), `power` AIDL v5,
  `security.keymint` AIDL (v1–3), etc.
- Conséquence : la v1 ayant vidé `compatibility_matrix.4.xml` et `libvintf` 17
  ne vérifiant plus la présence des HAL, **VINTF ne bloque pas** ces absences
  (seuls les deux faux positifs sepolicy 30.0/vendor-ndk 30 subsistent, non
  bloquants). Mais à l'exécution, SurfaceFlinger (composer3),
  audioserver (audio.core), cameraserver, sensorservice et le keystore AIDL
  sont exposés à des services introuvables ou à un fallback HIDL incertain ;
  ce sont des risques fonctionnels (affichage, audio, caméra, capteurs,
  empreinte, IMS/radio) et non des preuves de blocage avant zygote.
- Keymaster 4.0 est le cas le mieux couvert : `keystore2` 17 embarque le
  wrapper compat HIDL (`libkm_compat_service.so`, `libkeymaster4support.so`,
  `libkeystore2_apc_compat.so`) et le saut des HAL < KeyMint V4 est explicite
  pour l'attestation de modules (§3.4). Cela reste une dépendance forte à
  vérifier dans logcat (`keystore2`, `keymaster`, `vold`).

### 4.2 Propriétés

- Pas de conflit global bloquant dans les build.prop :
  - `ro.vndk.version=30` (vendor/default.prop) est requis et fourni ;
  - `ro.zygote=zygote64` (vendor/default.prop) correspond à l'image ColorOS
    64 bits unique (`system`/`product` sans 32 bits) et sélectionne
    `init.zygote64.rc` ;
  - `ro.build.version.sdk=37`, `sdk_full=37.0`, `release=17` viennent de
    `system` et `product` ; le vendor expose seulement `ro.vendor.build.*=30`
    (namespacé, attendu pour un vendor API 30) ;
  - `ro.apex.updatable=true` et `persist.sys.fuse.passthrough.enable=true` ont
    la même valeur des deux côtés ;
  - conflits réels : `dalvik.vm.heapsize` = `36m` dans `system` contre `512m`
    dans `vendor/build.prop` (le dernier chargé gagne ; impact mémoire, pas
    boot) ; `ro.build.display.id` = `for x1s by tt:@flobrg59` dans `system`
    contre `CP2A.260605.016 release-keys` dans `product/etc/build.prop`
    (risque cosmétique sur le branding selon l'ordre de chargement).
- Propriétés crypto vendor historiques : `ro.crypto.fde_algorithm`,
  `ro.crypto.fuse_sdcard`, `ro.crypto.volume.filenames_mode=aes-256-cts`,
  `ro.crypto.allow_encrypt_override=true`,
  `ro.crypto.metadata_init_delete_all_keys.enabled=false` ; les deux premières
  sont FDE (ignorées en FBE Android 17), les autres sont sans conflit connu.
  `ro.hardware.keystore=mdfpp` et `ro.hardware.keystore_desede=true` sont des
  vestiges Samsung lus éventuellement par le HAL Keymaster, pas par
  keystore2.
- Propriétés manquantes côté Samsung attendues par ColorOS :
  `ro.vendor.init_dev_config.path` (service `init_dev_config` sans chemin,
  §3.2), props `ro.boot.*` OPLUS/QCOM (`ro.boot.prjname`,
  `ro.boot.vendor.qspa.modem`, etc.) qui laissent simplement leurs triggers
  inactifs ; `ro.boot.hardware=exynos990` (cmdline) fait sauter les blocs
  `ro.boot.hardware=qcom` de `init.rc`, ce qui est voulu sur Exynos.
- `init.vendor.sysfw.rc` pose `apexd.config.dm_create.timeout=10000`,
  `dm_delete.timeout=10000`, `loop_wait.attempts=40` dans `on late-init` :
  utile pour `apexd` sur ce matériel, sans conflit.

### 4.3 Services et fichiers

- Vendor Samsung attend des binaires du system Samsung absents de ColorOS
  (§3.6) : non critiques pour la plupart, mais leurs erreurs d'init polluent
  les logs et certains services Samsung (SysScope `prepare_param`, RamPlus
  `sswap`, `heimdalld`, `pageboostd`, `qfp-daemon`, `VC-daemon`) ne
  démarreront pas.
- ColorOS attend des chemins OPLUS (`init_dev_config`, scripts `opex`,
  services qcom/oplus) absents ou neutralisés ; non bloquants hors
  `init_dev_config`.
- Le fstab vendor `/vendor/etc/fstab.exynos990` garde des drapeaux
  `avb`/`avb_keys` sur `system`, `product`, `vendor`, `odm`, et ne contient pas
  `system_ext` ni les `my_*` ; ces partitions sont déjà montées au premier
  étage par le fstab du boot ramdisk, et le fstab vendor ne sert qu'aux
  montages restants (`/data`, cache, efs, etc.) ; pas de blocage identifié,
  mais c'est une redondance à connaître si `mount_all /vendor/etc/fstab...
  --early` est exécuté au second étage.

---

## 5. Correctif, v2 et probabilité

- **Aucun correctif concret et limité n'est applicable.** Le seul point
  nouvellement prouvé bloquant est le contrôle de version noyau dans
  `netbpfload` (et les fonctionnalités BPF 5.4/5.10 associées). Corriger
  impose de changer le noyau (Artisan 4.19 → 5.4/5.10 avec support BPF) ou
  de backporter les fonctions BPF nécessaires, ce qui sort du périmètre
  « correctif limité via outils existants » et ne peut pas être fait par un
  simple rebuild d'image. Modifier l'APEX tethering casserait sa signature AVB
  et ne suffirait pas aux programmes BPF.
- **Pas de v2** : reconstruire les 13 partitions, le super et le zip (~16 Go
  minimum, disque 22 Gio libres ici mais outils de reconstruction `/tmp`
  absents) n'augmenterait pas la probabilité de boot tant que le noyau reste
  4.19. Le zip v1 reste l'artefact publié, inchangé (SHA-256
  `e805fea2…b3b495`, 7 287 911 598 octets).
- **Probabilité honnête révisée : ≈ 0 % (0–2 %).** L'échec est déterministe
  sur le noyau fourni : `netbpfload` exige 5.4/5.10, le noyau est 4.19.325,
  le service `bpfloader` est lancé avant `zygote-start`. La marge 0–2 %
  couvre uniquement une hypothèse non observée (par exemple un chemin de
  démarrage différent qui n'exécuterait pas `load-bpf-programs`), pas une
  preuve de succès.

### Limites

- **Aucun téléphone, aucun flash, aucun boot exécuté.** Les conclusions
  viennent de la lecture des binaires/images, de `avbtool`, de `strings` et
  des sources AOSP 17 consultées en ligne.
- Pas d'exécution ARM64 de `apexd`, `secilc`, `keystore2`, `tzdaemon`,
  `netbpfload` ; pas de test du noyau Artisan avec les APEX ColorOS.
- La configuration noyau complète (`/proc/config.gz`) n'a pas été extraite ;
  la version 4.19.325 suffit à établir l'échec de `netbpfload`.
- Les dénis SELinux à l'exécution et le comportement des HAL AIDL/HIDL
  Samsung ne sont pas évalués ; ils restent des risques fonctionnels majeurs
  même si le noyau était mis à jour.
- Les partitions `my_*` n'ont pas été ré-extraites ce round ; leur présence et
  leurs SHA sont ceux vérifiés à la construction (`work/super/verify.json`).
