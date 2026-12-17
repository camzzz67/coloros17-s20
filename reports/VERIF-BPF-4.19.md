# Vérification statique `netbpfload` / BPF sur ArtisanKRNL 4.19 — v2 `91e3490`

Date : 2026-12-17. Dépôt : `camzzz67/coloros17-s20`, branche `main`
(commit de base `91e3490734c9f6f288905bfc51ac2ee30c55cd89`, arbre
`7d6b93ddc646475544dd1e6d2801393cd020b47b`). Portée : **statique
uniquement**. Aucun téléphone n'a été utilisé, aucun zip n'a été flashé,
aucun boot n'a été tenté. **Rien dans ce rapport ne prouve que la v2 démarre.**

## 0. Conclusion

1. **Aucune v3 n'est construite ni publiée.** L'audit ne trouve aucun
   correctif limité et concret qui soit justifié : les cinq objets mainline
   sont obligatoires et statiquement compatibles avec les rétroportages BPF
   d'Artisan 4.19 ; le contrôle `uname` n'était déjà pas bloquant (le noyau
   Artisan falsifie `uname` en `5.10.200` pour `netbpfload`) ; il n'y a pas de
   second point d'arrêt dur BTF/CO-RE identifié.
2. **Le faux blocage de la v1 est corrigé** : le noyau fourni par
   `out/boot.img` a `CONFIG_FAKE_UNAME_5_10=y` et renvoie `5.10.200` pour
   `netbpfload`, `bpfloader`, `netd` et `uprobestats`. Le shim v2 (`5.10.199`)
   n'est donc pas strictement nécessaire, mais il reste statiquement
   compatible et ne bloque pas.
3. **Le vrai risque résiduel reste l'exécution** : vérificateur BPF ARM64
   4.19 rétroporté, chargement des cinq objets mainline (tous obligatoires),
   attente globale `vendor.tzdaemon Ready` / `vendor.tzts_daemon Ready`
   (TEEGRIS), puis APEX/Keymaster/`init_user0`/SELinux/HAL AIDL manquantes.
4. **Probabilité honnête révisée : ≈12–18 % (≈15 %)** de boot complet
   jusqu'à Android. C'est une estimation raisonnée, pas une mesure.
5. La v1 et la v2 publiées restent intactes :
   - v1 : `ColorOS17-S20.zip`, 7,287,911,598 octets, SHA-256
     `e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495` ;
   - v2 : `ColorOS17-S20-v2.zip`, 7,287,892,916 octets, SHA-256
     `c640ba7b347f1328837ec74c30f26d377997eb8f21ff1177a1775c5843bd1def`,
     MD5 `e9223a1b14fc441c14c8004cee63d2d6`, GoFile
     <https://gofile.io/d/vTQKguxX>, release GitHub `v2` id 486483427 ;
   - `out/boot.img`, 44,994,560 octets, SHA-256
     `95934d91d85ee8361b7fa3cf500c3a1e59dca95a32510e3c25704143e40e6115`.
   Aucun de ces fichiers n'a été modifié par cet audit.

---

## 1. Noyau, BPF, BTF et CO-RE

### 1.1 Configuration réelle extraite du boot

Preuves :

- `out/boot.img` : 44,994,560 octets, SHA-256
  `95934d91d85ee8361b7fa3cf500c3a1e59dca95a32510e3c25704143e40e6115`.
- Configuration embarquée extraite : `work/audit/kernel-embedded.config`,
  183,327 octets, SHA-256
  `5276c621b8c3cf9097d21c0d049de9d585f85ddfa42ab11e3a52ba2a2290f833`.
  Elle contient `CONFIG_IKCONFIG=y` (ligne 118) et
  `CONFIG_IKCONFIG_PROC=y` (ligne 119) ; `/proc/config.gz` est donc
  disponible dans le boot.
- Version noyau : `4.19.325-cip119-st3-ArtisanKRNL-v5.0.0-stock+`
  (ArtisanKRNL v5.0.0, branche `bpf111`, commit
  `0fc53c9a554ec990732c0cdf9cc9e434a15139dd`).

Commande de contrôle :

```sh
sha256sum out/boot.img work/audit/kernel-embedded.config
grep -nE 'CONFIG_(BPF|BPF_SYSCALL|BPF_JIT|CGROUP_BPF|DEBUG_INFO_BTF|FAKE_UNAME)' \
  work/audit/kernel-embedded.config
```

### 1.2 Prérequis BPF : oui / non / absent

