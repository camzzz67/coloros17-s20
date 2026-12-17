# VNDK 30 : APEX manquant

Mesures ColorOS 17 (OTA, lecture Range) et vendor Samsung x1s API 30 :

- ColorOS `/system/apex` : 36 APEX, **aucun** `com.android.vndk.v*`.
- `/system_ext/apex` : 2 APEX ; `/product/apex` : 1 APEX.
- `/system/lib64` : 938 fichiers, aucune bibliothèque VNDK hors
  `libcodec2_vndk.so` et `libvndksupport.so` (bibliothèques framework, pas un
  VNDK).
- Samsung vendor : `ro.vndk.version=30`, 48 HAL et 44 fragments compilés
  contre VNDK 30.

Correctif : placer **uniquement** `com.android.vndk.v30.apex` dans
`/system/apex/` (nom exact, manifest `com.android.vndk.v30` version 1 sans
champ `vndkVersion`). Référence identifiée :

| Champ | Valeur |
|---|---|
| Taille | 114 761 728 octets |
| SHA256 | `af0c5575e50d067e46bf40a732dc27abbed87c57728d761d08e0c8e9bc6eb97b` |
| Source | archive pixeldrain `Ue82KWZf`, entrée `images/system.img.gz`, offset 971401169, csize 4486410610 |

## Scripts prêts

- `fetch.sh` + `pdl.py` (reprise des tranches pixeldrain, vérifie le hash) :
  coût mesuré **1660 s** et **12,2 GiB** temporaires ; supprime les images à
  la fin. Non lancé dans ce tour (contrainte disque/streaming).
- `install-apex.sh` : vérifie l'empreinte et installe/retire l'APEX dans un
  arbre extrait :

```sh
sh hw/vndk/fetch.sh out
sh hw/vndk/install-apex.sh check  --tree work/coloros17/system-root
sh hw/vndk/install-apex.sh apply  --tree work/coloros17/system-root \
    --src out/com.android.vndk.v30.apex
```

L'APEX ajoute 114,8 Mo au system : vérifier la marge de `super` avant de
reconstruire (non fait ici). Sans cet APEX, `linkerconfig` ne peut pas fournir
`/apex/com.android.vndk.v30/lib64` aux 48 HAL Samsung.

Provenance : `fetch.sh` et `pdl.py` viennent de `camzzz67/originos7-s20`
(GPL-3.0-or-later), adaptés à ce dépôt ; l'APEX est un fichier AOSP.
