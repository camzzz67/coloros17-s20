# VINTF : matrice framework niveau 4

Le vendor Samsung x1s (API 30, `x1s`) déclare `/vendor/etc/vintf/manifest.xml`
en version 2.0, `type="device"`, `target-level="4"`. ColorOS 17 ne fournit
aucune matrice avec `level="4"` (voir `docs/VINTF.md` et
`reports/vintf-fragments.tsv`).

`compatibility_matrix.4.xml` est une matrice **vide** de niveau 4. Elle
n'ajoute aucune exigence HAL, noyau ou SELinux et ne change pas le niveau du
vendor. Vérification statique du 2026-12-17 : elle n'est pas suffisante puisque
`compatibility_matrix.device.xml` (sans `level`) est déjà affiliée au niveau 4
et fusionnée avec elle ; deux erreurs VINTF subsistent dans la v1 (sepolicy
30.0 refusée, `<vendor-ndk>30` absent du manifeste framework). Elles ne
bloquent pas le boot mais produisent un logcat et un dialogue système. Le
correctif est `fix-vintf-check.sh` (voir ci-dessous et
`reports/VERIF-STATIQUE-v1.md`).

## Installation dans un arbre system (avant gravure EROFS)

```sh
sh hw/vintf/install-matrix4.sh check  --tree work/coloros17/system-root
sh hw/vintf/install-matrix4.sh apply  --tree work/coloros17/system-root
sh hw/vintf/install-matrix4.sh revert --tree work/coloros17/system-root
```

Cible : `<arbre>/system/etc/vintf/compatibility_matrix.4.xml` (ou
`<arbre>/etc/vintf/...` si l'arbre est déjà la racine de la partition).
Le script refuse un fichier différent déjà présent, ne touche à rien en mode
`check`, et n'écrit rien sur une image EROFS (utiliser l'arbre avant gravure).

## Correctif des deux échecs VINTF (prêt, pas dans la v1)

```sh
sh hw/vintf/fix-vintf-check.sh check  --tree <arbre>
sh hw/vintf/fix-vintf-check.sh apply  --tree <arbre>
sh hw/vintf/fix-vintf-check.sh revert --tree <arbre>
```

- `<arbre>/system/etc/vintf/compatibility_matrix.device.xml` : ajoute
  `<sepolicy-version>30.0</sepolicy-version>` dans `<sepolicy>`.
- `<arbre>/system/etc/vintf/manifest.xml` : ajoute
  `<vendor-ndk><version>30</version></vendor-ndk>` avant `<system-sdk>`.

Le script valide le XML, est idempotent et restaure à l'identique (`revert`).
Testé uniquement sur copies des fichiers de la v1 (simulation : deux erreurs
avant, `COMPATIBLE` après). Ne pas mettre `<sepolicy>` dans
`compatibility_matrix.4.xml` (conflit de fusion avec `device.xml`).
Aucune v2 n'a été reconstruite : le gain de boot est nul, seuls le logcat et le
dialogue système changent.

## Vérification sur téléphone (plus tard, non faite ici)

```sh
adb shell getprop ro.vndk.version          # attendu : 30
# /system/bin/checkvintf est absent de ColorOS 17 (seul /system/bin/vintf)
adb logcat -b all -d | grep -iE 'vintf|compatibility|Build.*Vendor interface'
```

Limite : aucune validation `checkvintf` ni boot n'a été faite dans ce tour.