| Prérequis | État | Preuve (ligne de `kernel-embedded.config` ou source) |
|---|---|---|
| Appels système BPF / maps | **OUI** | `CONFIG_BPF=y` (192), `CONFIG_BPF_SYSCALL=y` (221) |
| JIT eBPF | **OUI** | `CONFIG_BPF_JIT=y` (1335), `CONFIG_BPF_JIT_ALWAYS_ON=y` (223), `CONFIG_BPF_JIT_DEFAULT_ON=y` (225), `CONFIG_HAVE_EBPF_JIT=y` (1430) |
| Événements/BPF LSM/préchargement | **OUI** | `CONFIG_BPF_EVENTS=y` (6696), `CONFIG_BPF_LSM=y` (220), `CONFIG_BPF_PRELOAD=y` (227) |
| Cgroups et cgroup BPF | **OUI** | `CONFIG_CGROUPS=y` (139), `CONFIG_CGROUP_BPF=y` (161) |
| `BPF_PROG_TYPE_SCHED_CLS` / TC | **OUI** | `CONFIG_NET_CLS_ACT=y` (1295), `CONFIG_NET_CLS_BPF=y` (1284), `CONFIG_NET_SCH_INGRESS=y` (1268) |
| `BPF_PROG_TYPE_SCHED_ACT` | **OUI** | `CONFIG_NET_ACT_BPF=y` (1308) |
| Autres types utilisés (`SOCKET_FILTER`, `CGROUP_SKB`, `CGROUP_SOCK`, `CGROUP_SOCK_ADDR`, `CGROUP_SOCKOPT`) | **OUI** | UAPI/backport Artisan `work/audit/kernel-bpf/art_bpf_types.h` ; `BPF_CGROUP_GETSOCKOPT`/`BPF_CGROUP_SETSOCKOPT` dans `bpf_uapi.h:226-227` |
| Netns | **OUI** | `CONFIG_NET_NS=y` (168) ; INET/IPV6 (917/977), `CONFIG_SOCK_CGROUP_DATA=y` (163) |
| Perf/tracing | **OUI** | `CONFIG_PERF_EVENTS=y` (239), `CONFIG_TRACEPOINTS=y` (254), `CONFIG_FTRACE=y` (6680), `CONFIG_UPROBES=y` (648), `CONFIG_UPROBE_EVENTS=y` (6695) |
| Kallsyms | **OUI** | `CONFIG_KALLSYMS_ALL=y` (218) |
| `CONFIG_DEBUG_INFO_BTF` (BTF de vmlinux) | **NON / absent** | `# CONFIG_DEBUG_INFO_BTF is not set` (6551) — voir §1.3 : **pas bloquant** |
| BTF des objets (`BPF_BTF_LOAD`) | **OUI** | `CONFIG_BPF_SYSCALL=y` ; `kernel/bpf/btf.c` est compilé sous `CONFIG_BPF_SYSCALL` (`kernel_bpf_Makefile`), commande `BPF_BTF_LOAD` dans `kernel_bpf_syscall.c:3829-3844,4475-4480` ; kinds BTF ≤ `DATASEC` (15) dans `bpf_uapi.h:59-76` et `kernel_bpf_btf.c:3736-3749` |
| CO-RE (`core_relo`) | **ABSENT** | `core_relo_len=0` pour les 4 objets avec `.BTF.ext` (voir §1.4) ; aucun besoin de BTF vmlinux |
| `CONFIG_KPROBES` | **NON / absent** | `# CONFIG_KPROBES is not set` (646) — aucun programme kprobe sélectionné |
| `CONFIG_XDP_SOCKETS` | **NON / absent** | `# CONFIG_XDP_SOCKETS is not set` (916) — aucune XSKMAP / programme XDP sélectionné |
| `CONFIG_BPF_STREAM_PARSER` | **NON / absent** | `# CONFIG_BPF_STREAM_PARSER is not set` (1336) — aucun SOCKMAP/SOCKHASH/SK_SKB/SK_MSG sélectionné |
| `CONFIG_USER_NS` | **NON / absent** | `# CONFIG_USER_NS is not set` (166) — non requis |
| `CONFIG_BPF_UNPRIV_DEFAULT_OFF` | **NON / absent** | `# CONFIG_BPF_UNPRIV_DEFAULT_OFF is not set` (224) ; `netbpfload` est root |
| SELinux | **OUI** | `CONFIG_SECURITY_SELINUX=y` (6191) ; v2 garde la politique inchangée |
| `bpffs` | **OUI** | `init.rc:837` : `mount bpf bpf /sys/fs/bpf nodev noexec nosuid` ; `netbpfload` crée `/sys/fs/bpf/tethering`, `netd_shared`, etc. |
| `FAKE_UNAME_5_10` | **OUI** | `CONFIG_FAKE_UNAME_5_10=y` (16) — voir §2.1 |

### 1.3 `CONFIG_DEBUG_INFO_BTF` absent : second point d'arrêt dur ?

**Non, pas pour ces objets.** Il faut distinguer deux choses :

1. **BTF de vmlinux** : `CONFIG_DEBUG_INFO_BTF` génère `/sys/kernel/btf/vmlinux`
   et `sysfs_btf.o` (Makefile : `obj-$(CONFIG_DEBUG_INFO_BTF) += sysfs_btf.o`).
   Il est absent ici. Ce BTF sert aux relocations CO-RE, aux ksyms typés,
   aux programmes LSM/STRUCT_OPS/TRACING et aux maps `struct_ops`.
2. **BTF des objets BPF** : `kernel/bpf/btf.c` est compilé par
   `obj-$(CONFIG_BPF_SYSCALL) += ... btf.o` ; `BPF_BTF_LOAD` existe dans le
   noyau 4.19 Artisan (`kernel_bpf_syscall.c:3829-3844,4475-4480`) et le
   vérificateur BTF accepte les kinds `FUNC`, `FUNC_PROTO`, `VAR`, `DATASEC`
   (`kernel_bpf_btf.c:3736-3749` ; `btf_var_check_meta` accepte
   `STATIC`/`GLOBAL_ALLOCATED`, `btf_func_check_meta` accepte `vlen <= 1`).

Côté libbpf (`work/audit/libbpf-src/aosp_libbpf.c`) :

