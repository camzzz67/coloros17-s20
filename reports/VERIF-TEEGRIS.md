# Vérification statique TEEGRIS — `tzdaemon`, `tzts_daemon`, Keymaster 4.0, `keystore2`

Date : 2026-12-17. Dépôt : `camzzz67/coloros17-s20`, branche `main`
(commit de base `70aadaa5e5219b6c877a0536566d0eed5555c326`, arbre
`e53a4053941ef2cadb7043104ce48ca0cf832528`). Portée : **statique
uniquement**. Aucun téléphone n'a été utilisé, aucun zip n'a été flashé,
aucun boot n'a été tenté. **Rien dans ce rapport ne prouve que la v2 démarre.**

## 0. Conclusion

1. **Aucune v3 n'est construite ni publiée.** Aucun correctif limité et sûr
   n'est justifié dans `hw/` : les noms de propriétés et les configurations
   correspondent ; forcer `Ready` ne répare pas Keymaster/StrongBox/`keystore2`
   et ajoute un risque de blocage plus loin ; modifier les `.rc` vendor sort
   du périmètre de la v2 (partition `vendor` Samsung non reconstruite).
2. **La chaîne TEEGRIS est complète et statiquement cohérente.** Les binaires
   `tzdaemon` et `tzts_daemon`, `libteecl.so`, les bibliothèques Keymaster 4.0,
   les 30 fichiers TA de `/vendor/tee`, les `.rc`, les permissions `ueventd`,
   les contextes de propriétés et les règles SELinux sont présents. Le noyau
   Artisan fournit `CONFIG_TZDEV=y`, `TEEGRIS_VERSION=4`, `TZLOG`, `TZIRS`,
   `TZDEV_BOOST`, `CONFIG_SAMSUNG_TUI=y` et crée `/dev/tzdev`, `/dev/tziwsock`,
   `/dev/tziwshmem` et `/dev/tuihw`. **Aucun point d'arrêt dur statiquement
   visible** n'a été trouvé dans cette chaîne.
3. **TEEGRIS peut donc émettre ses deux propriétés `Ready` statiquement, mais
   ce n'est pas prouvé à l'exécution.** L'exécution ARM64 réelle des ioctls
   `/dev/tzdev`, des SMC TrustZone, de SELinux enforcing et de
   Keymaster/`keystore2` sous ColorOS 17 reste non testée.
4. **Sans TEEGRIS, le blocage pré-zygote est certain** : les deux
   `wait_for_prop` vendor sont globaux et sans timeout. **Avec un faux
   `Ready`, on ne peut pas prouver formellement que le boot complet est
   impossible, mais on prouve qu'il n'est pas sûr** : Keymaster 4.0 et
   StrongBox dépendent du TEE, `keystore2` est un service critique et
   `keystore.module_hash.sent` reste un wait global non conditionnel. Sans
   TEE, ce ne sont pas seulement l'empreinte et le chiffrement qui échouent :
   keystore/clés/attestation et le chemin de boot sont touchés.
5. **Probabilité honnête révisée : ≈15–22 % (≈18 %)** de boot complet jusqu'à
   Android. C'est une estimation raisonnée, pas une mesure ; la hausse est
   modeste car l'absence d'arrêt dur TEEGRIS ne prouve pas l'exécution.
6. La v1 et la v2 publiées restent intactes :
   - v1 : `ColorOS17-S20.zip`, 7 287 911 598 octets, SHA-256
     `e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495` ;
   - v2 : `ColorOS17-S20-v2.zip`, 7 287 892 916 octets, SHA-256
     `c640ba7b347f1328837ec74c30f26d377997eb8f21ff1177a1775c5843bd1def`,
     MD5 `e9223a1b14fc441c14c8004cee63d2d6`, GoFile
     <https://gofile.io/d/vTQKguxX>, release GitHub `v2` id 486483427 ;
   - `out/boot.img`, 44 994 560 octets, SHA-256
     `95934d91d85ee8361b7fa3cf500c3a1e59dca95a32510e3c25704143e40e6115`.
   Aucun de ces fichiers n'a été modifié par cet audit.

---

## 1. Binaires, données, configurations et propriétés TEEGRIS

### 1.1 Inventaire dans la ROM (vendor Samsung A11)

Source : arbre vendor extrait (lecture seule), fichiers ci-dessous.

