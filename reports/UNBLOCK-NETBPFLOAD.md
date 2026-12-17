# Déblocage de `netbpfload` sur ArtisanKRNL 4.19 — audit statique et v2

Date : 2026-12-17. Dépôt : `camzzz67/coloros17-s20`, branche `main`.
Portée : **statique uniquement**. Aucun téléphone n'a été utilisé, aucun zip
n'a été flashé, aucun boot n'a été tenté. Rien ici ne prouve que la v2 démarre.

## 0. Conclusion tranchée

**Oui, un contournement limité et réel de `netbpfload` est possible sur
ArtisanKRNL 4.19, et il est appliqué dans la v2.**

Le contrôle bloquant est un contrôle de version `uname().release` dans
`NetBpfLoad` : le noyau 4.19.325 est refusé avant le chargement des objets BPF
(25Q2 exige 5.4, 25Q4 exige 5.10). La v2 lance le vrai `netbpfload` signé de
l'APEX tethering à travers un petit wrapper statique
(`/system/bin/netbpfload_wrap`, étiquette `bpfloader_exec`) qui pose
`LD_PRELOAD=/system/lib64/libuname510.so` ; ce shim exporte `uname@@LIBC` et
ne remplace que `release` par `5.10.199`. L'APEX signé, AVB, la politique
SELinux, `boot.img` et `dtbo.img` ne sont **pas** modifiés.

La chaîne BPF sélectionnée pour 5.10 / API 37 sur ce noyau est cohérente
statiquement : les maps, types de programmes, types d'attachement et helpers
utilisés par les objets mainline existent dans l'UAPI Artisan 4.19 `bpf111`,
les relocations CO-RE sont absentes (`core_relo_len=0`) et le noyau accepte
`BPF_BTF_LOAD` (kinds ≤ 15). Il reste un risque réel : les cinq objets
mainline sont obligatoires et le vérificateur BPF 4.19 rétroporté, BTF/libbpf
et les délais d'exécution n'ont pas été exécutés sur le téléphone.

**Probabilité honnête de boot complet : ≈ 10–15 % (≈ 12 %).** C'est une
estimation raisonnée, pas une mesure. La chaîne de déblocage elle-même est
solide statiquement (ordre de 80–90 %), mais même si `netbpfload` charge tous
les programmes, TEEGRIS, FBE/Keymaster, les HAL AIDL ColorOS 17 absents du
vendor Samsung et les dénis SELinux à l'exécution gardent la probabilité de
boot complet basse.

La v2 est construite, vérifiée en streaming et publiée :

- Zip : `ColorOS17-S20-v2.zip`, **7,287,892,916 octets** (6.79 GiB)
- SHA-256 : `c640ba7b347f1328837ec74c30f26d377997eb8f21ff1177a1775c5843bd1def`
- MD5 : `e9223a1b14fc441c14c8004cee63d2d6`
- GoFile : <https://gofile.io/d/vTQKguxX>
- Rapport de vérification : [`reports/VERIFY-v2.md`](VERIFY-v2.md)

La v1 reste intacte : `ColorOS17-S20.zip`, 7,287,911,598 octets, SHA-256
`e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495`, MD5
`ad52dc8a633e540dd13da7a6574a806d`, GoFile <https://gofile.io/d/BjciSkyF>.

---

## 1. Point 1 — porte de version dans `NetBpfLoad` et manques BPF réels d'Artisan 4.19

### 1.1 Ce que fait vraiment le binaire ColorOS 17

- Binaire : `/apex/com.android.tethering/bin/netbpfload`, 102 400 octets,
  SHA-256 `775d705134ac47146a536d31e76af3d439d0e29d48087bc6c64d04c102c4bed6`.
- Source de référence : AOSP 17 `packages/modules/Connectivity/bpf/loader/NetBpfLoad.cpp`
  (branche `android17-release`). Le binaire ColorOS contient les chaînes
  `Android 25Q2 requires kernel 5.4.`, `Android 25Q4 requires kernel 5.10.`
  et `Android 26Q3 requires kernel 5.15.` (la source AOSP de ce dépôt porte
  `26Q4` pour le palier 5.15 ; le SDK 37.0 est 26Q2, donc ce palier n'est pas
  actif ici).