- `obj_needs_vmlinux_btf()` (`aosp_libbpf.c:3391-3425`) renvoie vrai
  uniquement si `core_relo_info.len > 0`, s'il y a des externs typés, un
  programme LSM/STRUCT_OPS/TRACING ou une map `struct_ops`. **Aucun de ces
  cas n'est présent dans les cinq objets** : `core_relo_len=0`, aucun extern
  typé, types de programmes uniquement `SCHED_CLS`, `SCHED_ACT`,
  `SOCKET_FILTER`, `CGROUP_SKB`, `CGROUP_SOCK`, `CGROUP_SOCK_ADDR`,
  `CGROUP_SOCKOPT`.
- Le probe libbpf `probe_kern_btf` (`aosp_features.c`) charge un BTF minimal
  par **`BPF_BTF_LOAD`**, pas par `/sys/kernel/btf/vmlinux`. Le kernel 4.19
  Artisan possède cette commande, donc `kernel_supports(FEAT_BTF)` et le
  chargement du BTF d'objet doivent réussir statiquement.
- `NetBpfLoad` exige `bpf_object__btf_fd(obj) >= 0` sur noyau ≥ 4.19
  (`NetBpfLoad.cpp:1278`) ; c'est cohérent avec le BTF d'objet chargé, pas
  avec un BTF vmlinux.

**Verdict BTF/CO-RE** : pas de second point d'arrêt dur identifié. Les
programmes n'ont aucune relocation CO-RE et le BTF embarqué peut être chargé
dans le noyau. Il reste le risque d'acceptation par le vérificateur BPF/BTF
ARM64 réel, non exécuté.

### 1.4 Audit des cinq objets mainline (sélection 5.10 / API 3700)

Objets extraits de l'APEX tethering dans `work/audit/tether/mainline/`
(lecture seule) :

| Objet | SHA-256 | Sélection à `KVER(5,10,200)` / API 3700 | Verdict statique |
|---|---|---|---|
| `offload.o` | `b031221280d9420e2a5283d32e53f401b5aa5756d40f0f8c4826e5ea4838533b` | 8 programmes `SCHED_CLS`, 9 maps (ARRAY, HASH, DEVMAP_HASH) | types/maps/helpers présents ; chargé par le chargeur interne (`libbpf=false`) |
| `test.o` | `0985e51706df066b83e6a56bc5545896853605e1437ac5d7f76c144e3c0d01d4` | 0 programme, 5 maps (HASH, ARRAY) | maps seules ; chargé pour `kernel_stats_map`/tests |
| `clatd.o` | `19619ddf452f4c1bb1bfb6374516a347d9b7dff3a7a8550e0174d1facb8d17eb` | 3 programmes `SCHED_CLS`, 2 maps HASH | `skb_change_proto`/`skb_adjust_room` présents |
| `dscpPolicy.o` | `418b9b09c96ed964bc408bff5df8f31e9fd5057d7f2bb56c3704c62c2ebdadec` | 0 programme (section `$5_15` non sélectionnée), 3 maps (PERCPU_ARRAY, ARRAY) | maps seules |
| `netd.o` | `4418d9cca4dca5ca4ea8cfc2a61cee247946e6fa0d0ec111ed6b10954a9a2e5a` | 19 programmes (`CGROUP_SKB`, `SOCKET_FILTER`, `SCHED_ACT`, `CGROUP_SOCK`, `CGROUP_SOCK_ADDR`, `CGROUP_SOCKOPT`), 35 maps | RINGBUF, SK_STORAGE, LRU_HASH, LPM_TRIE, DEVMAP_HASH, flags `BPF_F_MMAPABLE`/`BPF_F_NO_PREALLOC` présents |

Points vérifiés :

- **Maps réellement sélectionnées** : ARRAY, HASH, PERCPU_ARRAY,
  DEVMAP_HASH, LPM_TRIE, LRU_HASH, SK_STORAGE, RINGBUF. Elles sont toutes
  implémentées dans les sources Artisan 4.19 :
  `kernel_bpf_arraymap.c` (dont `BPF_F_MMAPABLE`, lignes 18, 124, 404, 491),
  `kernel_bpf_hashtab.c`, `kernel_bpf_devmap.c` (`dev_map_hash_ops`, lignes
  41, 133, 769), `kernel_bpf_ringbuf.c` (`ringbuf_map_ops`),
  `net_core_bpf_sk_storage.c` (`sk_storage_map_ops`), `lpm_trie.c`.
  `BPF_MAP_TYPE_RINGBUF`, `SK_STORAGE`, `DEVMAP_HASH` et `BPF_F_MMAPABLE`
  sont des rétroportages explicites d'Artisan (`bpf111`), pas des fonctions
  absentes du 4.19 de base.
- **Flags de maps** : `blocked_ports_map` (ARRAY) a `flags=0x400`
  (`BPF_F_MMAPABLE`) ; `uid_permission_chunk_map`, LPM_TRIE et SK_STORAGE
  ont `0x1` (`BPF_F_NO_PREALLOC`) ; aucun flag inconnu hors de
  `bpf_uapi.h:434` et des handlers Artisan.
- **Types de programmes et attachements** : les types utilisés figurent
  dans `art_bpf_types.h` ; les attachements cgroup utilisés
  (`BPF_CGROUP_INET_INGRESS/EGRESS`, `INET_SOCK_CREATE/RELEASE`,
  `INET4/6_BIND`, `GETSOCKOPT`, `SETSOCKOPT`) sont dans `bpf_uapi.h:205-239`.
