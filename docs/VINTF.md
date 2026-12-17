# a. VINTF : ColorOS 17 face au vendor Samsung x1s API 30

Méthode : lecture Range de l'OTA (`tools/stream/erofs_range.py`), sans image
complète. Détail des fichiers et des HAL dans `reports/vintf-fragments.tsv`.

## Mesures ColorOS 17 (après neutralisation du tour précédent)

- `/system/etc/vintf/manifest.xml` : `version="9.0" type="framework"`,
  **13 entrées HAL** (dont `android.frameworks.sensorservice` en AIDL + HIDL,
  `android.hidl.memory` passthrough, `android.system.net.netd@1.1`,
  `android.system.wifi.keystore@1.0`, `netutils-wrapper 1.0`, services
  Oplus `commondcs`, `hummingbird`, `oplusSensor`, `osense.client`, `urcc`,
  et QTI `qccsyshal@1.2`, `systemhelper@1.0`).
- 10 fragments `/system/etc/vintf/manifest/*.xml` : **12 entrées** (stats,
  keystore2, netd, suspend, vold, cameraservice 2 [HIDL 2.2 + AIDL 3],
  media.c2 software 2 [HIDL 1.2 + AIDL 2], devicestate, location, vibrator).
- `/system_ext/etc/vintf/manifest.xml` : **2 entrées** (hidl.manager 1.2,
  hidl.token 1.0).
- Fragments `system_ext` restants : 2 fichiers, **2 entrées** —
  `android.hidl.allocator@1.0-service.xml` (IAllocator/ashmem) et
  `manifest_mosey.xml` (com.google.android.moseyservice AIDL).
- Fragments `product` restants : **0**.
- Total stock : **35 entrées** ; 6 entrées retirées par la neutralisation
  (5 fichiers `system_ext` : atcmdfwd, sigma_miracast, sigma_miracast_aidl,
  qccsyshal_aidl, qesdsys ; 1 fichier `product` : qvirt) ; **29 entrées
  restantes**.
- Matrices framework présentes dans `/system/etc/vintf/` :
  `compatibility_matrix.202404.xml` (86 HAL requises),
  `202504.xml` (88), `202604.xml` (**92 entrées, 90 noms uniques, 91 AIDL +
  1 native `mapper 5.0`, aucune `optional="true"`**), `7.xml` (99),
  `8.xml` (89), `6.android17.xml` (level 6, 0 HAL, noyau seul), `device.xml`
  (type framework, 370 HAL, sans `level`). **Aucune matrice `level="4"`.**

## Mesures vendor Samsung x1s (référence, API 30)

- `/vendor/etc/vintf/manifest.xml` : `version="2.0" type="device"
  target-level="4"` ; 48 HAL dans le manifest + 44 fragments = **92 HAL**.
- Matrice device : 12 HAL, toutes `optional="true"` ; `<vendor-ndk>30`,
  `<system-sdk>29` ; `ro.vndk.version=30`.
- FCM `202604` : sur les 90 noms uniques, **63 noms ne sont pas servis par
  Samsung** (radio AIDL, audio.core, security.keymint, graphics.composer3,
  power.stats, etc.) ; **27 le sont par nom**. C'est le principal écart si le
  framework restait en matrice 202604.
- Conflit de nom entre manifest framework ColorOS et manifest vendor Samsung :
  `android.hardware.media.c2` (framework = `software` HIDL 1.2/AIDL 2 ; vendor
  = `sec_c2` HIDL). Instances différentes, impact exact non testé.
- Le manifest framework ColorOS garde aussi des entrées QTI/Oplus
  (`vendor.qti.hardware.qccsyshal`, `systemhelper`, AIDL Oplus) que le vendor
  Samsung ne fournit pas : services absents à l'exécution, non bloquant VINTF
  côté vendor car le manifest framework n'est pas une exigence vendor.

## Décision

1. **Garder le vendor à `target-level="4"`** (ne pas élever le niveau : le
   vendor est API 30 et ne servira jamais les HAL Android 16/17).
