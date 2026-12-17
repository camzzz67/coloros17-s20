# VINTF : matrice framework niveau 4

Le vendor Samsung x1s (API 30, `x1s`) déclare `/vendor/etc/vintf/manifest.xml`
en version 2.0, `type="device"`, `target-level="4"`. ColorOS 17 ne fournit
aucune matrice avec `level="4"` (voir `docs/VINTF.md` et
`reports/vintf-fragments.tsv`).

`compatibility_matrix.4.xml` est une matrice **vide** de niveau 4. Elle rend
seulement le couple vendor/matrice cohérent pour `checkvintf` ; elle n'ajoute
aucune exigence HAL, noyau ou SELinux et ne change pas le niveau du vendor.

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

## Vérification sur téléphone (plus tard, non faite ici)

```sh
adb shell getprop ro.vndk.version          # attendu : 30
adb shell checkvintf                        # si le binaire est présent
adb logcat -b all -d | grep -iE 'vintf|compatibility'
```

Limite : aucune validation `checkvintf` ni boot n'a été faite dans ce tour.