- **Helpers** : les 27 noms distincts utilisés par les programmes
  sélectionnés ont tous été retrouvés dans les sources noyau Artisan
  (`work/audit/kernel-bpf/`, `work/audit/kernel-extra/`), avec prototype
  non-GPL pour les helpers sélectionnés. En particulier
  `bpf_skb_change_proto_proto` est défini dans
  `net_core_filter.c:3412-3419` avec `.gpl_only = false`. Les helpers
  ringbuf (`ringbuf_reserve`, `ringbuf_submit`, `ringbuf_discard`),
  `sk_storage_get`, `sk_lookup_tcp/udp`, `sk_release`, `sk_fullsock`,
  `get_netns_cookie`, `skb_load_bytes_relative`, `l3/l4_csum_replace`,
  `ringbuf_*`, etc. sont présents.
- **Aucun helper ≥ 134** n'est utilisé ; les seuls helpers dont le prototype
  est GPL-only dans la source (tracing/event_output/fib/tcp syncookie) ne
  sont pas sélectionnés.
- **`@funcs.o`** : non chargé. `NetBpfLoad.cpp:1352-1354` calcule
  `funcs = isAtLeast26Q2 && isAtLeastKernelVersion(6, 6, 118)`. Ici
  `sdk_full=37.0` donc `isAtLeast26Q2=true`, mais `kernelVer` vaut
  `5.10.199` (shim) ou `5.10.200` (fake noyau), donc `< 6.6.118` :
  `dscpPolicy@funcs.o` et `netd@funcs.o` ne sont pas chargés.
- **Les cinq objets sont obligatoires** : `loadAllObjects()`
  (`NetBpfLoad.cpp:1351-1366`) charge `offload.o`, `test.o`, `clatd.o`,
  `dscpPolicy.o`, `netd.o` ; le moindre échec renvoie `false`, le `main`
  loggue `=== CRITICAL FAILURE LOADING BPF PROGRAMS ===`, dort 20 s et
  retourne 38 (`NetBpfLoad.cpp:1834-1842`). Aucun de ces objets n'est marqué
  `optional`/`critical` dans le chargeur mainline.

### 1.5 Validation de `.BTF` et `.BTF.ext`

Le parseur initial du round lisait mal les en-têtes de sections
`struct btf_ext_info_sec { __u32 sec_name_off; __u32 num_info; }` avant
chaque liste d'enregistrements. Après correction (lecture de chaque section
ELF, `rec_size`, `sec_name_off`, `num_info`, puis des enregistrements), les
quatre objets avec `.BTF.ext` passent sans erreur :

| Objet | `.BTF` types | Sections `func_info` | Records `func_info` | Records `line_info` | `core_relo_len` | Erreurs |
|---|---:|---:|---:|---:|---:|---:|
| `offload.o` | 263 | 34 | 34 | 5 765 | 0 | 0 |
| `clatd.o` | 100 | 5 | 5 | 388 | 0 | 0 |
| `dscpPolicy.o` | 93 | 1 | 1 | 205 | 0 | 0 |
| `netd.o` | 509 | 49 | 49 | 6 010 | 0 | 0 |
| `test.o` | 85 | — (pas de `.BTF.ext`) | — | — | — | — |

Contrôles complémentaires sur `.BTF` :

- `func_info` : `rec_size=8`, une section par programme, `insn_off=0`,
  `type_id` pointe vers un `BTF_KIND_FUNC` valide ; les noms BTF des
  fonctions sont les noms C sanitizés (par exemple
  `schedcls_tether_downstream6_ether_5_4`) et non les noms de section avec
  `/` et `$`, ce qui est normal.
- `line_info` : `rec_size=16`, `insn_off` est un offset en **octets**
  (0, 8, 16…, donc < taille de section × 8) ; les offsets de chaînes
  `file_name_off` et `line_off` sont dans la table `.BTF` valide.
- Tous les `VAR` ont `linkage=1` (`BTF_VAR_GLOBAL_ALLOCATED`), tous les
  `FUNC` ont `vlen=1` (`BTF_FUNC_GLOBAL`) ; le noyau 4.19 Artisan accepte
  ces deux valeurs (`btf_var_check_meta` lignes 3427-3432,
  `btf_func_check_meta` lignes 3361-3370).
- `sanitizeBtf()` de `NetBpfLoad` est **sauté** parce que `uname` annonce
  ≥ 5.10, mais le noyau 4.19 rétroporté supporte déjà `FUNC`/`FUNC_PROTO`/
  `VAR`/`DATASEC` ; le retry EINVAL de `loadBtf` (`NetBpfLoad.cpp:588-604`)
  efface en plus les bits de linkage `FUNC` si nécessaire. Ce n'est donc pas
  un blocage.

**Verdict point 1** : tous les prérequis BPF nécessaires aux cinq objets
sont présents ou rétroportés ; `CONFIG_DEBUG_INFO_BTF` absent n'est pas un
second arrêt dur ; aucune relocation CO-RE ; les cinq objets restent
obligatoires et leur acceptation par le vérificateur ARM64/libbpf réel
n'est pas prouvée.

---

## 2. Leurre `uname`, `LD_PRELOAD` et autres contrôles de `netbpfload`

### 2.1 Source réelle de la version : `uname()`, et le noyau ment déjà

- Binaire réel : `/apex/com.android.tethering/bin/netbpfload` (copie
  extraite `/tmp/tetherfs/bin/netbpfload`), 102 400 octets, SHA-256
  `775d705134ac47146a536d31e76af3d439d0e29d48087bc6c64d04c102c4bed6`.