| Élément | Taille (B) | SHA-256 (début) | État |
|---|---:|---|---|
| `/vendor/bin/tzdaemon` | 79 768 | `ee2941e775c7…` | **PRÉSENT** |
| `/vendor/bin/tzts_daemon` | 26 424 | `3c6352428446…` | **PRÉSENT** |
| `/vendor/lib64/libteecl.so` | 46 832 | `e197d3ae2889…` | **PRÉSENT** |
| `/vendor/lib/libteecl.so` (32 bits) | 58 820 | — | **PRÉSENT** |
| `/vendor/lib64/libkeymaster_helper.so` | 199 576 | `eaa01223dece…` | **PRÉSENT** |
| `/vendor/lib64/libskeymaster4device.so` | 53 176 | `598f33dd86ac…` | **PRÉSENT** |
| `/vendor/lib64/libhermes.so`, `libhermes_bdbridge.so` | 48 984 / 24 272 | — | **PRÉSENTS** |
| `/vendor/bin/hw/android.hardware.keymaster@4.0-service` | 11 840 | `597630af4056…` | **PRÉSENT** |
| `/vendor/bin/hw/android.hardware.keymaster@4.0_strongbox-service` | 111 392 | `163980dff35e…` | **PRÉSENT** |
| `/vendor/etc/init/teegris_v4.rc` | 665 | `a046085a6d25…` | **PRÉSENT** |
| `/vendor/etc/init/pa_daemon_teegris.rc` | 286 | `05c3c309b09a…` | **PRÉSENT** |
| `/vendor/etc/init/android.hardware.keymaster@4.0-service.rc` | 481 | `f8f7a87f5dbd…` | **PRÉSENT** |
| `/vendor/tee/` (30 fichiers TA) | 16 150 425 | — | **PRÉSENT** |
| dont `00000000-0000-0000-0000-4b45594d5354` (**KEYMST**) | 424 833 | `4a1603b5fbdd…` | **PRÉSENT** |
| `/vendor/bin/tz_message_receiver` | — | — | **ABSENT** (service de debug, non bloquant) |

Détails complémentaires :

- `/vendor/tee` contient 30 fichiers, dont les TA `KEYMST` (424 833 B),
  `PROCA` (162 861 B), `FINDEB` (3 529 221 B), `SEC_FR` (8 945 133 B), etc.,
  et le sous-répertoire `/vendor/tee/driver/` avec 5 fichiers (dont
  `00000000-0000-0000-0000-494363447256` / `ICcDrv`, 14 477 B, charger
  `ACSD_DRV` de `tzts_daemon`) ; `/vendor/tee/tui` est présent.
- Dépendances dynamiques : `tzdaemon` (`liblog`, `libcutils`, `libbase`,
  `libutils`, `libdl`/`libc`), `tzts_daemon`, `libteecl`, Keymaster et
  StrongBox ont leurs `DT_NEEDED` présents dans vendor (les `libc/libm/libdl`
  viennent des APEX runtime bionic, normal).
- `tzdaemon` et `libteecl.so` référencent `/dev/tzdev`, `/dev/tziwsock`,
  `/dev/tziwshmem`, `/dev/tuihw`, `/dev/socket/tz`, `/data/vendor/tee`,
  `/mnt/vendor/efs/tee/srt`, `/data/vendor/tee/log`. `tzts_daemon` charge
  `//vendor/tee/driver/`, ouvre le socket `/dev/socket/tz` via `libteecl` et
  écrit son log dans `/data/vendor/tee/log`. `libkeymaster_helper.so` référence
  `%vendor.tzts_daemon`, `Ready`, `KEYMST` et
  `/vendor/tee/00000000-0000-0000-0000-4b45594d5354`.
- Manifeste vendor (`/vendor/etc/vintf/manifest.xml:181-190`) : déclare
  `@4.0::IKeymasterDevice/default` et `/strongbox` ; les services `.rc` sont
  `class early_hal`, `user system`, `group system drmrpc`.

### 1.2 Services et actions init

`/vendor/etc/init/teegris_v4.rc` (intégral) et `/vendor/etc/init/init.exynos990.rc`
(définitions jumelles) :

| Élément | Preuve | État |
|---|---|---|
| `service tz_service /vendor/bin/tzdaemon` | `teegris_v4.rc:17-21`, `init.exynos990.rc:1236-1240` : `class core`, `user system`, `group system readproc`, `disabled` | **PRÉSENT**, définitions identiques |
| `service tzts_service /vendor/bin/tzts_daemon` | `teegris_v4.rc:23-27`, `init.exynos990.rc:1250-1254` : `class core`, `user system`, `group system`, `disabled` | **PRÉSENT**, définitions identiques |
| `on post-fs` (x2) | `teegris_v4.rc:1-12`, `init.exynos990.rc:374-390` : `mkdir /mnt/vendor/efs/tee`, `mkdir /dev/socket/iwt{,/ca}`, `start tz_service`, `wait_for_prop vendor.tzdaemon Ready`, `setprop vendor.TEEGRIS.loaded true`, `write /proc/iccc_ready 1`, `start tzts_service`, `wait_for_prop vendor.tzts_daemon Ready` | **PRÉSENT**, actions dupliquées |
| `on post-fs-data` | `teegris_v4.rc:14-16` : `mkdir /data/vendor/tee 0700 system system` ; `init.exynos990.rc:392+` | **PRÉSENT** |
| `service tz_msg_recv /vendor/bin/tz_message_receiver` | `init.exynos990.rc:1244-1248`, démarré ligne 385 | **BINAIRE ABSENT** ; service de debug, aucun wait associé |
| `service proca` | `pa_daemon_teegris.rc:2-5` ; déclencheurs ligne 8 (`sys.tzdaemon=Ready`) et ligne 11 (`late-fs && vendor.tzdaemon=Ready`) | **PRÉSENT** ; le trigger `sys.tzdaemon` est obsolète, le second fonctionne |

