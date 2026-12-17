# Installer ColorOS 17 pour Galaxy S20 (x1s) — v1

[English](INSTALL.md) | **Français** | [Español](INSTALL.es.md)

Ce guide prépare l'installation par TWRP du paquet **v1** publié
`ColorOS17-S20.zip`. **La v1 n'a jamais été flashée ni démarrée sur un
téléphone.** La probabilité de boot honnête est d'environ **0–2 %** (quasi
nulle : Android 17 `netbpfload` exige un noyau 5.4/5.10, la v1 démarre sur
4.19.325) ; voir [`ROUTE.md`](ROUTE.md) et
[`../reports/VERIF-BOOT-v1.md`](../reports/VERIF-BOOT-v1.md). Lisez [`DOWNLOAD.md`](DOWNLOAD.md) et
[`../releases/RELEASE_NOTES.md`](../releases/RELEASE_NOTES.md) avant de
commencer. Vous flashez à vos risques : un mauvais flash peut rendre le
téléphone inutilisable.

## 1. Paquet à télécharger

| Champ | Valeur |
|---|---|
| Fichier | `ColorOS17-S20.zip` (un seul fichier, non découpé) |
| Lien | <https://gofile.io/d/BjciSkyF> |
| Taille | **7 287 911 598 octets** (6,79 Gio) |
| SHA-256 | `e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495` |
| MD5 | `ad52dc8a633e540dd13da7a6574a806d` |
| Cible | Samsung Galaxy S20 `x1s` : **SM-G981B** ou **SM-G980F** (Exynos 990) |

N'utilisez pas ce paquet sur un autre modèle (S20+ `y2s`, S20 Ultra `z3s`,
S20 Snapdragon ou autre téléphone).

## 2. Prérequis

- **Téléphone** : Galaxy S20 SM-G981B ou SM-G980F. Vérifiez *Paramètres > À
  propos du téléphone > Modèle* avant de commencer.
- **Bootloader déverrouillé** et **TWRP Artisan 3.7.1** installé sur le
  téléphone.
- **Batterie au-dessus de 50 %** et téléphone branché sur chargeur pendant
  l'installation.
- **PC avec câble USB** (copie de fichiers, empreintes et logs), plus une
  **carte microSD ou clé USB OTG** avec au moins 8 Go libres. Utilisez
  **exFAT** ou **ext4** : **FAT32 ne peut pas contenir ce zip de 6,79 Gio**.
- **Le zip sur le téléphone** : racine du stockage interne
  (`/sdcard/ColorOS17-S20.zip`) ou racine de la carte microSD
  (`/external_sd/ColorOS17-S20.zip`). Gardez une seconde copie sur le PC.
- **Important** : *Format Data* efface le stockage interne, donc tout zip et
  toute sauvegarde TWRP placés dans `/sdcard`. Mettez le zip sur une carte
  microSD, ou recopiez-le dans `/sdcard` après *Format Data* et avant
  l'installation.
- **Firmware d'origine fonctionnel** pour votre modèle (paquet Odin Samsung
  Android 11) ou une ROM précédente connue comme fonctionnelle, par exemple
  `originos7-s20` v10, pour pouvoir revenir en arrière. Le dépôt ne les héberge
  pas.
- **Espace sur le téléphone** : l'installeur écrit `super.img` (9 382 658 048
  octets) directement dans la partition `super` de 9 437 184 000 octets ; il ne
  le décompresse pas sur `/sdcard`. Gardez au moins 1 Go libre sur `/sdcard`
  pour la sauvegarde et les logs.

## 3. Vérifier le zip avant de flasher

Arrêtez-vous à **la moindre** différence de taille ou d'empreinte. Ne flashez
pas un fichier qui échoue à un contrôle.

Sous Linux ou macOS :

```sh
wc -c ColorOS17-S20.zip
sha256sum ColorOS17-S20.zip
md5sum ColorOS17-S20.zip
```

Sous Windows PowerShell :

```powershell
(Get-Item .\ColorOS17-S20.zip).Length
Get-FileHash .\ColorOS17-S20.zip -Algorithm SHA256
Get-FileHash .\ColorOS17-S20.zip -Algorithm MD5
```