- `file` : `ELF 64-bit LSB pie executable, ARM aarch64, dynamically linked,
  interpreter /system/bin/linker64`.
- `readelf -d` : `NEEDED` `libbase.so`, `liblog.so`, `libbpf.so`,
  `libc++.so`, `libc.so`, `libm.so`, `libdl.so` ; `FLAGS_1: NOW PIE`.
- `readelf -Ws` : `uname@LIBC (2)`.
- `work/audit/aosp17/KernelUtils.h:27-41` : seule source de version,
  `uname(&buf)` puis `sscanf(buf.release, "%u.%u.%u", ...)` ; aucun
  `/proc/version`. La chaîne `/proc/version` est absente du binaire
  (`grep -a -c '/proc/version'` = 0). Aucun `/proc/self/status` ni contrôle
  de module noyau n'est fait dans `NetBpfLoad` ; les seuls chemins `/proc/`
  sont `/proc/self/exe` (contrôle same-device des ELF), `/proc/mounts`
  (version APEX) et `/proc/sys/...` (écritures sysctl).
- **Découverte majeure** : `CONFIG_FAKE_UNAME_5_10=y` (ligne 16 de la
  config) et `work/audit/kernel__sys.c:1262-1292` :

```c
if (!strncmp(current->comm, "bpfloader", 9) ||
    !strncmp(current->comm, "netbpfload", 10) ||
    !strncmp(current->comm, "netd", 4) ||
    !strncmp(current->comm, "uprobestats", 11)) {
#if defined(CONFIG_FAKE_UNAME_5_10)
        strcpy(tmp.release, "5.10.200");
```

Donc, **même sans le wrapper v2**, `netbpfload` voit déjà
`release=5.10.200` par `uname()`. Le shim v2 remplace seulement
`release` par `5.10.199`.

### 2.2 Pourquoi `LD_PRELOAD` v2 fonctionne statiquement (et pourquoi il est redondant)

- `hw/netbpfload/netbpfload_wrap.c` est un binaire statique AArch64 sans
  libc ; il copie `envp`, supprime un éventuel `LD_PRELOAD=` puis ajoute
  `LD_PRELOAD=/system/lib64/libuname510.so` et fait `execve` brut
  (syscall 221) de `/apex/com.android.tethering/bin/netbpfload`.
- Le wrapper est étiqueté `u:object_r:bpfloader_exec:s0` et lancé par
  `init` via le service `netbpfload_compat` (`hw/netbpfload/apply.py`,
  `work/build-system-v2/xattrs.log`) ; la transition `init -> bpfloader`
  existe déjà. Wrapper et `netbpfload` sont dans le même domaine
  (`bpfloader`), donc pas de transition SELinux supplémentaire ; le noyau
  4.19 ne met pas `AT_SECURE` dans la branche même SID de
  `selinux_bprm_set_creds`, le binaire n'est ni setuid/setgid ni soumis à
  `no_new_privs`, et l'identité reste root. Le linker bionique charge donc
  `libuname510.so`, qui exporte `uname@@LIBC` (index VERDEF 2) et ne
  remplace que `release` par `5.10.199` (`hw/netbpfload/uname510.c`,
  `uname510.map`). Détails et SHA des binaires : `reports/UNBLOCK-NETBPFLOAD.md`
  §2.2 et §5 ; `work/build-system-v2/result.json` confirme le rebuild v2
  sans écart.
- **Conclusion honnête** : le contournement v2 est cohérent statiquement,
  mais le noyau Artisan falsifiait déjà `uname` en `5.10.200`. La v1
  n'était donc pas arrêtée par ce contrôle ; le shim v2 est redondant et
  n'apporte pas de gain de boot démontré. Il n'est pas nuisible sur le
  papier (même domaine, même root, `LD_PRELOAD` honoré).

### 2.3 Portes de version et autres contrôles de `NetBpfLoad`

Avec ColorOS 17 (`ro.build.version.sdk_full=37.0`, `ro.build.version.codename=REL`),
`api_level_full=3700` = **26Q2** (`work/audit/aosp17/BpfUtils.h:150-161` :
`isAtLeast25Q2` = 3600, `isAtLeast25Q4` = 3610, `isAtLeast26Q2` = 3700,
`isAtLeast26Q3` = 3702, `isAtLeast26Q4` = 3710). Le binaire ColorOS
contient la chaîne `Android 26Q3 requires kernel 5.15.` alors que la source
AOSP du dépôt porte `26Q4` ; dans les deux cas le palier 5.15 n'est pas
actif à 3700 (`3700 < 3702` et `< 3710`).

- Portes 25Q2 (`retour 6` si < 5.4) et 25Q4 (`retour 7` si < 5.10) :
  **passent** avec `5.10.199` (shim) comme avec `5.10.200` (fake noyau).
- `REQUIRE(5,10,199)` : la macro ne retourne pas, elle pose seulement
  `bad=true` et loggue `ALOGW`; `5.10.199` et `5.10.200` satisfont le
  seuil et `isLtsKernel()` (5.10 est LTS).