Les doublons de services et d'actions ne bloquent pas : les définitions de
services sont identiques (le premier service enregistré suffit), et les deux
actions `on post-fs` attendent les mêmes propriétés ; après émission, les deux
se débloquent. `start tz_msg_recv` échoue sur un binaire absent, mais `start`
n'est pas un `wait_for_prop` et n'arrête pas la file d'init.

### 1.3 Propriétés émises et attendues

| Propriété | Émetteur / preuve | Attendu par | État |
|---|---|---|---|
| `vendor.tzdaemon=Ready` | `tzdaemon` : chaîne `vendor.tzdaemon` et `Ready` ; xrefs `.text` `0x66c8` (`Ready`) / `0x66cc` (`vendor.tzdaemon`) ; import `__system_property_set@LIBC` | `init.exynos990.rc:386`, `teegris_v4.rc:7`, `pa_daemon_teegris.rc:11` ; `libkeymaster_helper.so` / HALs Samsung | **NOM CONFORME** |
| `vendor.tzts_daemon=Ready` | `tzts_daemon` : chaînes `vendor.tzts_daemon` + `Ready`, xrefs `.text` `0x2cac` / `0x2cb0`, chaîne `property_set failed`, import `__system_property_set` | `init.exynos990.rc:390`, `teegris_v4.rc:11` ; `libkeymaster_helper.so` (`nwd_tz_open`) ; HAL gatekeeper/vaultkeeper/etc. | **NOM CONFORME** |
| `vendor.TEEGRIS.loaded=true` | init via `setprop` dans `on post-fs` (`vendor_init`) | HALs Samsung / debug ; pas d'autre wait | **NOM CONFORME** |
| `vendor.secureos.tzdaemon.version` | `tzdaemon` (optionnel, message « Not critical, continue... ») | informations version | **OPTIONNEL** |
| `sys.tzdaemon=Ready` | personne ne l'émet (ancien nom) | `pa_daemon_teegris.rc:8` uniquement | **OBSOLÈTE** ; le trigger `vendor.tzdaemon=Ready` ligne 11 démarre aussi `proca` |

Contexte SELinux des propriétés : `/vendor/etc/selinux/vendor_property_contexts`
lignes 29, 31, 213, 220 : `vendor.tzdaemon` → `vendor_tzdaemon_prop`,
`vendor.tzts_daemon` → `vendor_tztsdaemon_prop`, `vendor.TEEGRIS.` et
`vendor.teegris.` → `vendor_teegris_prop`. Aucune occurrence de ces noms dans
`/system/etc/selinux/plat_property_contexts` (pas de conflit ni de renommage
ColorOS 17) ; `plat_pub_versioned.cil:4305,4350` mappe les types publics
`tzdaemon_prop_30_0` / `tztsdaemon_prop_30_0`.

### 1.4 Permissions et chemins

- `ueventd.rc:291-296` : `/dev/tzdev 0666 system system`,
  `/dev/tziwsock 0666 system system`, `/dev/tziwshmem 0660 system system`,
  `/dev/tuihw 0660 system system`, `/dev/tzirs 0660 system system`.
  `tzdaemon`/`tzts_daemon` tournent `user system` ; les modes couvrent leurs
  accès (0666 pour `tzdev`/`tziwsock`, 0660 propriétaire `system` pour
  `tziwshmem`/`tuihw`).
- Labels `vendor_file_contexts` : `/vendor/tee(/.*)?` → `tee_file` (ligne 133),
  `/dev/tuihw` et `/dev/tzirs` → `tz_device` (922, 924), `/dev/tzdev`,
  `/dev/tziwsock`, `/dev/tziwshmem` → `tz_user_device` (923, 982, 1016),
  `/data/vendor/tee(/.*)?` → `tee_vendor_data_file` (552),
  `/mnt/vendor/efs/tee(/.*)?` → `tee_efs_file` (607).
- Montages : `fstab.exynos990` et `hw/ref/fstab.exynos990.x1s-artisan:27-28`
  montent `/data` (f2fs, sans `fileencryption=` ni `metadata_encryption=`) et
  `/dev/block/by-name/efs` sur `/mnt/vendor/efs` (ext4, `wait,check`), donc
  `/mnt/vendor/efs/tee` est accessible après la phase fs.

---

## 2. Dépendances noyau, TrustZone et SELinux

### 2.1 Configuration noyau Artisan (extraite de `out/boot.img`)

Source : `work/audit/kernel-embedded.config` (183 327 B, SHA-256
`5276c621…f833`), noyau
`4.19.325-cip119-st3-ArtisanKRNL-v5.0.0-stock+`, source Artisan
`Android-Artisan/android_kernel_samsung_exynos990`, commit
`0fc53c9a554ec990732c0cdf9cc9e434a15139dd`.

