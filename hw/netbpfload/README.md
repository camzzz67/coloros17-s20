# netbpfload : compatibilité noyau 4.19 ArtisanKRNL (ColorOS 17)

Le défaut bloquant de la v1 est le contrôle de version de `netbpfload`
(APEX `com.android.tethering` d'Android 17) : il lit `uname().release` et
sort code 6 si le noyau est inférieur à 5.4/5.10, alors qu'ArtisanKRNL est
`4.19.325-cip119-st3-ArtisanKRNL-v5.0.0-stock+`. Le contrôle est purement
`uname` (aucune exigence BTF/bpf_iter dans le binaire) et les objets BPF
mainline sélectionnés pour 5.10/API 37 utilisent des maps/helpers/types déjà
rétroportés dans Artisan 4.19 (`bpf111`). Voir `reports/UNBLOCK-NETBPFLOAD.md`.

Ce correctif ne touche ni l'APEX signé, ni la politique SELinux, ni AVB :

- `libuname510.so` est un shim `LD_PRELOAD` qui exporte `uname@@LIBC`
  (version `LIBC`, index VERDEF 2, comme la libc bionique) et remplace
  uniquement `release` par `"5.10.199"`.
- `netbpfload_wrap` est un binaire statique AArch64 sans libc. Il est
  étiqueté `u:object_r:bpfloader_exec:s0` ; `init` le lance depuis
  `netbpfload_compat` avec la transition déjà autorisée
  `init -> bpfloader`. Le wrapper ajoute `LD_PRELOAD=/system/lib64/libuname510.so`
  puis `execve("/apex/com.android.tethering/bin/netbpfload")`. Comme le
  domaine reste `bpfloader` (même SID), le noyau 4.19 ne met pas
  `AT_SECURE`, le linker bionique honore `LD_PRELOAD` et le shim est chargé.
  Les exécutions suivantes de la chaîne (`uprobestatsbpfload`, puis
  `/system/bin/bpfloader`, puis `netbpfload done`) restent dans le même
  domaine et gardent `LD_PRELOAD`.
- `system/etc/init/netbpfload.rc` remplace `exec_start bpfloader` par
  `exec_start netbpfload_compat` et déclare le service avec les mêmes
  capacités, groupes, `file /dev/kmsg w`, `rlimit memlock`, `oneshot` et
  `reboot_on_failure` que le service APEX d'origine.

## Construction et application

```sh
sh hw/netbpfload/build.sh                    # -> work/netbpfload-bin/
python3 hw/netbpfload/apply.py \
    --tree work/tree-system-v2 \
    --bins work/netbpfload-bin \
    --xattrs work/build-system-v2/xattrs.log
```

Sous `unshare -r` + fakeroot, mettre `netbpfload_wrap` en `0:2000` (comme
`/system/bin/bpfloader`) et `libuname510.so` en `0:0` (comme les libs
`/system/lib64`) avant `rebuild_one.py`. Le script est idempotent et refuse
un arbre sans l'ancre d'origine. Ne modifie pas une image EROFS montée :
appliquer à l'arbre extrait avant gravure.

## Limites

Statique uniquement : aucun téléphone, aucun flash. Le contournement lève le
contrôle `uname` et la chaîne de chargement BPF est cohérente sur le papier,
mais le boot réel n'est pas prouvé ; TEEGRIS, FBE/keymaster et les HAL
ColorOS 17 restent des risques majeurs (voir le rapport).