- Autres contrôles de `doLoad()` (`NetBpfLoad.cpp:1510-1830`) :
  - racine (`runningAsRoot = !getuid()`) : oui, service root v2 ;
  - `has_platform_bpfloader_rc` / `has_platform_netbpfload_rc` : seul
    `/system/etc/init/netbpfload.rc` présent (l'en-tête
    `# 2026 2 37 0 0 #` est intact dans le fichier patché v2) ;
  - APEX `com.android.resolv` non conflictuel ; APEX tethering monté ;
  - type de build `user` (un des trois types requis) ;
  - écritures `/proc/sys/kernel/unprivileged_bpf_disabled` (échec toléré
    si noyau < 5.13 ; `CONFIG_BPF_UNPRIV_DEFAULT_OFF` non activé),
    `/proc/sys/net/core/bpf_jit_enable` et `bpf_jit_kallsyms` : le noyau
    a `BPF_JIT_ALWAYS_ON=y` et n'accepte que `1` dans `bpf_jit_enable`
    (`sysctl_net_core.c:374-387`), `bpf_jit_kallsyms` exige
    `CAP_SYS_ADMIN` (CAP_SYS_ADMIN est dans les capacités du service v2) ;
  - création de `/sys/fs/bpf/{tethering,netd_shared,netd_readonly,net_shared,net_private,loader}` ;
  - `bpfGetNextProgId(0)` et `bpfGetNextMapId(0)` doivent renvoyer `0`
    avec `errno=ENOENT` (aucun programme/map BPF préexistant) ; les
    commandes `BPF_PROG_GET_NEXT_ID`/`BPF_MAP_GET_NEXT_ID` existent dans
    `kernel_bpf_syscall.c:4451-4455` ;
  - chargement des 5 objets, écriture de `kernel_stats_map` (erreurs 39/40),
    création de `/sys/fs/bpf/netd_shared/mainline_done` (erreur 41), puis
    `execve` de `/apex/com.android.uprobestats/bin/uprobestatsbpfload` puis
    `/system/bin/bpfloader` avec `envp` ;
  - le chargeur plateforme appelle finalement `/apex/com.android.tethering/bin/netbpfload done`
    qui pose `bpf.progs_loaded=1` (`NetBpfLoad.cpp:1862-1867`).
- Aucun contrôle de version ne porte sur `/proc/version`, `/proc/self/status`
  ou la présence de modules noyau. Le seul autre contrôle de fichiers est
  `ElfObject` qui vérifie que le `.o` est sur le même device que
  `/proc/self/exe` (même montage APEX), ce qui est le cas.

**Verdict point 2** : le contrôle de version `uname` est déjà satisfait par
le noyau (`5.10.200`), et le shim v2 (`5.10.199`) satisfait aussi les
portes ; il n'y a pas de contrôle caché `/proc/version` ni de prérequis
module. Le risque restant n'est pas le leurre `uname` mais l'exécution
réelle du chargement BPF et des services suivants.

---

## 3. Autres attentes d'init avant zygote

### 3.1 `wait_for_prop` est **global et sans timeout**

- `work/audit`/AOSP init : `do_wait_for_prop` (`/tmp/init_builtins.cpp:1102-1117`)
  appelle `start_waiting_for_property(name, value)`.
- `PropWaiterState::StartWaiting` (`/tmp/init_init.cpp:174-237`) crée un
  `Timer` seulement pour mesurer la durée ; **il n'y a pas de délai
  d'expiration**. Si la propriété n'a pas la valeur attendue,
  `waiting_for_prop_` reste non nul jusqu'à ce qu'un changement de
  propriété corresponde (`CheckAndResetWait`).
- La boucle principale d'init (`/tmp/init_init.cpp:1304-1309`) :

```cpp
if (!(prop_waiter_state.MightBeWaiting() || Service::is_exec_service_running())) {
    am.ExecuteOneCommand();
```

Tant qu'une attente est en cours, **init n'exécute plus aucune commande de
la file d'actions** (pas seulement l'action courante). Une propriété qui
n'arrive jamais bloque donc tous les triggers suivants.
- Ordre des triggers dans `init.rc:1070-1096` : `post-fs` → `late-fs` →
  `post-fs-data` → `load-bpf-programs` → `zygote-start`. Une attente non
  résolue dans `vendor on post-fs` (TEEGRIS) gèle donc `late-fs`,
  `post-fs-data`, `load-bpf-programs` et `zygote-start`.

### 3.2 Inventaire des attentes avant zygote