| Option / dépendance | État | Preuve |
|---|---|---|
| Driver TEEGRIS Samsung | **OUI** | `CONFIG_TZDEV=y` (1648) ; `CONFIG_TZDEV_USE_ARM_CALLING_CONVENTION=y` (1650) ; `TZDEV_IWI_EVENT=254`, `TZDEV_IWI_PANIC=255`, `TZDEV_SWD_PANIC_IS_CRITICAL=y` (1651-1653) ; `TZDEV_SK_MULTICORE=y` (1657) ; `TZDEV_BOOST=y` (1662) ; `TZDEV_KTHREADS_SMPBOOT=y` (1672) |
| Version TEEGRIS | **OUI, cohérente** | `CONFIG_TEEGRIS_VERSION=4` (1670), en accord avec `teegris_v4.rc` ; pas de `TEEGRIS_VERSION=2/3` |
| Logs et TZIRS | **OUI** | `CONFIG_TZLOG=y` (1654), `TZLOG_PG_CNT=8` (1656), `CONFIG_TZ_BOOT_LOG=y` ; `CONFIG_TZIRS=y` (1659) |
| `/dev/tzdev` | **OUI** | `core/tzdev.c:235` (`.name = "tzdev"`), `tzdev_init` en `module_init` (`tzdev.c:350-361`) ; chaîne noyau `tzdev` présente |
| `/dev/tziwsock` | **OUI** | `core/uiwsock.c:413` (`.name = "tziwsock"`), `early_initcall(tz_uiwsock_init)` (`uiwsock.c:464-484`) ; chaîne noyau `tziwsock` présente |
| `/dev/tziwshmem` | **OUI** | `core/umem.c:166` (`.name = "tziwshmem"`) ; chaîne noyau `tziwshmem` présente ; `umem.c` est bien compilé par `core/Makefile` sous `CONFIG_TZDEV` |
| `/dev/tuihw` | **OUI** | `CONFIG_SAMSUNG_TUI=y` (1673) ; `drivers/misc/tui/Makefile:5-7` construit `main.o`/`stui_core.o`/`stui_inf.o` sous `CONFIG_SAMSUNG_TUI` ; `tui/stui_core.h:28` `STUI_DEV_NAME "tuihw"`, `tui/main.c:112-130` `device_create` ; chaîne noyau `tuihw` présente |
| `CONFIG_TZTUI` (ancien TUI tzdev) | **NON / absent** (1660) | **Non bloquant** : `extensions/tui_fts.c` n'est pas construit, mais le driver TUI séparé `CONFIG_SAMSUNG_TUI=y` fournit `/dev/tuihw` attendu par `tzdaemon` |
| `CONFIG_TZ_NWFS`, `CONFIG_TZ_SCMA`, `CONFIG_TZDEV_DEPLOY_TZAR`, `CONFIG_HERMES` | **NON / absents** (1667-1669, 2219) | Extensions optionnelles (fsdev, SCMA, déploiement startup.tzar, Hermès) ; aucune n'est référencée par `tzdaemon`, `tzts_daemon` ni Keymaster 4.0 pour émettre `Ready` |
| Modèle / plateforme | **OUI** | `CONFIG_SOC_EXYNOS9830=y` (324), `CONFIG_EXYNOS_SOC_NAME="9830"` (3488), `CONFIG_ARCH_EXYNOS=y` (295) |
| TrustZone / firmware TEEGRIS | **stock S20 non modifié** | Le kernel et le vendor utilisent le TEEGRIS 4 Samsung d'origine ; le firmware TrustZone n'est pas dans le zip ; pas de preuve statique de désaccord |

Vérification des chaînes du noyau (Image ARM64 extraite de `out/boot.img`) :
`tzdev` à l'offset 25 081 244, `tziwsock` 31 449 486, `tziwshmem` 33 866 523,
`tuihw` 33 026 009. La chaîne `iccc_ready` est **absente** du noyau, et
`/proc/iccc_ready` n'est créé par aucun code trouvé.

### 2.2 `/proc/iccc_ready` absent : bloquant ?

**Non.** `write /proc/iccc_ready 1` est exécuté après `setprop
vendor.TEEGRIS.loaded true`, avant `start tzts_service`. Dans init 17 :
`do_write()` (`init_builtins.cpp:861-868`) renvoie une erreur enveloppée par
`ErrorIgnoreEnoent()` si `WriteFile` échoue ; `Action::ExecuteCommand()`
(`init_action.cpp:159-177`) journalise l'échec et l'action continue. Aucun
`wait_for_prop` ni consommateur kernel n'attend `/proc/iccc_ready`. C'est une
commande sans effet sur S20/ColorOS 17, pas un point d'arrêt.

### 2.3 SELinux : contextes et autorisations de la chaîne

Politique vendor `vendor_sepolicy.cil` + politique plate ColorOS 17
`plat_sepolicy.cil` (même base que la v2 ; le mapping 30.0 de la v2 compile
hôte rc 0, voir `reports/secilc-v1.log` et `reports/VERIF-STATIQUE-v1.md`).

