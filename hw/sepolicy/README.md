# SELinux : mapping 30.0 et politique vendor

Voir `mapping/README.md` pour les fichiers et l'installation dans l'arbre.

## État mesuré

- Politique plate ColorOS 17 (`/system/etc/selinux/plat_sepolicy.cil`) :
  3 306 987 octets, sha256 `00dce82b92786b04e9d39c18aa91c7479802abe630ce1005fbadb2122b5f09a5`,
  2 135 types, 5 686 règles `neverallow`, `policycap functionfs_seclabel`,
  un seul type `sec_*` (`sec_key_att_app_id_provider_service`).
- Empreintes attendues par `init` :
  - plate : `4fa400e7d806246f05f38ea0f6d5e3f6516958bb410cfa4f2680fdc7df075e5b`
  - `system_ext` : `a1e411b53ae61f104d4d6e3cf09ea76bf1b0a01424369ff3ede39928bbf7cd4d`
  - `product` : `790108779ffb40171df31ecb6c2847ffcfe1afcffa99e64f5c17dcab1ea9edb5`
- Le précompilé ODM Android 11 (994 310 B, sha256 `d39d98c3…`) a des
  empreintes (`da13f4…`, `cdb5…`, `38ac…`) différentes : `init` le rejette et
  compile. Le mapping 30.0 est donc indispensable.
- Vendor Samsung : `plat_pub_versioned.cil` (954 205 B) et
  `vendor_sepolicy.cil` (1 470 342 B) ; domaines vendor propres (par ex.
  `hal_camera_default`), aucun conflit de nom mesuré avec les types de la
  politique plate ColorOS.

## Limite

Aucun `secilc` n'a été lancé contre la politique ColorOS 17 avec le mapping
30.0 dans ce tour ; aucun boot ni test de dénis `avc` n'est prouvé. Les règles
candidates pour la radio sont dans `hw/ims/sepolicy/radio_vendor.te`
(commentées).