| Propriété / commande | Action / fichier | Émetteur | Chance raisonnable avec Artisan + vendor Samsung A11 |
|---|---|---|---|
| `vendor.tzdaemon Ready` | `on post-fs` ; `teegris_v4.rc:7` et `init.exynos990.rc:386` | `tz_service` (`/vendor/bin/tzdaemon`) | **Conditionnelle majeure** : binaire/librairies/firmware `/vendor/tee` présents, config noyau `TEEGRIS_VERSION=4`, `TZDEV=y`, `TZLOG=y`, `TZDEV_BOOST=y`, `TZIRS=y`, `SAMSUNG_TUI=y`, propriétés SELinux vendor présentes. Mais démarrage réel TEEGRIS sous noyau Artisan + SELinux 17 non exécuté ; si échec, attente globale → blocage avant `late-fs`. |
| `vendor.tzts_daemon Ready` | même action (`teegris_v4.rc:11`, `init.exynos990.rc:390`) | `tzts_service` (`/vendor/bin/tzts_daemon`) | Même condition ; n'est atteint que si `vendor.tzdaemon Ready` est déjà arrivé. |
| `hwservicemanager.ready true` | `vendor on late-fs` ; `init.exynos990.rc:956` | `hwservicemanager` démarré `on init` (`init.rc:1014`) | **Probable OK** si la file init n'est pas bloquée avant ; dépend SELinux/VNDK/start de `hwservicemanager` (non exécuté). |
| `ro.casefolding.adjusted 1` | `post-fs-data` ; `init.rc:1602` | `casefolding_remover` (`/system/bin/casefolding_remover`, `casefolding_remover.rc`) | **Probable OK** : binaire et service présents ; dépend de `/data/media` et de l'exécution du service (non exécuté). |
| `apexd.status activated` | `post-fs-data` ; `init.rc:1663` | `apexd` 17 | **Probable OK conditionné au montage APEX** : APEX VNDK 30 vérifié statiquement (signature/clé/AVB/manifeste, `reports/VERIF-BOOT-v1.md` §2), mais montage runtime ARM64 non testé. |
| `keystore.module_hash.sent true` | `post-fs-data` ; `init.rc:1666` | `keystore2` + Keymaster 4.0 HIDL | **Probable OK mais conditionnel** : Keymaster 4.0 HIDL/strongbox et `keystore2` présents, skip KeyMint < V4 prévu par le code 17 (`reports/VERIF-BOOT-v1.md` §3.4) ; dépend du démarrage effectif du service vendor Keymaster et de SELinux. |
| `odsign.key.done 1` | `post-fs-data` ; `init.rc:1707` | `odsign` | **Improbable bloquant** : le `scope_guard` d'`odsign` pose `odsign.key.done=1` et `odsign.verification.done=1` même en erreur, sauf blocage/hang de keystore. |
| `odsign.verification.done 1` | `on zygote-start` ; `init.rc:1862` | même `odsign` | **Improbable bloquant** pour la même raison ; cette attente précède `start zygote`. |
| `init_user0` (`vdc --wait cryptfs init_user0`) | `post-fs-data` ; `init.rc:1678-1690` ; `installkey /data` | `vold`/`vdc` + Keymaster | **Conditionnel** : `vold` démarré `on early-fs`, fstab sans `fileencryption=`/`metadata_encryption=` (pas de FBE configurée) ; dépend tout de même de Keymaster/keystore2 et de `/data` ; non exécuté. |
| `bpf.progs_loaded 1` | `on load-bpf-programs` ; `netbpfload.rc:51` | `netbpfload` → `uprobestatsbpfload` → `bpfloader` → `netbpfload done` | **Conditionnel** : c'est l'objet du présent audit ; dépend du chargement effectif des 5 objets et du chargeur plateforme. |
| `kcmdline.loaded 1` | `on property:kcmdline.binder=*` ; `kcmdlinectrl.rc:21` | `kcmdlinectrl` | **Hors chemin** si la propriété `kcmdline.binder` n'existe pas (ce n'est pas le cas sur Samsung). |
| `arm64.memtag.bootctl_loaded 1` | `on mtectrl_update && ro.arm64.memtag.bootctl_supported=1` ; `mtectrl.rc:25` | `mtectrl` | **Hors chemin** sans support MTE sur Exynos 990. |

Conclusion point 3 : **TEEGRIS est le seul wait qui peut bloquer le boot
avant même le chargement BPF** si `tzdaemon`/`tzts_daemon` ne démarrent pas ;
la config noyau et les binaires/vendor sont réunis, mais rien ne le prouve
sans téléphone. S'il passe, les waits `apexd`/`keystore2`/`odsign` sont
probables mais non garantis, et `bpf.progs_loaded` reste le suivant. Aucun
de ces waits n'a de timeout dans init 17.

---

## 4. Décision : pas de v3

Aucun correctif limité et concret n'est identifié :

- Le contrôle `uname` n'était pas un obstacle réel : le noyau falsifie déjà
  `5.10.200` ; le shim v2 est redondant mais compatible.
- Les cinq objets mainline sont **tous obligatoires** ; les retirer ou forcer
  `bpf.progs_loaded` ne charge pas les maps/programmes et casserait netd /
  tethering / clatd. Il n'y a pas d'objet « impossible sur 4.19 » à retirer.
- `CONFIG_DEBUG_INFO_BTF` absent n'est pas bloquant : `BPF_BTF_LOAD` et les
  kinds BTF utilisés sont dans le noyau Artisan, il n'y a aucune relocation
  CO-RE, et libbpf n'exige pas de BTF vmlinux ici.
- Les maps, flags, types de programmes, attachements et helpers sélectionnés
  sont présents dans les rétroportages Artisan 4.19.
- Les risques restants (vérificateur BPF ARM64 réel, ordre d'exécution
  libbpf/BTF, TEEGRIS, APEX/keystore2/`init_user0`, SELinux enforcing,
  HAL AIDL absentes) ne peuvent pas être corrigés par un petit patch
  statique identifié dans `hw/` ; les modifier sans téléphone serait
  spéculatif.

**Aucune v3 n'est construite, publiée ou poussée.** Seuls ce rapport et
`docs/STATE.md` sont ajoutés/mis à jour via l'API GitHub sur `main` (parent
`91e3490`, arbre de base `7d6b93ddc646475544dd1e6d2801393cd020b47b`),
avec vérification octet pour octet des deux blobs distants. Les fichiers
locaux non liés (v2, docs, etc.) ne sont pas commités par cet audit ; la v1
et la v2 restent intactes.

---

## 5. Probabilité honnête révisée

**≈12–18 % (≈15 %)** de boot complet jusqu'à Android. Estimation subjective,
pas une mesure.

Décomposition :