| Vérification SELinux | État | Preuve (fichier:ligne) |
|---|---|---|
| Transition init → `tzdaemon` | **OUI** | `allow init_30_0 tzdaemon_exec (file (read getattr map execute open))` 16134 ; `allow init_30_0 tzdaemon (process (transition))` 16135 ; `siginh rlimitinh` 16138 ; `entrypoint` 16136 |
| Transition init → `tztsd` | **OUI** | `allow init_30_0 tztsd_exec (file (read getattr map execute open))` 13478 ; `allow init_30_0 tztsd (process (transition))` 13479 ; `entrypoint` 13480 ; `siginh rlimitinh` 13482 |
| `tzdaemon` pose `vendor.tzdaemon` | **OUI** | `allow tzdaemon vendor_tzdaemon_prop (property_service (set))` 13452 |
| `tztsd` pose `vendor.tzts_daemon` | **OUI** | `allow tztsd vendor_tztsdaemon_prop (property_service (set))` 13491 ; `tzdaemon` a aussi l'autorisation 13468 |
| init/vendor_init pose `vendor.TEEGRIS.loaded` | **OUI** | `allow vendor_init_30_0 vendor_teegris_prop (property_service (set))` 16091 |
| `tzdaemon` → devices TEEGRIS | **OUI** | `tz_user_device` (chr_file read/write/ioctl/open/map) 16260 ; `tz_device` 16141 ; `tz_socket` sock_file write 16143 ; `kmsg_device_30_0` 16142 |
| `tztsd` → devices TEEGRIS | **OUI** | `tz_user_device` 13488 (ioctl) et 16265 (read/write/ioctl/open) ; `tz_device` 13486 ; `tz_socket` dir create/write 13484-13485 ; `tee_efs_file` dir search 16266 |
| `tzdaemon` → `/data/vendor/tee` et `/mnt/vendor/efs/tee` | **OUI** | `tee_vendor_data_file` dir/file read/write/create 13470-13471 ; `tee_efs_file` dir/file read/write/create 13446-13447, 16261 |
| Lecture de `/vendor/tee` (`tee_file`) par les domaines vendor | **OUI (règle plate générique)** | `/vendor/tee(/.*)?` → `tee_file` (`vendor_file_contexts:133`) ; `vendor_sepolicy.cil:793` ajoute `tee_file` à `vendor_file_type` ; `plat_sepolicy.cil:85618` définit `base_typeattr_241 = (and (domain) (not (coredomain)))` ; `plat_sepolicy.cil:24524,24529` autorisent `base_typeattr_241 vendor_file_type (dir/file read open map ...)` ; `tzdaemon`, `tztsd`, `hal_keymaster_default` sont des domaines vendor non-coredomain |
| Contexte de propriété libellé / lisible par Keymaster | **OUI** | `allow hal_keymaster_default vendor_tztsdaemon_prop (file (read getattr map open))` 4674 ; `allow hal_keymaster_default vendor_teegris_prop (file read...)` 16283 ; `allow hal_keymaster_default tzdaemon_prop_30_0 (file read...)` 16282 ; `allow hal_gatekeeper_default vendor_tztsdaemon_prop (file read...)` 4615 |
| Domaines permissifs | **NON** | Aucun `(permissive tzdaemon)` ni `(permissive tztsd)` trouvé ; ils tournent enforcing comme le reste |

Point d'attention résolu : l'absence apparente de règle `allow tzdaemon tee_file`
dans la politique vendor est compensée par la règle plate générique sur
`vendor_file_type` (tous les domaines vendor), qui inclut `tee_file`. Les
accès aux devices, aux données TEE, aux propriétés et les transitions sont
présents. Aucun déni SELinux structurant n'est visible statiquement pour
émettre `Ready`, sous réserve de l'exécution réelle (dénis imprévus,
`/dev/socket/tz`, logs `tztsd`).

---

## 3. Ce que ColorOS 17 attend et ce qui est perdu sans TEE

### 3.1 Qui attend les propriétés TEEGRIS

| Attente / déclencheur | Fichier(s) | Effet |
|---|---|---|
| `wait_for_prop vendor.tzdaemon Ready` puis `vendor.tzts_daemon Ready` | `init.exynos990.rc:386,390` ; `teegris_v4.rc:7,11` ; actions `on post-fs` | **Bloquant global** : `wait_for_prop` n'a pas de timeout et met en pause la file d'actions d'init (`reports/VERIF-BPF-4.19.md` §2.10, `init_init.cpp`) ; tout ce qui est derrière (late-fs, post-fs-data, APEX, keystore, `init_user0`, netbpfload, zygote-start) attend |
| `wait_for_prop hwservicemanager.ready true` | `init.exynos990.rc:955-957` (`on late-fs`) | Bloqué tant que `on post-fs` n'a pas fini ; sinon normalement OK |
| `wait_for_prop ro.casefolding.adjusted 1` | `init.rc:1602` (`on post-fs-data`) | Derrière le blocage TEEGRIS |
| `wait_for_prop apexd.status activated` | `init.rc:1663` | Derrière le blocage TEEGRIS |
| `wait_for_prop keystore.module_hash.sent true` | `init.rc:1666` | **Second wait global non conditionnel** ; nécessite `keystore2` + Keymaster 4.0 fonctionnels (donc TEE) ; voir §3.2 |
| `init_user0` | `init.rc:1678` | Derrière `keystore.module_hash.sent` ; dépend de vold/keystore2 |
| `wait_for_prop odsign.key.done 1` / `odsign.verification.done 1` | `init.rc:1707`, `1862` | Derrière ; `odsign` pose ses props même en erreur (`reports/VERIF-BOOT-v1.md` §3.4) |
| `wait_for_prop bpf.progs_loaded 1` | `netbpfload.rc:51` | Derrière TEEGRIS ; déjà audité (`reports/VERIF-BPF-4.19.md`) |
| `on property:sys.tzdaemon=Ready` | `pa_daemon_teegris.rc:8` | **Trigger mort** : aucun émetteur de `sys.tzdaemon` ; sans effet, ne bloque pas |
| `on late-fs && property:vendor.tzdaemon=Ready` | `pa_daemon_teegris.rc:11` | Démarre `proca` (non bloquant) quand `vendor.tzdaemon=Ready` existe ; n'est pas un `wait_for_prop` |