- La version noyau est lue par `uname` dans `KernelUtils.h`
  (`uncachedKernelVersion()`), puis encodée en `KVER(major, minor, sub)`.
  Pour le boot v1/v2, `release` vaut
  `4.19.325-cip119-st3-ArtisanKRNL-v5.0.0-stock+`, soit `KVER(4,19,325)`.
- Avec le SDK ColorOS 17 (`37.0`, soit 26Q2), les portes actives dans
  `main()` sont :
  - 25Q2 : `isAtLeast25Q2 && !isAtLeastKernelVersion(5,4)` → log
    `Android 25Q2 requires kernel 5.4.` et **return 6** ;
  - 25Q4 : `isAtLeast25Q4 && !isAtLeastKernelVersion(5,10)` → log
    `Android 25Q4 requires kernel 5.10.` et **return 7** ;
  - la porte 26Q4 (5.15) n'est pas active pour le SDK 37 ;
  - les portes 64 bits / utilisateur 32 bits ne s'appliquent pas :
    l'utilisateur est `arm64-v8a` uniquement (`zygote64`).
- Le bloc `if (isAtLeastV)` utilise la macro `REQUIRE(maj,min,sub)` :
  elle **ne retourne pas** ; elle met seulement `bad=true` et écrit un
  `ALOGW("Android V+ requires ...")`. Le fake 5.10.199 satisfait aussi
  `isLtsKernel()` (5.10 est dans la liste LTS) et `REQUIRE(5,10,199)`.
- Le noyau doit donc seulement répondre `release = 5.10.199` à `uname`.
  Le shim préserve `machine` (`aarch64`) et les autres champs ; le wrapper
  est un binaire AArch64 statique qui fait l'appel système brut `execve`.

### 1.2 Autres contrôles de `main()` qui précèdent le chargement BPF

Ils sont tous satisfaits par la v2 :

- `/system/etc/init/bpfloader.rc` absent, `/system/etc/init/netbpfload.rc`
  présent (le service `bpfloader` est fourni par l'APEX) ; le script rc
  contient bien le service `netbpfload_compat` patché et garde son en-tête
  `# ... #` (le parsing `fscanf("# %d %d %d %d %d #")` de 25Q2 est intact).
- APEX `com.android.resolv` non conflictuel ; type de build `user` ;
  `ro.build.version.sdk_full` = 37.0.
- Écritures `/proc/sys` :
  - `/proc/sys/kernel/unprivileged_bpf_disabled` : l'écriture peut échouer
    sur 4.19, l'échec est ignoré tant que le noyau est < 5.13 ; de plus
    `CONFIG_BPF_UNPRIV_DEFAULT_OFF` n'est pas activé.
  - `/proc/sys/net/core/bpf_jit_enable` et
    `/proc/sys/net/core/bpf_jit_kallsyms` : ces fichiers sont étiquetés
    `proc_bpf` par `genfscon proc "/sys/net/core/bpf_"` ; la politique
    autorise `bpfloader` en écriture sur `proc_bpf`. Le noyau a
    `CONFIG_BPF_JIT=y`, `CONFIG_BPF_JIT_ALWAYS_ON=y` et
    `CONFIG_BPF_JIT_DEFAULT_ON=y` ; le sysctl `bpf_jit_enable` (mode 0644,
    bornes 1..1 sous ALWAYS_ON) accepte l'écriture de `1`, et
    `bpf_jit_kallsyms` (mode 0600, `CAP_SYS_ADMIN`) accepte aussi `1` avec
    les capacités du service. Aucun retour 24/25 n'est attendu.
- Création des répertoires `/sys/fs/bpf/...` : la politique `bpfloader`
  couvre `fs_bpf_*` et le montage bpffs est fourni par init ; le service
  garde `rlimit memlock 1073741824 1073741824`.

### 1.3 Ce que fait le chargement et ce que le noyau Artisan fournit réellement

Configuration noyau Artisan (branche `bpf111`, commit
`0fc53c9a554ec990732c0cdf9cc9e434a15139dd`, version
`4.19.325-cip119-st3-ArtisanKRNL-v5.0.0-stock+`) :

- `CONFIG_BPF=y`, `CONFIG_BPF_SYSCALL=y`, `CONFIG_BPF_JIT=y`,
  `CONFIG_BPF_JIT_ALWAYS_ON=y`, `CONFIG_BPF_EVENTS=y`, `CONFIG_BPF_LSM=y`,
  `CONFIG_BPF_PRELOAD=y`, `CONFIG_CGROUP_BPF=y`, `CONFIG_NET_CLS_BPF=y`,
  `CONFIG_NET_ACT_BPF=y`, `CONFIG_PERF_EVENTS=y`, `CONFIG_TRACEPOINTS=y`,
  `CONFIG_FTRACE=y`, `CONFIG_UPROBES=y`, `CONFIG_UPROBE_EVENTS=y`,
  `CONFIG_IKCONFIG_PROC=y`, `CONFIG_KALLSYMS_ALL=y`.
- **Absents** : `CONFIG_KPROBES` n'est pas activé et
  `CONFIG_DEBUG_INFO_BTF` n'est pas activé (pas de BTF de vmlinux généré).
- UAPI BPF rétroportée : maps jusqu'à `BPF_MAP_TYPE_INODE_STORAGE` (28,
  avec `BPF_MAP_TYPE_RINGBUF` = 27), types de programmes jusqu'à
  `BPF_PROG_TYPE_SK_LOOKUP`, types d'attachement jusqu'à
  `BPF_CGROUP_INET_SOCK_RELEASE` (34), 156 helpers (`__BPF_FUNC_MAX_ID`).
