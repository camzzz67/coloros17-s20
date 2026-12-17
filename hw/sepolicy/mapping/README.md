# Mapping SELinux 30.0 (vendor Samsung API 30)

Le vendor Samsung x1s est en API 30 (`vendor/etc/selinux/plat_sepolicy_vers.txt`
= `30.0`). ColorOS 17 fournit dans `/system/etc/selinux/mapping/` les mappings
202404, 202504, 202604, 31.0, 32.0, 33.0 et 34.0, **pas 30.0**. Sans
`mapping/30.0.cil`, `init` ne lance pas `secilc` et s'arrête sur
`Unable to open SELinux policy`.

## Fichiers

| Fichier | Taille | Nature | SHA256 |
|---|---:|---|---|
| `30.0.cil.b64` | 15 736 | gzip (pas base64 malgré le nom) | `2d0bf60494151ae3dda5ada76d9577c9d70a7c43e34df6355f0e21e2b874fe4d` |
| `30.0.cil` (reconstruit par `unpack.sh`) | 123 876 | CIL | `006abf977df336c7f53cce48d1a9fa076f8b73bb2e29334828132cc7732b58fd` |
| `30.0.compat.cil` | 2 759 | CIL | `b4801a3a99cfa52c22f557eb4ee5814d49eb1a1e0a568933ca9e6910f0960b77` |

Les octets sont repris **non modifiés** de `camzzz67/originos7-s20`
(`hw/sepolicy/mapping/`, GPL-3.0-or-later). Ce sont les mappings AOSP
(Apache-2.0) extraits du system de la référence `y2s`.

## Installation

```sh
sh hw/sepolicy/mapping/unpack.sh /tmp/30.0.cil   # vérifie le hash
sh hw/sepolicy/install-mapping.sh --check  --tree <arbre-system>
sh hw/sepolicy/install-mapping.sh --apply  --tree <arbre-system>
sh hw/sepolicy/install-mapping.sh --revert --tree <arbre-system>
```

Cible : `<arbre>/system/etc/selinux/mapping/{30.0.cil,30.0.compat.cil}`.
Refuse l'écriture sur une image EROFS et tout fichier différent déjà présent.
Voir `docs/VNDK-SELINUX.md`.

**Non testé** : la compilation `secilc` complète (politique ColorOS + mapping
30.0 + politique vendor Samsung) n'a pas été exécutée dans ce tour. Les
empreintes de la politique plate ColorOS sont dans `docs/VNDK-SELINUX.md`.