Aucun fichier plate ColorOS 17 (`.rc`, `plat_property_contexts`,
`plat_sepolicy.cil`, binaires système scannés) ne contient de wait ou de
contrôle explicite sur `vendor.tzdaemon`/`vendor.tzts_daemon`/`vendor.TEEGRIS`.
Les waits bloquants sont dans les `.rc` vendor Samsung, exécutés par l'init
ColorOS 17. Il n'y a donc **ni renommage ColorOS 17 ni attente plate
contradictoire** ; la conséquence plate est le blocage global de la file
d'init, puis la dépendance de `keystore2` à Keymaster/TEE.

Autres consommateurs des propriétés (non bloquants pour la file d'init, mais
signalés par recherche de chaînes dans le vendor) : `libkeymaster_helper.so`,
`gatekeeper.exynos990.so`, `vaultkeeperd`, `libwsmd_functions.so`,
`libssp_support.so`, `vendor.samsung.hardware.tlc.iccc@1.0-impl.so`,
`...hdm@1.1-impl.so`, `...snap@1.0-impl.so`, et le service strongbox.

### 3.2 Chaîne Keymaster 4.0 → `keystore2` : dépendance au TEE

1. **Keymaster 4.0 et StrongBox sont bien dans le vendor** : binaires et `.rc`
   `class early_hal`, `user system`, `group system drmrpc` ; manifeste vendor
   `@4.0::IKeymasterDevice/default` et `/strongbox` ; `init.rc:1217` fait
   `class_start early_hal` dans `on post-fs`. Keymaster 4.0 est une façade HIDL
   qui s'appuie sur `libkeymaster_helper.so`/`libteecl.so` et les TA
   `KEYMST` de `/vendor/tee`.
2. **`libkeymaster_helper.so` attend/requiert `tzts_daemon` et le TEE** :
   symbole `nwd_tz_open` (0x2b0a0, taille 960) ; chaînes à `0xe08f`
   `%vendor.tzts_daemon` et `0xe0a4` `Ready` ; références `.text` à
   `0x2b1ac`/`0x2b1b0` chargeant ces chaînes ; imports `TEEC_OpenSession`,
   `TEEC_CloseSession`, `__system_property_get` ; chaînes
   `/vendor/tee/00000000-0000-0000-0000-4b45594d5354` (`KEYMST`) et
   `TEEC_OpenSession` avec références `.text` `0x2b1e8`, `0x2b224`, `0x2b260`.
   Sans `tzts_daemon=Ready` ou sans TEE fonctionnel, Keymaster 4.0 ne peut ni
   ouvrir la session `KEYMST` ni servir de clés.
3. **`keystore2`** : service critique (`/system/etc/init/keystore2.rc` :
   `class early_hal`, `critical window=0` → redémarrage vers le bootloader si
   plus de 4 crashs avant `sys.boot_completed`). Chaînes du binaire ColorOS 17 :
   `No TEE KeyMint implementation found!`, `failed to set
   keystore.module_hash.sent property`, `Terminating due to failure to set
   keystore.module_hash.sent property, blocking boot:`, `Terminating due to
   KeyMint not accepting module info, blocking boot:`.
4. **Compatibilité Keymaster 4.0** : le tour précédent
   (`reports/VERIF-BOOT-v1.md` §3.4) a vérifié dans le code AOSP 17 que
   `keystore2` accepte un HAL Keymaster 4.0 HIDL via `libkm_compat_service`
   (KeyMint V1), ignore `setAdditionalAttestationInfo` pour `versionNumber <
   400`, puis pose `keystore.module_hash.sent=true`. **Condition** : encore
   faut-il que le service Keymaster 4.0 démarre et réponde, donc que TEEGRIS
   et `tzts_daemon` fonctionnent. Sinon, `keystore2` ne peut pas terminer sa
   séquence et `keystore.module_hash.sent` reste faux.

### 3.3 Ce qui est perdu si TEEGRIS ne démarre pas

- **Keymaster 4.0 / StrongBox / keystore** : pas de clés matérielles, pas
  d'attestation, pas de clés d'applications, pas de clés de verrouillage ;
  `keystore2` ne peut pas initialiser ses appareils KeyMint et échoue.
- **Boot** : sans contournement, les deux `wait_for_prop` vendor bloquent
  avant `late-fs`/`post-fs-data`/zygote. Même avec de faux `Ready`,
  `keystore.module_hash.sent` (ligne 1666) est un second wait global non
  conditionnel et `keystore2` est critique.
- **FBE** : le fstab de ce port n'a **pas** `fileencryption=` ni
  `metadata_encryption=` (donc FBE n'est pas activée dans la configuration
  actuelle), mais `init_user0` reste appelé et vold/keystore2 ont besoin de
  clés ; `reports/VERIF-BOOT-v1.md` §3.2 notait déjà que `init_user0` et le
  montage CE/DE échouent si Keymaster/keystore2 échoue (non prouvé ici).