Sur le téléphone, dans le **Terminal TWRP** (si le zip est sur `/sdcard` ou
`/external_sd`) :

```sh
sha256sum /sdcard/ColorOS17-S20.zip
md5sum /sdcard/ColorOS17-S20.zip
```

Attendu :

```text
7 287 911 598 octets
e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495  ColorOS17-S20.zip
ad52dc8a633e540dd13da7a6574a806d  ColorOS17-S20.zip
```

Si `sha256sum` ou `md5sum` n'existe pas dans votre TWRP, contrôlez le zip sur
le PC et recopiez-le après une différence. Un téléchargement tronqué est la
cause la plus fréquente d'un échec d'installation.

## 4. Ce que l'installeur écrit et n'écrit pas

Le zip contient un installeur shell
(`META-INF/com/google/android/update-binary`) exécuté directement par TWRP.
Il fait, dans l'ordre :

1. Vérifie le modèle (`SM-G980F` ou `SM-G981B`, appareil `x1s`). Un mauvais
   modèle s'arrête avec **E3004** avant toute écriture.
2. Localise le zip et lit `FLASH-INFO.txt` et le sommaire du zip.
3. Sauvegarde **`boot`** et **`dtbo`** dans **`/sdcard/ColorOS17-backup/`**
   (`boot.img`, `dtbo.img`). Si `/sdcard` n'est pas monté, il bascule sur
   `/tmp/ColorOS17-backup/`, qui est en RAM et **perdu au redémarrage**.
4. Lance `check-super.sh` : taille réelle de la partition `super`
   (9 437 184 000 octets), taille de `super.img` dans le zip (9 382 658 048
   octets), champs de version et table liblp de `super.img` (13 partitions
   logiques dans `group_basic`). Rien n'est écrit si un contrôle échoue.
5. Écrit `super.img` en une passe dans `/dev/block/by-name/super`, puis relit
   les 9 382 658 048 premiers octets et compare le SHA-256 avec
   `images.sha256`.
6. Écrit `boot.img` et `dtbo.img`, puis les relit et compare leurs SHA-256.
7. Écrit chaque étape dans **`/tmp/recovery.log`** et à l'écran TWRP.

Le zip écrit **uniquement `super`, `boot` et `dtbo`**. Il n'écrit **pas**
`vbmeta`, `metadata`, `userdata`, `bootloader`, `recovery`, `modem`, `misc`,
`persist`, `EFS`, `param` ni aucune autre partition. Il n'installe ni
bootloader, ni recovery, ni Magisk.

## 5. Sauvegardes : ce qui est couvert et ce qui ne l'est pas

### Sauvegardé par l'installeur

- `/sdcard/ColorOS17-backup/boot.img` — votre image de boot actuelle.
- `/sdcard/ColorOS17-backup/dtbo.img` — votre table DTBO actuelle.

Le log affiche la taille et le SHA-256 de chaque fichier. Gardez une copie de
ce dossier sur la carte microSD ou sur le PC avant de redémarrer. Si le log
indique `backup folder: /tmp/ColorOS17-backup`, la sauvegarde est temporaire :
copiez-la dans `/sdcard` ou récupérez-la avec adb **avant de redémarrer**.

### Ce que couvre une sauvegarde/restauration TWRP

- Une **sauvegarde Nandroid TWRP** ne couvre que les partitions que vous
  sélectionnez et que TWRP sait lire (typiquement `Boot`, `Dtbo`, `Data` si le
  déchiffrement fonctionne, et les partitions logiques system/vendor/product/odm
  seulement si votre TWRP les gère). Elle ne remplace **pas** un firmware
  d'origine.
- Restaurer `boot` et `dtbo` avec TWRP **ne restaure pas `super`**. Ce zip
  écrase `super` et sa table liblp de 13 partitions. Restaurer seulement
  `boot`+`dtbo` laisse le `super` ColorOS en place ; le téléphone ne revient
  pas à Samsung d'origine.