2. **Ajouter la matrice vide `level="4"`** :
   `hw/vintf/compatibility_matrix.4.xml` → `/system/etc/vintf/`.
   Elle ne contient aucun HAL, aucun noyau, aucune règle SELinux. Correction
   (vérification statique du 2026-12-17) : contrairement à ce qui était écrit
   ici, elle **n'est pas nécessaire pour que `checkvintf` trouve une matrice
   niveau 4** — `compatibility_matrix.device.xml` (sans `level`) est affiliée
   automatiquement au niveau 4 (`CompatibilityMatrix::combine()`) et fusionnée
   avec elle. La v1 échoue tout de même à `VintfObject.verifyBuildAtBoot()` sur
   deux points précis, corrigés par `hw/vintf/fix-vintf-check.sh` (voir
   ci-dessous et `reports/VERIF-STATIQUE-v1.md`).
3. **Garder les 29 entrées restantes** : elles sont côté framework/system et
   ne sont pas une exigence du vendor Samsung. Les fragments QTI retirés
   restent retirés (pas de HAL QTI côté Samsung).
4. Alternative non retenue : passer à la FCM 202604 obligerait à fournir 63
   HAL AIDL absentes du vendor — impossible sans réécrire le vendor.

## Vérification statique du 2026-12-17 (suite) — vrais échecs et correctif

`libvintf` Android 17 (`VintfObject::checkCompatibility`) ne vérifie que
sepolicy, vendor-ndk/system-sdk, noyau et RuntimeInfo ; `checkIncompatibleHals`
n'est jamais appelée et `checkUnusedHals` est ignoré pour `target-level=4`
(< `Level::R`). Conséquence : **le conflit `media.c2` ne produit aucune erreur
VINTF** (fragments séparés, instances `software` et `default` distinctes ; rien
à retirer ni ajouter).

La v1 échoue en revanche à `VintfObject.verifyBuildAtBoot()` (appelé par
`Build.isBuildConsistent()`) sur :

1. `Sepolicy version 30.0 doesn't satisify the requirements.` — la matrice
   fusionnée (device.xml niveau 4 + `compatibility_matrix.4.xml` vide) accepte
   31.0..34.0, 202404, 202504, 202604 mais pas 30.0.
2. `Vndk version 30 is not supported. Supported versions in framework manifest are: []`
   — `/system/etc/vintf/manifest.xml` (framework) n'a aucun `<vendor-ndk>`, la
   matrice device Samsung exige 30.

Effet : logcat `E Build: Vendor interface is incompatible, error=1` et dialogue
système non bloquant « There's an internal problem with your device… »
(`ActivityTaskManagerService.showSystemReadyErrorDialogsIfNeeded()`).
`/system/bin/checkvintf` n'existe pas dans l'image ColorOS 17 (seul
`/system/bin/vintf`).

## Correctifs prêts

- `hw/vintf/compatibility_matrix.4.xml` + `hw/vintf/install-matrix4.sh`
  (matrice vide, déjà dans la v1 ; `check` / `apply` / `revert`).
- `hw/vintf/fix-vintf-check.sh` : ajoute `<sepolicy-version>30.0</sepolicy-version>`
  dans `etc/vintf/compatibility_matrix.device.xml` et
  `<vendor-ndk><version>30</version></vendor-ndk>` dans
  `etc/vintf/manifest.xml` (`check` / `apply` / `revert`, XML validé,
  idempotent). Testé sur copies : avant → 2 erreurs, après → COMPATIBLE.
  **Pas appliqué dans le zip v1** (pas de v2 construite, correctif non
  bloquant pour le boot).
- `hw/vintf/README.md` : mode d'emploi et réserve.

## Limites

Aucun `checkvintf` n'a été exécuté sur un téléphone (binaire absent de l'image
ColorOS 17) et aucune image n'a été reconstruite pour ces correctifs. Le
correctif VINTF de la v1 est seulement validé par lecture des sources
`libvintf` 17 et simulation XML sur copies. Les services QTI/Oplus absents
restent à observer au boot/logcat. Détail complet dans
`reports/VERIF-STATIQUE-v1.md`.