- **Biométrie et authentification** : empreinte/face (HAL Samsung
  `class late_start`, dépendants TEE/gatekeeper), `gatekeeperd`, verrouillage
  d'écran, `vaultkeeperd`, `proca` (Process Authenticator), `iccc`/`hdm`/
  `snap`/`ssp` et services sécurisés Samsung.
- **Autres TA TEEGRIS** : `PROCA`, `HDCP`, `SEC_FR`, `WIDEVM`, etc. ; les
  fonctions DRM/secure storage/paiement Samsung sont hors service.

### 3.4 Peut-on prouver que le boot complet est impossible sans TEE ?

**Sans aucun contournement : oui, le blocage pré-zygote est prouvé
statiquement si `Ready` n'est pas émis.** Les `wait_for_prop` sont globaux et
sans timeout ; ils empêchent `late-fs`, `post-fs-data`, `apexd`,
`keystore.module_hash.sent`, `init_user0` et `zygote-start`. Dans cette
configuration, le boot ne peut pas aller jusqu'à Android.

**Avec un faux `Ready` : non, ce n'est pas une preuve formelle d'impossibilité
à partir des seuls fichiers.** En revanche, l'affirmation « seules
l'empreinte et le chiffrement échouent » est fausse ou trop optimiste :
Keymaster 4.0/StrongBox/`keystore2` dépendent du TEE, `keystore2` est un
service critique et `keystore.module_hash.sent` est un wait global
supplémentaire. On peut donc affirmer qu'un boot complet fiable est très
improbable sans TEE et que le faux `Ready` ne fait que déplacer le blocage,
mais pas démontrer formellement qu'aucun mode dégradé ne pourrait atteindre
`sys.boot_completed` sur un appareil réel. Aucun test réel n'a été fait.

---

## 4. Un contournement limité et sûr existe-t-il ?

**Non. Aucun correctif n'est appliqué et aucune v3 n'est construite.**

| Candidat | Verdict | Raison |
|---|---|---|
| Faux `vendor.tzdaemon=Ready` / `vendor.tzts_daemon=Ready` via un `.rc` système | **NON, rejeté** | Aucune règle `allow vendor_init_30_0 vendor_tzdaemon_prop` ni `...vendor_tztsdaemon_prop` n'existe (parmi ces trois propriétés TEEGRIS, seule `vendor_teegris_prop` est autorisée, CIL 16091). Il faudrait modifier SELinux et l'init. Même si c'était permis, Keymaster helper reste bloqué sur `tzts_daemon`/TEE et `keystore.module_hash.sent` bloque ; aucun gain réel, risque de reboot keystore2 |
| Neutraliser les `wait_for_prop` ou modifier `teegris_v4.rc`/`init.exynos990.rc` | **NON, rejeté** | Ces fichiers sont dans la partition `vendor` Samsung, non reconstruite par la v2 (seul `system.img` change) ; ce ne serait pas un contournement limité, et Keymaster/keystore/FBE/empreinte restent cassés |
| Corriger un nom de propriété ou une configuration | **NON, aucun défaut** | `vendor.tzdaemon`, `vendor.tzts_daemon`, `vendor.TEEGRIS.` correspondent aux contextes et aux émetteurs ; seul `sys.tzdaemon=Ready` dans `pa_daemon_teegris.rc` est obsolète pour `proca`, mais un second trigger `vendor.tzdaemon=Ready` existe et `proca` n'est pas bloquant |
| Corriger `/proc/iccc_ready` | **NON, sans objet** | Nœud absent du noyau ; `write` ENOENT est ignoré par `do_write`/`ErrorIgnoreEnoent` et l'action continue ; aucun wait ni consommateur |
| Ajouter `tz_message_receiver` | **NON, sans gain boot** | Service de debug absent (`init.exynos990.rc:1244`) ; `start tz_msg_recv` n'est pas dans un wait ; aucun TA/TEEGRIS Ready n'en dépend |
| Activer `TZTUI`, `TZ_NWFS`, `TZ_SCMA`, `TZDEV_DEPLOY_TZAR`, `HERMES` ou reconstruire `boot.img` | **NON, injustifié** | `CONFIG_SAMSUNG_TUI=y` fournit déjà `/dev/tuihw` ; les autres options sont des extensions optionnelles non référencées par la chaîne `Ready`/Keymaster 4.0 ; aucune preuve qu'elles manquent |

Conclusion : pas de v3. La v1, la v2, `out/boot.img` et le DTBO Artisan
(`7200573f…ceea`, non présent localement, non revérifié) restent inchangés.

---

## 5. Limites, probabilité révisée et logs à fournir

### 5.1 Limites de cet audit

- **Statique uniquement** : aucun téléphone, aucun flash, aucun boot. Les
  binaires ARM64 et le noyau n'ont pas été exécutés.