- L'installeur ne sauvegarde **ni `super`, ni `userdata`, ni `metadata`, ni
  `vbmeta`, ni `modem`, ni `EFS`, ni `persist`, ni `bootloader`, ni
  `recovery`**.
- **Avant de flasher**, copiez photos et fichiers personnels sur le PC.
  Sauvegardez ce qui compte dans `/sdcard` et dans les applications pendant que
  l'ancien système démarre encore, ou faites une sauvegarde TWRP dont vous avez
  vérifié la restauration.

## 6. Format Data obligatoire avant le premier boot

Les anciennes données Android/Samsung ne peuvent pas être réutilisées par
ColorOS 17 : le système de fichiers, les clés de chiffrement et `metadata`
appartiennent à l'ancien système. Sans un `/data` propre, le téléphone peut
boucler sur des erreurs de chiffrement, ne pas monter `/data`, ou s'arrêter
avant l'assistant de configuration.

Dans TWRP : **Wipe > Format Data > tapez `yes` > confirmer**. Attendez `Done`.

**Ce que Format Data efface :**

- tout `/data`, y compris le **stockage interne `/sdcard`** : photos,
  téléchargements, fichiers WhatsApp/Telegram, données d'applications,
  verrouillage/PIN/empreintes ;
- les sauvegardes TWRP, les logs et le zip s'ils sont dans le stockage interne.

**Ce qu'il n'efface pas :** la carte microSD, la carte SIM, les partitions
`boot`, `dtbo` et `super`, et votre installation TWRP.

**L'ordre compte :**

1. Gardez le zip et vos fichiers importants sur la **microSD** ou sur le PC.
2. **Format Data d'abord.**
3. Installez ensuite le zip. La sauvegarde
   `/sdcard/ColorOS17-backup/` est créée **après** Format Data : elle survit.
   Si vous faites Format Data *après* l'installation, vous effacez cette
   sauvegarde.

Si le zip est uniquement dans le stockage interne, copiez-le d'abord sur le PC,
faites Format Data, puis recopiez-le dans `/sdcard` (MTP TWRP ou
`adb push ColorOS17-S20.zip /sdcard/`) avant l'installation. Si TWRP affiche
`Failed to mount '/data'` avant le formatage, c'est normal avec d'anciennes
données chiffrées ; Format Data règle le problème.

## 7. Installation pas à pas dans TWRP

1. Copiez le zip vérifié sur la carte microSD (recommandé) ou dans `/sdcard`
   après Format Data. Gardez la copie sur le PC.
2. Démarrez en TWRP : éteignez le téléphone, puis maintenez **Volume Haut +
   Power** jusqu'à l'apparition de TWRP. Si Android démarre à la place,
   éteignez et recommencez.
3. Optionnel : dans le **Terminal** TWRP, vérifiez le zip avec `sha256sum` et
   `md5sum` (section 3).
4. **Wipe > Format Data**, tapez `yes`, confirmez, attendez `Done`.
5. **Install > sélectionnez `ColorOS17-S20.zip` > glissez pour confirmer.**
6. Regardez la sortie. Une installation réussie affiche, dans l'ordre :
   - le modèle (`SM-G980F` ou `SM-G981B`, appareil `x1s`) ;
   - `FLASH-INFO: format 1 version v1, super partition 9437184000 bytes,
     super.img 9382658048 bytes` ;
   - `backup of boot and dtbo to /sdcard/ColorOS17-backup` puis
     `backup done` ;
   - `super size check: ok ...` ;
   - `super written and read back`, `read back ok: super` ;
   - `read back ok: boot` et `read back ok: dtbo` ;
   - `done: super, boot and dtbo are written and read back`.

   Si vous voyez **`ABORT`**, **`REFUSED`** ou **`E1002`/`E1100`**, arrêtez.
   Ne redémarrez pas. Lisez `/tmp/recovery.log` et la section 9 ci-dessous.