- `bpf_iter` n'est pas requis par `NetBpfLoad` sur ce chemin ; le support
  `BPF_BTF_LOAD` et les kinds BTF ≤ 15 sont présents.

Audit des objets BPF chargés depuis l'APEX tethering, pour la sélection
`KVER(5,10,199)` / API 3700 :

| Objet | Chargement | Contenu sélectionné | Verdict statique |
|---|---|---|---|
| `offload.o` | chargeur interne (`useLibbpf=false`) | programmes offload | maps/helpers/types supportés |
| `test.o` | libbpf | programmes de test | supporté |
| `clatd.o` | libbpf | programmes clat | supporté |
| `dscpPolicy.o` | libbpf | 0 programme pour 5.10 (`$5_15`) | maps seules, supporté |
| `netd.o` | libbpf | 19 programmes, 35 maps (RINGBUF, SK_STORAGE, LRU_HASH, LPM_TRIE, etc.) | maps/helpers/types supportés ; aucun helper ≥ 134 |

- Tous les objets sélectionnés ont `.BTF.ext` avec `core_relo_len=0`
  (aucune relocation CO-RE vers vmlinux). Le chemin libbpf exige toutefois
  un `btf_fd >= 0` sur noyau ≥ 4.19 ; le noyau accepte `BPF_BTF_LOAD` et
  les kinds BTF utilisés (≤ 15), donc le BTF embarqué dans les objets peut
  être chargé sans `CONFIG_DEBUG_INFO_BTF`.
- `@funcs.o` n'est **pas** chargé sur 5.10 : la condition
  `isAtLeast26Q2 && isAtLeastKernelVersion(6,6,118)` est fausse.
- Les objets mainline n'ont pas de section `critical` (c'est le chargeur
  plateforme Rust qui gère `critical`) : **les cinq objets sont
  obligatoires**. `loadAllObjects()` renvoie 38 après 20 s et log
  `=== CRITICAL FAILURE LOADING BPF PROGRAMS ===` si l'un d'eux échoue.
  C'est le principal risque résiduel interne à la chaîne de déblocage.