- L'exécution réelle des ioctls `/dev/tzdev`, des SMC TrustZone, de
  `tzdaemon`/`tzts_daemon` sous ColorOS 17 + vendor A11, de SELinux enforcing
  (compilation `secilc` ARM64 sur l'appareil et dénis éventuels) et de
  Keymaster 4.0/`keystore2` n'est **pas prouvée**.
- Les dénis SELinux mineurs éventuels (par exemple l'écriture de logs `tztsd`
  dans `/data/vendor/tee/log`, non nécessaire au `Ready`) ne sont pas tous
  modélisés ; un déni non structurant peut apparaître dans les logs.
- `dtbo.img` Artisan n'est pas présent localement ; son hash n'a pas été
  revérifié dans ce tour.

### 5.2 Probabilité honnête révisée

**≈15–22 % (≈18 %)** de boot complet jusqu'à Android, contre ≈12–18 %
(≈15 %) au tour BPF précédent. C'est une **estimation raisonnée, pas une
mesure**. La hausse est modeste : la chaîne TEEGRIS est complète et sans arrêt
dur statiquement visible, mais l'exécution TEE/Keymaster/`keystore2`,
`keystore.module_hash.sent`, `init_user0`, les HAL AIDL ColorOS 17 absentes
du vendor Samsung, SELinux runtime, le montage APEX et le VINTF cosmétique
restent non prouvés. Voir aussi `reports/VERIF-BPF-4.19.md` pour la chaîne BPF
(estimée 85–90 % statiquement).

### 5.3 Ce que Matt doit fournir

**Prochaine étape : le test réel de la v2 (`ColorOS17-S20-v2.zip`) par Matt,
avec les logs.** Vérifier taille/SHA-256/MD5, garder le zip et les sauvegardes
sur microSD, faire `Format Data` avant le premier flash. Même en cas d'échec,
les logs sont la donnée nécessaire.

À sauvegarder avant de quitter TWRP :

- `/tmp/recovery.log` ;
- pstore ou `/proc/last_kmsg` ; `dmesg` si accessible ;
- `logcat -b all -d` si adb fonctionne ;
- propriétés : `vendor.tzdaemon`, `vendor.tzts_daemon`,
  `vendor.TEEGRIS.loaded`, `init.svc.tz_service`,
  `init.svc.tzts_service`, `init.svc.tz_msg_recv`,
  `init.svc.vendor.keymaster-4-0`,
  `init.svc.vendor.keymaster-4-0_strongbox`, `init.svc.keystore2`,
  `keystore.module_hash.sent`, `bpf.progs_loaded`, `ro.crypto.state`,
  `sys.boot_completed`, `init.svc.zygote`, `init.svc.surfaceflinger`.
- lignes utiles : `tzdaemon`, `tzts_daemon`, `TEEGRIS`, `TZDEV`, `tzdev`,
  `ACSD_DRV`, `ICCC`, `Keymaster`, `keystore2`, `module_hash`, `init_user0`,
  `NetBpfLoad`, `CRITICAL FAILURE LOADING BPF PROGRAMS`, `BPF_PROG_LOAD`,
  `verifier`, `BTF`, `libbpf`, `zygote`, `system_server`, et tout
  `avc: denied` visant `tzdaemon`, `tztsd`, `hal_keymaster_default`,
  `keystore` ou `vendor_init`.

**Fin des vérifications statiques utiles sans piste nouvelle.** Aucun
correctif `hw/` ni v3 n'est justifié par cet audit ; la suite est le test réel
de la v2 par Matt avec ces logs.

---

## 6. Commandes de contrôle (reproductibilité)

```sh
grep -nE 'TZDEV|TZLOG|TZIRS|TZTUI|TZ_NWFS|TZ_SCMA|TEEGRIS_VERSION|SAMSUNG_TUI|SOC_EXYNOS9830' \
  work/audit/kernel-embedded.config
readelf -d /tmp/vendorx/bin/tzdaemon /tmp/vendorx/bin/tzts_daemon
strings -a /tmp/vendorx/bin/tzdaemon | grep -E 'vendor.tzdaemon|Ready|/dev/tz|/data/vendor/tee'
strings -a /tmp/vendorx/bin/tzts_daemon | grep -E 'vendor.tzts_daemon|Ready|ACSD_DRV|//vendor/tee'
strings -a /tmp/vendorx/lib64/libkeymaster_helper.so | grep -E 'vendor.tzts_daemon|Ready|KEYMST|/vendor/tee'
strings -a /tmp/sysx/system/bin/keystore2 | grep -E 'module_hash|No TEE KeyMint'
grep -nE 'wait_for_prop|vendor\.tzdaemon|vendor\.tzts_daemon' \
  /tmp/vendorx/etc/init/init.exynos990.rc /tmp/vendorx/etc/init/teegris_v4.rc \
  /tmp/vendorx/etc/init/pa_daemon_teegris.rc /tmp/sysx/system/etc/init/hw/init.rc
grep -nE 'tzdaemon|tztsd|tee_file|vendor_file_type|base_typeattr_241' \
  /tmp/vendorx/etc/selinux/vendor_sepolicy.cil /tmp/sysx/system/etc/selinux/plat_sepolicy.cil | head -80
```

Empreintes de référence de ce tour (avant commit) : `docs/STATE.md` blob
`593eaee3b025b0aa8e75daeff5f6ec29a20a2d1a`,
`reports/VERIF-BPF-4.19.md` blob
`4315548f87af8d9615c9f012ceec9e0a6a9abc58` ; base distante `70aadaa5`.