7. **Enregistrez le log avant de quitter TWRP.** Dans le Terminal TWRP :

   ```sh
   mkdir -p /sdcard/ColorOS17-backup
   cp /tmp/recovery.log /sdcard/ColorOS17-backup/recovery.log
   cp -r /sdcard/ColorOS17-backup /external_sd/ 2>/dev/null || true
   ```

   Ou depuis le PC : `adb pull /tmp/recovery.log` et
   `adb pull /sdcard/ColorOS17-backup`. `/tmp` est en RAM : le log est perdu
   après redémarrage.
8. Si TWRP propose d'installer l'application TWRP ou root, **refusez** ; ce zip
   ne les installe pas et n'en a pas besoin.
9. **Reboot > System.**

## 8. Premier démarrage

Attendez **jusqu'à 15 minutes** au premier démarrage. Le téléphone peut vibrer,
afficher le logo ou un écran noir, chauffer et redémarrer seul une ou deux
fois. Ne touchez à aucun bouton et ne retirez pas la batterie pendant ce temps.
Laissez le téléphone sur le chargeur.

Attendu sur la v1 : une fois Android démarré, un dialogue non bloquant peut
afficher **« There's an internal problem with your device. Contact your
manufacturer for details. »**. C'est le message VINTF cosmétique décrit dans
[`ROUTE.md`](ROUTE.md). Appuyez sur OK et continuez. Il sera corrigé dans la
prochaine version, pas dans la v1.

Si rien ne change après 15–20 minutes, ou si le téléphone boucle sur le logo,
suivez [`FIRST-BOOT-CHECK.md`](FIRST-BOOT-CHECK.md) et collectez les logs avant
de reflasher.

## 9. Erreurs possibles et leur cause

Lisez d'abord **`/tmp/recovery.log`**. Il est vidé au début de chaque
installation et perdu au redémarrage ; copiez-le dans
`/sdcard/ColorOS17-backup/recovery.log` ou récupérez-le avec adb avant de
redémarrer. **Ne formatez pas les données et n'effacez pas le stockage interne
après l'installation si vous voulez garder la sauvegarde et le log.**