- Chaîne de redémarrage : `netbpfload` lance ensuite
  `/apex/com.android.uprobestats/bin/uprobestatsbpfload` (étiqueté lui aussi
  `bpfloader_exec`) puis `/system/bin/bpfloader` (Rust, étiqueté
  `bpfloader_platform_exec`) avec `envp`. Les fichiers de l'APEX uprobestats
  sont marqués non critiques et leurs échecs sont loggés/ignorés. Sur un
  build `user`, le chargeur plateforme saute `bpfRingbufProg.bpf`
  (`critical` + `skip_on_user`, flags 0x101) et les fichiers de test
  (`0x100`) ; `oplus_packet_filter.o` est non critique ; `/vendor/etc/bpf`
  et `/odm/etc/bpf` sont absents. Le domaine reste `bpfloader` et
  `LD_PRELOAD` est conservé dans toute la chaîne.

**Verdict point 1** : le seul obstacle déterministe de version est bien le
`uname` de `NetBpfLoad`. Les fonctions BPF réellement nécessaires aux objets
mainline sont présentes dans le rétroportage Artisan 4.19 ; le risque restant
est l'acceptation par le vérificateur BPF 4.19 et le comportement runtime de
libbpf/BTF, qui ne peuvent pas être prouvés hors téléphone.

---

## 2. Point 2 — remplacer le bpfloader d'Android 17 dans l'APEX tethering, ou le surcharger hors APEX

### 2.1 Modifier l'APEX tethering signé : rejeté

- `/system/apex/com.google.android.tethering_compressed.apex` contient
  l'APEX `com.android.tethering` avec `/bin/netbpfload` et ses scripts
  `/etc/netbpfload.35rc` (service `bpfloader ... override`,
  `reboot_on_failure reboot,bpfloader-failed`).
- Toute modification du contenu casse le manifeste AVB et la signature
  `apex_pubkey` ; `apexd` 17 en mode enforcing vérifie les APEX préinstallés
  avec leur clé embarquée. On n'a pas la clé de signature AOSP/ColorOS pour
  re-signer un APEX modifié, et l'APEX doit rester intact dans le super.
- Remplacer `netbpfload` par un vieux chargeur (Android 11/12) ne suffit
  pas : les objets `netd.o`/`clatd.o`/`offload.o` de ColorOS 17 sont
  compilés pour l'UAPI 5.10 (RINGBUF, SK_STORAGE, helpers récents) et le
  vieux chargeur ne connaît pas ces maps/programmes. Modifier l'APEX
  casserait donc à la fois la signature et le chargement.

### 2.2 Surcharge du service hors APEX : retenue, mais sans changer le nom `bpfloader`

- L'APEX définit le service `bpfloader` avec `override` ; déclarer un autre
  service `bpfloader` dans `/system/etc/init/netbpfload.rc` entrerait en
  conflit avec cet override. La v2 laisse le service APEX inchangé et ajoute
  un service distinct **`netbpfload_compat`** avec les mêmes capacités,
  groupes, utilisateur, `file /dev/kmsg w`, `rlimit memlock`, `oneshot` et
  `reboot_on_failure reboot,bpfloader-failed`.
- Dans `/etc/init/netbpfload.rc`, `exec_start bpfloader` est remplacé par
  `exec_start netbpfload_compat`. `Service::Start()` efface `SVC_DISABLED`
  sur un démarrage explicite, donc le service marqué `disabled` démarre bien
  au trigger `load-bpf-programs`.
- Le wrapper est étiqueté `u:object_r:bpfloader_exec:s0` : la transition
  `init -> bpfloader` déjà autorisée s'applique (c'est l'étiquette des
  binaires `netbpfload` et `uprobestatsbpfload`). Le wrapper ajoute
  `LD_PRELOAD=/system/lib64/libuname510.so` (en conservant une éventuelle
  valeur existante) puis exécute le vrai
  `/apex/com.android.tethering/bin/netbpfload` par `execve`.