- **Chaîne BPF (`netbpfload` → `uprobestatsbpfload` → `bpfloader` →
  `bpf.progs_loaded=1`)** : environ **85–90 %** statiquement. Le contrôle
  de version est maintenant certain (fake noyau 5.10.200 et shim 5.10.199) ;
  les maps/types/helpers/BTF/CO-RE sont cohérents ; les cinq objets restent
  obligatoires et le vérificateur BPF 4.19 ARM64, libbpf/BTF et les
  permissions SELinux runtime ne sont pas exécutés.
- **Reste du boot après BPF** : environ **15–20 %** (TEEGRIS et wait global,
  APEX/keystore2/`init_user0`, SELinux enforcing, HAL AIDL ColorOS 17
  absentes du vendor Samsung, VINTF cosmétique, montage runtime APEX).
  Conditionnellement aux deux, le produit donne ≈13–18 %, arrondi à
  **≈12–18 % (≈15 %)**.

La révision est **modeste à la hausse** par rapport à 10–15 % (≈12 %) :
l'audit retire une incertitude sur `uname` et écarte un faux second arrêt
BTF/CO-RE, mais TEEGRIS (désormais confirmé comme wait global sans timeout)
et l'exécution réelle du vérificateur BPF gardent la probabilité basse.
**Aucun boot n'est affirmé.**

---

## 6. Ce que Matt doit fournir après le test réel de la v2

La v2 publiée reste le seul zip à tester (aucune v3) :
`ColorOS17-S20-v2.zip`, 7,287,892,916 octets, SHA-256
`c640ba7b347f1328837ec74c30f26d377997eb8f21ff1177a1775c5843bd1def`,
MD5 `e9223a1b14fc441c14c8004cee63d2d6`, GoFile
<https://gofile.io/d/vTQKguxX>.

1. Vérifier taille/SHA-256/MD5 du zip avant flash ; garder le zip et une
   sauvegarde sur microSD ; `Format Data` obligatoire avant le premier flash.
2. Sauvegarder `/tmp/recovery.log` avant reboot.
3. Après reboot, fournir :
   - pstore (`/sys/fs/pstore/console-ramoops*`, `dmesg-ramoops*`) ou
     `/proc/last_kmsg` et `dmesg` si adb répond ;
   - `adb logcat -b all -d` et `adb shell getprop` si adb répond ;
   - en priorité les lignes `NetBpfLoad`, `bpfloader`, `bpf.progs_loaded`,
     `CRITICAL FAILURE LOADING BPF PROGRAMS`, `BPF_PROG_LOAD`, `verifier`,
     `BTF`, `libbpf`, `avc: denied`, `vendor.tzdaemon`,
     `vendor.tzts_daemon`, `TZDAEMON`, `TEEGRIS`, `init_user0`,
     `keystore2`, `keymaster`, `apexd`, `odsign`, `zygote`,
     `system_server` ;
   - valeurs de `bpf.progs_loaded`, `sys.boot_completed`,
     `init.svc.zygote`, `ro.crypto.state`, et présence de
     `/sys/fs/bpf/netd_shared/mainline_done`.
4. Sans ces journaux, aucun boot ne peut être affirmé ; ne pas reflasher
   avant d'avoir copié les logs.

---

## 7. Limites et commandes de reproduction

- Aucun téléphone, aucun flash, aucun boot, aucune exécution ARM64 du
  vérificateur BPF, de `secilc`, de `keystore2`, de `tzdaemon` ni de
  `netbpfload`. Les preuves sont des lectures de binaires, d'ELF/BTF,
  d'UAPI et de sources AOSP/Artisan, plus des vérifications de hachages.
- Les copies de travail `work/audit/` (config, sources Artisan, objets
  mainline, `object_analysis.txt`, `btf_ext_report.txt`) sont ignorées par
  `.gitignore` ; les extraits et résultats nécessaires sont reproduits dans
  ce rapport. Les sources de référence citées sont
  `work/audit/aosp17b/bpf__loader__NetBpfLoad.cpp`,
  `work/audit/aosp17/KernelUtils.h`, `work/audit/libbpf-src/aosp_libbpf.c`
  et `aosp_features.c`, `work/audit/kernel-bpf/*`,
  `work/audit/kernel__sys.c`, `work/audit/kernel-embedded.config`.
- Commandes principales :

```sh
sha256sum out/boot.img work/audit/kernel-embedded.config \
  work/audit/tether/mainline/{offload,test,clatd,dscpPolicy,netd}.o
grep -nE 'CONFIG_(BPF_SYSCALL|BPF_JIT|CGROUP_BPF|DEBUG_INFO_BTF|FAKE_UNAME_5_10)' \
  work/audit/kernel-embedded.config
file /tmp/tetherfs/bin/netbpfload
readelf -d /tmp/tetherfs/bin/netbpfload | grep -E 'NEEDED|FLAGS'
readelf -Ws /tmp/tetherfs/bin/netbpfload | grep uname
sed -n '1262,1292p' work/audit/kernel__sys.c
grep -n 'wait_for_prop' /tmp/sysx/system/etc/init/*.rc /tmp/sysx/system/etc/init/hw/init.rc \
  /tmp/vendorx/etc/init/*.rc
```

- Le parseur `.BTF.ext` corrigé et les scripts d'analyse ne sont pas
  commités : ils sont reproductibles à partir des quatre résultats du
  tableau §1.5 et des fichiers `.o` listés ci-dessus.