| Message / code | Signification | Correction |
|---|---|---|
| **E3004** | Mauvais modèle (`ro.boot.em.model` n'est ni `SM-G980F` ni `SM-G981B` et l'appareil n'est pas `x1s`). Rien n'a été écrit. | Utilisez uniquement un Galaxy S20 SM-G981B ou SM-G980F. Ne modifiez pas le zip. |
| **E3003** | Aucun zip lisible contenant `super.img` (`ZIPFILE` absent ou illisible). | Placez le zip dans `/sdcard` ou `/external_sd` ; sélectionnez-le via **Install** dans TWRP ; vérifiez que le stockage est monté. L'USB OTG n'est pas dans le balayage de secours. |
| **check-super code 10** | Partition `super` trop petite pour l'image de 9 382 658 048 octets (log : `TOO SMALL`). | Mauvais téléphone/variante ou table de partitions modifiée. Restaurez le firmware d'origine avec Odin. |
| **check-super code 11** | Pas de `/dev/block/by-name/super` (log : `no /dev/block/by-name/super on this phone`). | Pas un `x1s`, ou table de partitions cassée. Arrêtez ; restaurez le firmware d'origine. |
| **check-super code 12** | Impossible de lire la taille de la partition `super`. | Réessayez dans TWRP ; si cela se répète, restaurez le firmware d'origine. |
| **check-super code 13** | `FLASH-INFO.txt` absent, vide, invalide ou format non pris en charge, ou zip illisible. | Le zip est corrompu, tronqué ou n'est pas le bon fichier. Vérifiez taille et SHA-256/MD5 puis retéléchargez. |
| **check-super code 14** | Taille incohérente : le `super` réel n'a pas 9 437 184 000 octets, ou la taille de `super.img` diffère de `FLASH-INFO.txt` (log : `FLASH-INFO SUPER_PARTITION is ...`, `the real super partition is ...`, `super.img in the zip is ...`). | Retéléchargez le bon zip v1 ; vérifiez le modèle. Si la partition réelle diffère, restaurez le firmware d'origine. |
| **check-super code 15** | Table liblp de `super.img` illisible ou différente de `FLASH-INFO.txt` (groupe, noms ou tailles des 13 partitions). | `super.img` corrompu/tronqué ou mauvaise image. Retéléchargez et vérifiez l'empreinte ; ne flashez pas d'autres images. |
| **E1002** + **REFUSED code 3** | `check-super.sh` a refusé le zip avant toute écriture. Le log contient la raison et le code 10–15 ci-dessus. | Lisez le log, corrigez la cause, réessayez. Rien n'a été écrit. |
| **Échec liblp / code install-logical 49** | Table liblp illisible ou différente de `FLASH-INFO.txt`. Rien n'a été écrit. | Comme check-super 15 : zip corrompu ou mauvaise image ; retéléchargez. |
| **install-logical code 48** | Tailles FLASH-INFO différentes du `super` réel ou de l'entrée du zip. | Vérifiez la taille réelle du `super` (9 437 184 000) et le zip v1 ; retéléchargez si besoin. |
| **install-logical code 47** | `FLASH-INFO.txt` invalide/incomplet. | Zip corrompu ; retéléchargez la v1. |
| **install-logical code 42** | Pas de périphérique bloc `super` sur ce téléphone. | Mauvais téléphone ou table de partitions cassée ; utilisez le firmware d'origine. |
| **install-logical code 43** | Impossible de lire la taille de `super`. | Réessayez TWRP / restaurez le firmware d'origine. |
| **install-logical code 44** | `super.img` est plus grand que la partition `super`. | Mauvais appareil/table ; arrêtez et restaurez le firmware d'origine. |
| **install-logical code 45** | Écriture de `super.img` échouée (erreur d'E/S, coupure, eMMC). | Réessayez une fois, téléphone chargé et immobile ; lisez le log. |
| **install-logical code 46** | SHA-256 relu de `super` différent après écriture. | Flash échoué ou problème de stockage. Ne démarrez pas ColorOS ; restaurez le firmware d'origine ou la ROM précédente. |
| **E5001 / E5002 / code 39** | Sauvegarde de `boot` ou `dtbo` échouée. Rien n'a été écrit. | Vérifiez l'espace et le montage de `/sdcard` ou `/tmp` ; réessayez. |
| **E1001 / code 36 / 37** | `boot.img` ou `dtbo.img` absent (E1001), écriture échouée (36), ou empreinte relue différente (37). | Retéléchargez/vérifiez le zip ; réessayez. Si 37 se répète, restaurez la sauvegarde boot/dtbo et le firmware d'origine. |
| **E1004** | `FLASH-INFO.txt` ou une entrée manque ou est incohérente ; rien n'a été écrit. | Zip corrompu ; vérifiez taille et empreinte. |
| **Zip corrompu** | Empreinte différente sur PC/TWRP, erreur CRC unzip, E3003/E1004/check-super 13. | Supprimez le fichier, retéléchargez depuis le lien GoFile, vérifiez taille et empreintes, recopiez. |
| **Échec de montage TWRP** | `Failed to mount '/data'` avant Format Data est normal avec d'anciennes données chiffrées. `Failed to mount '/sdcard'` ou carte externe : la sauvegarde basculera sur `/tmp/ColorOS17-backup` (perdu au redémarrage) et le zip risque d'être introuvable (E3003). TWRP peut signaler qu'il ne monte pas `system`/`vendor` : l'installeur écrit directement les périphériques bloc et n'a pas besoin de ces montages. | Faites Format Data ; gardez zip/sauvegarde sur une microSD montée ou copiez `/tmp/ColorOS17-backup` avant redémarrage. Ne comptez pas sur le bouton « Mount system » de TWRP. |
| **Le téléphone démarre sur l'ancienne ROM / erreur après redémarrage** | L'installation s'est peut-être arrêtée avant l'écriture ; consultez `/tmp/recovery.log`. | Collectez les logs ; suivez la section 10 (retour en arrière). |

## 10. Revenir en arrière

Restaurer seulement `boot` et `dtbo` **ne suffit pas** à annuler le flash, car
`super` a été écrasé.

Option A — restaurer votre sauvegarde et un `super` connu :

1. Dans TWRP, restaurez votre sauvegarde `boot` et `dtbo` depuis
   `/sdcard/ColorOS17-backup/` :
   - Exemple en Terminal :
     `dd if=/sdcard/ColorOS17-backup/boot.img of=/dev/block/by-name/boot bs=1M`
     `dd if=/sdcard/ColorOS17-backup/dtbo.img of=/dev/block/by-name/dtbo bs=1M`
   - Ou **Install Image** > `boot.img` > **Boot**, puis `dtbo.img` > **Dtbo**.
2. Restaurez l'ancien `super` : flashez le firmware Samsung d'origine complet
   pour votre modèle exact avec Odin, ou restaurez un `super.img` que vous
   avez sauvegardé, ou flashez une ROM précédente fonctionnelle comme
   **`originos7-s20` v10** dans TWRP.
3. **Format Data** après changement de ROM, puis redémarrez.

Option B — retour au stock complet : flashez le firmware Samsung Android 11
pour SM-G981B ou SM-G980F avec Odin ; cela restaure `super`, `boot`, `dtbo`
et les autres partitions d'origine. Cela efface vos données. Utilisez
uniquement le firmware de votre modèle exact. Après un flash Odin stock, TWRP
devra peut-être être réinstallé.

Ce qu'une restauration TWRP couvre ou non : une sauvegarde TWRP restaure
seulement les partitions sélectionnées et enregistrées (par exemple `Boot`,
`Dtbo`, `Data`, ou les partitions logiques si TWRP les gère). Elle ne restaure
**pas** l'ancienne table `super`, ni `metadata`, `vbmeta`, `modem`, `EFS`,
`persist` ou `bootloader` sauf s'ils ont été sauvegardés explicitement et sont
inscriptibles. La sauvegarde de l'installeur (`ColorOS17-backup`) contient
**seulement `boot.img` et `dtbo.img`**.

## 11. Ce qui est dans la v1 et ce qui n'y est pas

Déjà dans la **v1** :

- `/system/apex/com.android.vndk.v30.apex` (APEX VNDK 30) et
  `ro.vndk.version=30` côté vendor Samsung ;
- le mapping SELinux **30.0** dans `/system/etc/selinux/mapping/30.0.cil` et
  `30.0.compat.cil` ; la politique compile hors téléphone avec les arguments
  d'`init` Android 17 (contrôle statique seulement, voir [`ROUTE.md`](ROUTE.md)) ;
- la matrice VINTF vide `level="4"` dans
  `/system/etc/vintf/compatibility_matrix.4.xml` ;
- le branding **for x1s by tt:@flobrg59** dans `system/build.prop`
  (`ro.build.display.id` et `ro.build.display.id.show`).

**Pas** dans la **v1** :

- le correctif VINTF cosmétique `hw/vintf/fix-vintf-check.sh` (il ajoute
  `<sepolicy-version>30.0</sepolicy-version>` et `<vendor-ndk>30</vendor-ndk>`).
  La v1 logue une erreur VINTF et affiche le dialogue non bloquant « internal
  problem ». Le correctif sera inclus dans la prochaine version ; ce n'est pas
  un blocage de boot.

## 12. Après le premier démarrage

Si Android démarre, utilisez [`FIRST-BOOT-CHECK.md`](FIRST-BOOT-CHECK.md) pour
les contrôles : branding dans About phone, caméra, empreinte, réseau/appels et
FOD. Ne dites pas qu'une fonction marche avant de l'avoir vue marcher sur le
téléphone. Ne publiez ni IMEI, ni numéro de série, ni captures personnelles.

## Liens

- [Téléchargement et champs du paquet](DOWNLOAD.md)
- [Contrôles au premier boot et logs](FIRST-BOOT-CHECK.md)
- [État : prouvé / non prouvé, probabilité de boot](ROUTE.md)
- [État du projet](STATE.md)
- [Notes de version v1](../releases/RELEASE_NOTES.md)
- [English](INSTALL.md) · [Español](INSTALL.es.md)