- Pourquoi `LD_PRELOAD` fonctionne malgré SELinux : le wrapper et
  `netbpfload` sont dans le même domaine `bpfloader` (même SID). Sur le
  noyau 4.19, la branche « même SID » de `selinux_bprm_set_creds` vérifie
  seulement `execute_no_trans` (autorisé pour `bpfloader` sur
  `bpfloader_exec` et `bpfloader_platform_exec`) et ne positionne pas
  `secureexec` ; le processus passe de root à root sans élévation de
  capacités, donc `AT_SECURE=0`. Le linker bionique honore `LD_PRELOAD`.
- Le shim `libuname510.so` est étiqueté `u:object_r:system_lib_file:s0`
  (uid 0, gid 0, mode 0644) ; la politique autorise `bpfloader` à lire/
  exécuter/mapper `system_lib_file`. Il exporte `uname@@LIBC` avec la
  version `LIBC` (index VERDEF 2, comme la libc bionique). Le wrapper est
  statique AArch64 sans `PT_INTERP` ni libc (uid 0, gid 2000, mode 0755,
  comme `/system/bin/bpfloader`).

### 2.3 Pourquoi pas une politique SELinux `allow init bpfloader (noatsecure)` ?

Cette piste a été écartée avant la v2 : elle viole un `neverallow` Android
(interdire `noatsecure` sur les transitions hors domains autorisés), même si
l'init ColorOS compile avec `-N`. La politique CIL a été restaurée
octet pour octet et `secilc` reproduit le SHA de la v1
(`69ed969e64057eb1067524e3d06f6a0845448a25013cee9cfede92f6385e6e79`).
**La v2 ne modifie pas la politique SELinux** ; le wrapper n'en a pas besoin.

---

## 3. Point 3 — neutraliser `reboot_on_failure`, forcer `bpf.progs_loaded=1` ou sauter `netbpfload`

- **Neutraliser `reboot_on_failure`** : cela supprime seulement le redémarrage
  automatique après l'échec de `bpfloader`, pas l'échec lui-même. Sans les
  programmes BPF de tethering/netd, `bpf.progs_loaded` reste à 0 ; le
  `wait_for_prop bpf.progs_loaded 1` de `/system/etc/init/netbpfload.rc`
  s'exécute avant `trigger zygote-start` dans `on late-init`. Le boot reste
  bloqué avant zygote (ou les services networking/tethering échouent).
- **Forcer `bpf.progs_loaded=1`** (via une propriété ou un rc) : cela
  contourne seulement l'attente d'init. Les cartes et programmes BPF de
  `netd`/`clatd`/`offload`/`uprobestats` ne sont pas chargés pour autant ;
  `netd`, le tethering, `clatd` et les statistiques échouent ou se dégradent,
  et la chaîne de chargement réelle n'est jamais testée. Ce n'est pas un
  déblocage réel.
- **Sauter complètement `netbpfload`** : même problème, et aucune preuve que
  les services ColorOS 17 tolèrent l'absence de ces programmes ; en plus,
  une modification de politique pour supprimer l'attente serait un
  changement SELinux lourd et non prouvé.
- **Solution retenue** : ne pas contourner le chargement réel. Le wrapper
  laisse le vrai `netbpfload` faire son travail avec une version noyau
  crédible ; `netbpfload` pose lui-même `bpf.progs_loaded=1` uniquement
  après avoir chargé les objets mainline, puis la chaîne uprobestats et le
  chargeur plateforme. `reboot_on_failure` reste actif pour diagnostiquer un
  éventuel échec de vérificateur.

---

## 4. Point 4 — autres points d'arrêt durs même si `netbpfload` passe

Ces points ne sont pas levés par la v2 ; ils restent les raisons pour
lesquelles la probabilité de boot complet reste basse.

1. **TEEGRIS / `tzdaemon`** : le vendor Samsung a des actions `on post-fs`
   qui attendent `vendor.tzdaemon Ready` et `vendor.tzts_daemon Ready`.
   Les binaires `/vendor/bin/tzdaemon`, `/vendor/bin/tzts_daemon` et
   `/vendor/tee` sont présents, mais leur démarrage réel (SELinux, VNDK 30,
   firmware TEE) n'est pas prouvé. Si `tzdaemon` ne pose pas sa propriété,
   l'action vendor `post-fs` peut rester bloquée et retarder/empêcher le
   reste du boot. Risque conditionnel majeur.
2. **FBE / Keymaster / `init_user0`** : les fstab n'ont ni `fileencryption=`
   ni `metadata_encryption=` ; le vendor fournit Keymaster 4.0 HIDL et
   `keystore2` 17 sait ignorer `setAdditionalAttestationInfo` pour KeyMint
   < V4 et poser `keystore.module_hash.sent=true`. Mais l'initialisation de
   `keystore2`, de Keymaster 4.0 et de `init_user0` / montage `/data` CE/DE
   n'a jamais été exécutée. Un échec ici bloque le démarrage.
3. **HAL AIDL ColorOS 17 absentes du vendor Samsung (API 30)** :
   `audio.core`, `composer3`, `allocator`, `camera.provider`, `sensors`,
   `keymint`, `health`/`power` ne sont pas fournies par le vendor Samsung
   (HIDL). La vérification VINTF des HAL est désactivée dans la matrice
   vide de la v1/v2, donc ce n'est pas un arrêt avant zygote, mais
   l'affichage, l'audio, la caméra, les capteurs et éventuellement le
   démarrage de `system_server`/SurfaceFlinger sont exposés à des erreurs
   runtime.
4. **VINTF cosmétique** : la v2 **n'applique pas**
   `hw/vintf/fix-vintf-check.sh`. Les erreurs `verifyBuildAtBoot` sur
   sepolicy 30.0 et vendor-ndk 30 restent donc probables, avec le logcat
   `Vendor interface is incompatible` et la boîte de dialogue non bloquante
   « There's an internal problem with your device ». Ce n'est pas un arrêt
   dur, mais c'est un défaut connu.
5. **SELinux à l'exécution** : la politique compile hors appareil (SHA v1),
   l'APEX VNDK 30 est statiquement montable (clé AOSP, AVB, manifeste), mais
   `secilc` ARM64, le chargement enforcing et les dénis runtime (dont ceux
   du wrapper, de libbpf/BPF, des HAL et de `keystore2`) ne sont pas testés.
6. **APEX / linkerconfig / services** : le montage runtime de l'APEX VNDK 30
   et des APEX ColorOS, `odsign`, `init_dev_config` (chemin vide), les
   services Samsung absents et les conflits de propriétés restent non
   prouvés. Ils sont détaillés dans `reports/VERIF-BOOT-v1.md` §3–§4.

---

## 5. Preuve statique de la chaîne de déblocage

| Élément | Valeur / preuve |
|---|---|
| Noyau | `4.19.325-cip119-st3-ArtisanKRNL-v5.0.0-stock+`, Artisan branche `bpf111`, commit `0fc53c9a554ec990732c0cdf9cc9e434a15139dd` |
| Porte `NetBpfLoad` | `uname` -> `KVER(5,10,199)=0x050a00c7` ; 25Q4 (5.10) passe, 25Q2 (5.4) passe, 26Q4 (5.15) non actif pour SDK 37 |
| `REQUIRE` | `bad=true` + log uniquement ; `isLtsKernel()` vrai pour 5.10 ; `REQUIRE(5,10,199)` satisfait |
| Shim `uname` | `libuname510.so`, 4 272 B, SHA-256 `44b1405132215a6e7ac7c380261a61abc90952e082700c6fd00546b7f699fc25` ; export `uname@@LIBC`, version `LIBC`, index VERDEF 2, SONAME `libuname510.so`, aucun `NEEDED` |
| Wrapper | `netbpfload_wrap`, 1 536 B, SHA-256 `6664dbee89137b5a957da4582aa3d0150a74c7d648fdab8760a12943962eff9e` ; AArch64 statique `ET_EXEC`, sans `PT_INTERP`/libc ; `LD_PRELOAD` puis `execve` brut (syscall 221) ; `exit_group` 94 |
| Étiquettes xattr | wrapper `u:object_r:bpfloader_exec:s0` (0:2000, 0755) ; shim `u:object_r:system_lib_file:s0` (0:0, 0644) |
| Service | `netbpfload_compat` / `/system/bin/netbpfload_wrap`, `oneshot`, `disabled`, `reboot_on_failure reboot,bpfloader-failed`, mêmes capabilities/groupes/kmsg/rlimit que le service APEX |
| Politique SELinux | inchangée ; `secilc` hôte rc 0, SHA-256 `69ed969e64057eb1067524e3d06f6a0845448a25013cee9cfede92f6385e6e79` |
| APEX tethering | inchangé (signature et AVB intacts) |
| `boot.img` / `dtbo.img` | inchangés : SHA-256 `95934d91d85ee8361b7fa3cf500c3a1e59dca95a32510e3c25704143e40e6115` / `7200573f6001679357dce0c96c23714826f84f354ef5f4cd00704db50eebceea` |

Le code et la procédure de construction sont dans `hw/netbpfload/`
(`uname510.c`, `uname510.map`, `netbpfload_wrap.c`, `wrap_start.S`,
`build.sh`, `apply.py`, `README.md`).

### 5.1 Images reconstruites pour la v2

- **`system.img`** : 906,612,736 octets, SHA-256
  `22f503327b9ab7310ee14f1196a2fcaecc5a19262bdd20758c0333a06e579538`.
  Seuls le nouveau wrapper, le shim et `netbpfload.rc` sont ajoutés/modifiés
  par rapport à la v1 ; `feature_incompat=0` (EROFS legacy), garde EROFS OK,
  `fsck.erofs` OK, écarts label/propriétaire/mode/capacités/structure/taille
  à 0 (`work/build-system-v2/result.json`).
- **`super.img`** : 9,382,658,048 octets, SHA-256
  `a14ea625a7bb181f05ddc6081eebf1a144c848f2b5730b2bbd6a50ddfe25763b`.
  13 partitions, `errors: []`, system à l'offset 1,048,576 (906,612,736 B,
  1,770,728 secteurs), mêmes marges que la v1 : 514,846,720 octets
  (490.996 MiB) sous la coupe, extents finissant à 8,867,811,328 octets.
  Les 12 autres partitions sont inchangées (SHA vérifiés).
- **`ColorOS17-S20-v2.zip`** : 13 entrées, `super.img` en deflate, `zip -9`.
  Taille **7,287,892,916 octets**, SHA-256 `c640ba7b347f1328837ec74c30f26d377997eb8f21ff1177a1775c5843bd1def`, MD5
  `e9223a1b14fc441c14c8004cee63d2d6`. Les entrées non-super sont identiques à la v1 :
  `images.sha256` (257 B, SHA-256
  `632a0a7d32b5725ab4c56d52911ccf6e9ad480d6c79542bd17c8cabdd0fee8eb`),
  `FLASH-INFO.txt` (2,585 B, SHA-256
  `06c1b106983374b7a230310e39142a255375e7a09a31fed5fdd6f2724c78e23b`,
  `VERSION=v2`), `boot.img`, `dtbo.img`, scripts et `META-INF` inchangés.

### 5.2 Vérifications de la v2

- `tools/verify/verify-zip.sh --streaming --version v2 ColorOS17-S20-v2.zip
  --report reports/VERIFY-v2.md` : **PARTIAL, exit code 3**
  (92 contrôles streaming passés). Mode streaming : les
  arbres EROFS ne sont pas inspectés fichier par fichier ; ils sont couverts
  par les contrôles de reconstruction.
- `tools/verify/test-installer.sh ColorOS17-S20-v2.zip` :
  **41 passed, 0 failed**.
- GoFile : <https://gofile.io/d/vTQKguxX> ; taille/MD5 de la réponse API comparés au
  fichier local.
- La v1 n'a pas été modifiée : `ColorOS17-S20.zip` reste 7,287,911,598
  octets, SHA-256 `e805fea2…b3b495`.

---

## 6. Limites, probabilité et ce que Matt doit fournir

### 6.1 Limites

- **Aucun téléphone, aucun flash, aucun boot exécuté.** Les preuves sont
  statiques : lecture des binaires et sources AOSP 17, `/proc/config.gz`
  Artisan, UAPI BPF, objets tethering, `secilc` hôte, `avbtool`, `fsck.erofs`
  et vérifications de hachages.
- Le vérificateur BPF du noyau 4.19 rétroporté, `BPF_BTF_LOAD`, libbpf et
  l'exécution des cinq objets mainline ne sont pas testés sur ARM64. Un seul
  objet refusé donne `return 38` et `bpfloader-failed` malgré le wrapper.
- TEEGRIS, FBE/Keymaster, `init_user0`, les HAL AIDL absentes, le montage
  runtime des APEX et SELinux enforcing restent non prouvés.
- La VINTF cosmétique n'est pas corrigée dans la v2 (voir §4.4).

### 6.2 Probabilité honnête

**≈ 10–15 % (≈ 12 %)** de boot complet jusqu'à Android, estimation
subjective. Détail : la chaîne de déblocage `uname`/SELinux/wrapper et la
compatibilité statique des objets donnent de l'ordre de 80–90 % de chances
que `netbpfload` charge ses programmes ; conditionnellement à cela, le reste
du boot (TEEGRIS, FBE/Keymaster, HAL AIDL manquantes, SELinux runtime,
VINTF/APEX) est estimé à 15–20 %. En cas d'échec, les journaux permettront
de savoir si le point d'arrêt est encore `netbpfload` (vérificateur/BTF) ou
un autre maillon.

### 6.3 Ce que Matt doit fournir après le test réel de la v2

1. **Zip et vérification** : taille en octets, SHA-256 et MD5 de
   `ColorOS17-S20-v2.zip` avant flash ; support microSD (exFAT/ext4) avec le
   zip et une copie de secours ; sauvegarde `boot`/`dtbo` par l'installateur.
2. **TWRP** : `Format Data` obligatoire avant le premier flash, puis
   `Install` > `ColorOS17-S20-v2.zip`. Sauvegarder `/tmp/recovery.log`
   avant de redémarrer, même si l'installation réussit.
3. **Après le reboot** :
   - si le téléphone ne boote pas ou redémarre : logs pstore
     (`/sys/fs/pstore/console-ramoops*`, `dmesg-ramoops*`) ou
     `/proc/last_kmsg`, et `dmesg` si adb répond ;
   - si adb répond : `adb logcat -b all -d > logcat.txt` et
     `adb shell getprop > props.txt`, `adb shell dmesg > dmesg.txt` ;
   - dans ces logs : `NetBpfLoad`, `bpfloader`, `bpf.progs_loaded`,
     `CRITICAL FAILURE LOADING BPF PROGRAMS`, `verifier`, `BTF`, `libbpf`,
     `avc: denied`, `secilc`, `vendor.tzdaemon`, `vendor.tzts_daemon`,
     `init_user0`, `keystore2`, `keymaster`, `apexd`, `zygote`,
     `system_server`, `SurfaceFlinger`, `audio`, `composer`, `camera`,
     `sensors`, `health`/`power` ;
   - valeurs de `getprop bpf.progs_loaded`, `sys.boot_completed`,
     `init.svc.zygote`, `ro.crypto.state`, et présence des nœuds
     `/sys/fs/bpf/tethering`, `/sys/fs/bpf/netd_shared/mainline_done`.
4. **Résultat** : capture d'écran ou journal de ce qui s'affiche (ou
   redémarre) et confirmation que les logs ont été copiés **avant** tout
   nouveau flash. Sans ces éléments, aucun boot ne peut être affirmé.

Ne jamais déclarer une fonction comme fonctionnelle sans l'avoir vue marcher
sur le téléphone. Flasher comporte un risque : un mauvais flash peut rendre
le téléphone inutilisable.
