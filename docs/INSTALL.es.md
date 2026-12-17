# Instalar ColorOS 17 para Galaxy S20 (x1s) — v1

[English](INSTALL.md) | [Français](INSTALL.fr.md) | **Español**

Esta guía prepara la instalación por TWRP del paquete **v1** publicado
`ColorOS17-S20.zip`. **La v1 nunca se ha flasheado ni arrancado en un
teléfono.** La probabilidad honesta de arranque es de aproximadamente
**0–2 %** (casi nula: Android 17 `netbpfload` exige un núcleo 5.4/5.10 y la v1
arranca con 4.19.325); consulte [`ROUTE.md`](ROUTE.md) y
[`../reports/VERIF-BOOT-v1.md`](../reports/VERIF-BOOT-v1.md). Lea [`DOWNLOAD.md`](DOWNLOAD.md) y
[`../releases/RELEASE_NOTES.md`](../releases/RELEASE_NOTES.md) antes de
empezar. Usted flashea bajo su responsabilidad: un flash incorrecto puede
dejar el teléfono inutilizable.

## 1. Paquete que debe descargar

| Campo | Valor |
|---|---|
| Archivo | `ColorOS17-S20.zip` (un solo archivo, no dividido) |
| Enlace | <https://gofile.io/d/BjciSkyF> |
| Tamaño | **7 287 911 598 bytes** (6,79 GiB) |
| SHA-256 | `e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495` |
| MD5 | `ad52dc8a633e540dd13da7a6574a806d` |
| Objetivo | Samsung Galaxy S20 `x1s`: **SM-G981B** o **SM-G980F** (Exynos 990) |

No use este paquete en otro modelo (S20+ `y2s`, S20 Ultra `z3s`, S20
Snapdragon u otro teléfono).

## 2. Requisitos

- **Teléfono**: Galaxy S20 SM-G981B o SM-G980F. Compruebe *Ajustes > Acerca
  del teléfono > Modelo* antes de empezar.
- **Bootloader desbloqueado** y **TWRP Artisan 3.7.1** instalado en el
  teléfono.
- **Batería por encima del 50 %** y teléfono enchufado al cargador durante la
  instalación.
- **PC con cable USB** (para copiar archivos, comprobar hashes y guardar
  registros), además de una **tarjeta microSD o unidad USB OTG** con al menos
  8 GB libres. Use **exFAT** o **ext4**: **FAT32 no puede contener este zip de
  6,79 GiB**.
- **El zip en el teléfono**: raíz del almacenamiento interno
  (`/sdcard/ColorOS17-S20.zip`) o raíz del microSD
  (`/external_sd/ColorOS17-S20.zip`). Guarde una segunda copia en el PC.
- **Importante**: *Format Data* borra el almacenamiento interno, incluido
  cualquier zip o copia TWRP guardados en `/sdcard`. Ponga el zip en una
  microSD, o cópielo de nuevo a `/sdcard` después de *Format Data* y antes de
  instalar.
- **Firmware original funcional** para su modelo (paquete Odin Samsung Android
  11) o una ROM anterior que funcione, como `originos7-s20` v10, para poder
  volver atrás. El repositorio no aloja esos archivos.
- **Espacio en el teléfono**: el instalador escribe `super.img` (9 382 658 048
  bytes) directamente en la partición `super` de 9 437 184 000 bytes; no lo
  descomprime en `/sdcard`. Deje al menos 1 GB libre en `/sdcard` para la copia
  de seguridad y los registros.

## 3. Verificar el zip antes de flashear

Deténgase ante **cualquier** diferencia de tamaño o hash. No flashee un archivo
que falle una comprobación.

En Linux o macOS:

```sh
wc -c ColorOS17-S20.zip
sha256sum ColorOS17-S20.zip
md5sum ColorOS17-S20.zip
```

En Windows PowerShell:

```powershell
(Get-Item .\ColorOS17-S20.zip).Length
Get-FileHash .\ColorOS17-S20.zip -Algorithm SHA256
Get-FileHash .\ColorOS17-S20.zip -Algorithm MD5
```

En el teléfono, en la **Terminal de TWRP** (si el zip está en `/sdcard` o
`/external_sd`):

```sh
sha256sum /sdcard/ColorOS17-S20.zip
md5sum /sdcard/ColorOS17-S20.zip
```

Esperado:

```text
7 287 911 598 bytes
e805fea26ec40ed47ff9e3294f02f8aa8f0110fc0c8c8fc66f33863710b3b495  ColorOS17-S20.zip
ad52dc8a633e540dd13da7a6574a806d  ColorOS17-S20.zip
```

Si `sha256sum` o `md5sum` no existen en su TWRP, compruebe el zip en el PC y
cópielo de nuevo tras una diferencia. Una descarga truncada es la causa más
frecuente de un fallo de instalación.

## 4. Qué escribe y qué no escribe el instalador

El zip contiene un instalador shell
(`META-INF/com/google/android/update-binary`) que TWRP ejecuta directamente.
Hace esto, en orden:

1. Comprueba el modelo (`SM-G980F` o `SM-G981B`, dispositivo `x1s`). Un modelo
   incorrecto se detiene con **E3004** antes de escribir nada.
2. Localiza el zip y lee `FLASH-INFO.txt` y el índice del zip.
3. Hace copia de seguridad de **`boot`** y **`dtbo`** en
   **`/sdcard/ColorOS17-backup/`** (`boot.img`, `dtbo.img`). Si `/sdcard` no
   está montado, usa `/tmp/ColorOS17-backup/`, que está en RAM y **se pierde
   al reiniciar**.
4. Ejecuta `check-super.sh`: tamaño real de la partición `super`
   (9 437 184 000 bytes), tamaño de `super.img` en el zip (9 382 658 048
   bytes), campos de versión y tabla liblp de `super.img` (13 particiones
   lógicas en `group_basic`). No se escribe nada si falla una comprobación.
5. Escribe `super.img` de una pasada en `/dev/block/by-name/super`, relee los
   primeros 9 382 658 048 bytes y compara el SHA-256 con `images.sha256`.
6. Escribe `boot.img` y `dtbo.img`, los relee y compara sus SHA-256.
7. Registra cada paso en **`/tmp/recovery.log`** y en la pantalla de TWRP.

El zip escribe **solo `super`, `boot` y `dtbo`**. **No** escribe `vbmeta`,
`metadata`, `userdata`, `bootloader`, `recovery`, `modem`, `misc`, `persist`,
`EFS`, `param` ni ninguna otra partición. No instala bootloader, recovery ni
Magisk.

## 5. Copias de seguridad: qué cubren y qué no

### Guardado por el instalador

- `/sdcard/ColorOS17-backup/boot.img` — su imagen de boot actual.
- `/sdcard/ColorOS17-backup/dtbo.img` — su tabla DTBO actual.

El registro muestra el tamaño y el SHA-256 de cada archivo. Guarde una copia de
esta carpeta en la microSD o en el PC antes de reiniciar. Si el registro dice
`backup folder: /tmp/ColorOS17-backup`, la copia es temporal: cópiela a
`/sdcard` o extráigala con adb **antes de reiniciar**.

### Qué cubre una copia/restauración TWRP

- Una **copia Nandroid de TWRP** cubre solo las particiones que seleccione y
  que TWRP pueda leer (normalmente `Boot`, `Dtbo`, `Data` si el descifrado
  funciona, y system/vendor/product/odm lógicas solo si su TWRP las admite).
  No sustituye a un firmware original.
- Restaurar `boot` y `dtbo` con TWRP **no restaura `super`**. Este zip
  sobrescribe `super` y su tabla liblp de 13 particiones. Restaurar solo
  `boot`+`dtbo` deja el `super` de ColorOS; el teléfono no vuelve a Samsung
  original.
- El instalador **no guarda `super`, `userdata`, `metadata`, `vbmeta`,
  `modem`, `EFS`, `persist`, `bootloader` ni `recovery`**.
- **Antes de flashear**, copie fotos y archivos personales al PC. Guarde lo
  importante de `/sdcard` y de las aplicaciones mientras el sistema anterior
  aún arranque, o haga una copia TWRP cuya restauración haya probado.

## 6. Format Data obligatorio antes del primer arranque

ColorOS 17 no puede reutilizar datos antiguos de Android/Samsung: el sistema de
archivos, las claves de cifrado y `metadata` pertenecen al sistema anterior.
Sin un `/data` limpio, el teléfono puede quedar en bucle por errores de
cifrado, no montar `/data` o detenerse antes del asistente de configuración.

En TWRP: **Wipe > Format Data > escriba `yes` > confirme**. Espere a `Done`.

**Qué borra Format Data:**

- todo `/data`, incluido el **almacenamiento interno `/sdcard`**: fotos,
  descargas, archivos de WhatsApp/Telegram, datos de aplicaciones,
  bloqueo/PIN/huellas;
- copias TWRP, registros y el zip si están en el almacenamiento interno.

**Qué no borra:** la microSD, la tarjeta SIM, las particiones `boot`, `dtbo` y
`super`, y su instalación de TWRP.

**El orden importa:**

1. Guarde el zip y sus archivos importantes en la **microSD** o en el PC.
2. **Format Data primero.**
3. Luego instale el zip. La copia `/sdcard/ColorOS17-backup/` se crea
   **después** de Format Data, así que se conserva. Si hace Format Data
   *después* de instalar, borrará esa copia.

Si el zip está solo en el almacenamiento interno, cópielo primero al PC, haga
Format Data y vuelva a copiarlo a `/sdcard` (MTP de TWRP o
`adb push ColorOS17-S20.zip /sdcard/`) antes de instalar. Si TWRP muestra
`Failed to mount '/data'` antes de formatear, es normal con datos cifrados
antiguos; Format Data lo resuelve.

## 7. Instalación paso a paso en TWRP

1. Copie el zip verificado a la microSD (recomendado) o a `/sdcard` después de
   Format Data. Guarde la copia en el PC.
2. Arranque en TWRP: apague el teléfono y mantenga **Volumen Arriba + Power**
   hasta que aparezca TWRP. Si arranca Android, apague y reintente.
3. Opcional: en la **Terminal** de TWRP, verifique el zip con `sha256sum` y
   `md5sum` (sección 3).
4. **Wipe > Format Data**, escriba `yes`, confirme, espere `Done`.
5. **Install > seleccione `ColorOS17-S20.zip` > deslice para confirmar.**
6. Observe la salida. Una instalación correcta muestra, en orden:
   - el modelo (`SM-G980F` o `SM-G981B`, dispositivo `x1s`);
   - `FLASH-INFO: format 1 version v1, super partition 9437184000 bytes,
     super.img 9382658048 bytes`;
   - `backup of boot and dtbo to /sdcard/ColorOS17-backup` y
     `backup done`;
   - `super size check: ok ...`;
   - `super written and read back`, `read back ok: super`;
   - `read back ok: boot` y `read back ok: dtbo`;
   - `done: super, boot and dtbo are written and read back`.

   Si aparece **`ABORT`**, **`REFUSED`** o **`E1002`/`E1100`**, deténgase. No
   reinicie. Lea `/tmp/recovery.log` y la sección 9.
7. **Guarde el registro antes de salir de TWRP.** En la Terminal de TWRP:

   ```sh
   mkdir -p /sdcard/ColorOS17-backup
   cp /tmp/recovery.log /sdcard/ColorOS17-backup/recovery.log
   cp -r /sdcard/ColorOS17-backup /external_sd/ 2>/dev/null || true
   ```

   O desde el PC: `adb pull /tmp/recovery.log` y
   `adb pull /sdcard/ColorOS17-backup`. `/tmp` está en RAM: el registro se
   pierde al reiniciar.
8. Si TWRP ofrece instalar la app TWRP o root, **rechace**; este zip no los
   instala ni los necesita.
9. **Reboot > System.**

## 8. Primer arranque

Espere **hasta 15 minutos** en el primer arranque. El teléfono puede vibrar,
mostrar el logo o una pantalla negra, calentarse y reiniciarse solo una o dos
veces. No pulse botones ni quite la batería durante ese tiempo. Mantenga el
teléfono en el cargador.

Esperado en la v1: cuando Android arranca, puede aparecer un diálogo no
bloqueante **«There's an internal problem with your device. Contact your
manufacturer for details.»**. Es el mensaje VINTF cosmético descrito en
[`ROUTE.md`](ROUTE.md). Pulse OK y continúe. Se corregirá en la próxima
versión, no en la v1.

Si nada cambia tras 15–20 minutos, o el teléfono queda en bucle en el logo,
siga [`FIRST-BOOT-CHECK.md`](FIRST-BOOT-CHECK.md) y recoja los registros antes
de volver a flashear.

## 9. Errores posibles y su causa

Lea primero **`/tmp/recovery.log`**. Se vacía al inicio de cada instalación y
se pierde al reiniciar; cópielo a `/sdcard/ColorOS17-backup/recovery.log` o
extráigalo con adb antes de reiniciar. **No formatee datos ni borre el
almacenamiento interno después de instalar si quiere conservar la copia y el
registro.**

| Mensaje / código | Significado | Solución |
|---|---|---|
| **E3004** | Modelo incorrecto (`ro.boot.em.model` no es `SM-G980F`/`SM-G981B` y el dispositivo no es `x1s`). No se escribió nada. | Use solo un Galaxy S20 SM-G981B o SM-G980F. No modifique el zip. |
| **E3003** | No se encontró un zip legible con `super.img` (`ZIPFILE` vacío o ilegible). | Ponga el zip en `/sdcard` o `/external_sd`; selecciónelo con **Install** de TWRP; compruebe que el almacenamiento esté montado. La búsqueda de respaldo no incluye USB OTG. |
| **check-super código 10** | La partición `super` es demasiado pequeña para la imagen de 9 382 658 048 bytes (registro: `TOO SMALL`). | Teléfono/variante incorrecto o tabla de particiones cambiada. Restaure el firmware original con Odin. |
| **check-super código 11** | No existe `/dev/block/by-name/super` (registro: `no /dev/block/by-name/super on this phone`). | No es un `x1s`, o tabla de particiones rota. Deténgase; restaure el firmware original. |
| **check-super código 12** | No se puede leer el tamaño de la partición `super`. | Reintente en TWRP; si se repite, restaure el firmware original. |
| **check-super código 13** | `FLASH-INFO.txt` ausente, vacío, inválido o formato no admitido, o zip ilegible. | Zip corrupto, truncado o archivo incorrecto. Verifique tamaño y SHA-256/MD5 y vuelva a descargar. |
| **check-super código 14** | Tamaño incoherente: el `super` real no tiene 9 437 184 000 bytes, o el tamaño de `super.img` difiere de `FLASH-INFO.txt` (registro: `FLASH-INFO SUPER_PARTITION is ...`, `the real super partition is ...`, `super.img in the zip is ...`). | Vuelva a descargar el zip v1 correcto; compruebe el modelo. Si la partición real difiere, restaure el firmware original. |
| **check-super código 15** | La tabla liblp de `super.img` no se puede leer o no coincide con `FLASH-INFO.txt` (grupo, nombres o tamaños de las 13 particiones). | `super.img` corrupto/truncado o imagen incorrecta. Vuelva a descargar y verifique el hash; no flashee otras imágenes. |
| **E1002** + **REFUSED código 3** | `check-super.sh` rechazó el zip antes de escribir. El registro contiene el motivo y el código 10–15 anterior. | Lea el registro, corrija la causa, reintente. No se escribió nada. |
| **Fallo liblp / código install-logical 49** | Tabla liblp ilegible o distinta de `FLASH-INFO.txt`. No se escribió nada. | Igual que check-super 15: zip corrupto o imagen incorrecta; vuelva a descargar. |
| **install-logical código 48** | Tamaños de FLASH-INFO distintos del `super` real o de la entrada del zip. | Verifique el tamaño real de `super` (9 437 184 000) y el zip v1; vuelva a descargar si hace falta. |
| **install-logical código 47** | `FLASH-INFO.txt` inválido/incompleto. | Zip corrupto; vuelva a descargar la v1. |
| **install-logical código 42** | No hay dispositivo de bloque `super` en este teléfono. | Teléfono incorrecto o tabla rota; use el firmware original. |
| **install-logical código 43** | No se puede leer el tamaño de `super`. | Reintente TWRP / restaure el firmware original. |
| **install-logical código 44** | `super.img` es mayor que la partición `super`. | Dispositivo/tabla incorrectos; deténgase y restaure el firmware original. |
| **install-logical código 45** | Falló la escritura de `super.img` (error de E/S, corte, eMMC). | Reintente una vez con el teléfono cargado y sin moverse; lea el registro. |
| **install-logical código 46** | El SHA-256 releído de `super` difiere tras escribir. | Flash fallido o problema de almacenamiento. No arranque ColorOS; restaure el firmware original o la ROM anterior. |
| **E5001 / E5002 / código 39** | Falló la copia de `boot` o `dtbo`. No se escribió nada. | Compruebe espacio y montaje de `/sdcard` o `/tmp`; reintente. |
| **E1001 / código 36 / 37** | `boot.img` o `dtbo.img` ausente (E1001), escritura fallida (36) o hash releído distinto (37). | Vuelva a descargar/verificar el zip; reintente. Si 37 se repite, restaure la copia boot/dtbo y el firmware original. |
| **E1004** | Falta `FLASH-INFO.txt` o una entrada, o es incoherente; no se escribió nada. | Zip corrupto; verifique tamaño y hash. |
| **Zip corrupto** | Hash distinto en PC/TWRP, error CRC de unzip, E3003/E1004/check-super 13. | Borre el archivo, vuelva a descargar desde el enlace GoFile, verifique tamaño y ambos hashes, copie de nuevo. |
| **Fallo de montaje en TWRP** | `Failed to mount '/data'` antes de Format Data es normal con datos cifrados antiguos. `Failed to mount '/sdcard'` o tarjeta externa: la copia pasa a `/tmp/ColorOS17-backup` (se pierde al reiniciar) y el zip puede faltar (E3003). TWRP puede avisar que no monta `system`/`vendor`: el instalador escribe dispositivos de bloque en bruto y no necesita esos montajes. | Haga Format Data; guarde zip/copia en una microSD montada o copie `/tmp/ColorOS17-backup` antes de reiniciar. No dependa del botón «Mount system» de TWRP. |
| **El teléfono arranca la ROM anterior / error tras reiniciar** | Puede que la instalación se detuviera antes de escribir; consulte `/tmp/recovery.log`. | Recoja registros; siga la sección 10 (volver atrás). |

## 10. Volver atrás

Restaurar solo `boot` y `dtbo` **no basta** para deshacer el flash, porque
`super` fue sobrescrito.

Opción A — restaurar su copia y un `super` conocido:

1. En TWRP, restaure su copia de `boot` y `dtbo` desde
   `/sdcard/ColorOS17-backup/`:
   - Ejemplo en Terminal:
     `dd if=/sdcard/ColorOS17-backup/boot.img of=/dev/block/by-name/boot bs=1M`
     `dd if=/sdcard/ColorOS17-backup/dtbo.img of=/dev/block/by-name/dtbo bs=1M`
   - O **Install Image** > `boot.img` > **Boot**, luego `dtbo.img` > **Dtbo**.
2. Restaure el `super` antiguo: flashee el firmware Samsung original completo
   para su modelo exacto con Odin, o restaure un `super.img` que haya guardado
   usted, o flashee una ROM anterior funcional como **`originos7-s20` v10** en
   TWRP.
3. **Format Data** después de cambiar de ROM y reinicie.

Opción B — volver al stock completo: flashee el firmware Samsung Android 11
para SM-G981B o SM-G980F con Odin; restaura `super`, `boot`, `dtbo` y las
demás particiones originales. Borra sus datos. Use solo el firmware de su
modelo exacto. Tras un flash Odin stock, puede que haya que reinstalar TWRP.

Qué cubre una restauración TWRP y qué no: una copia TWRP restaura solo las
particiones seleccionadas y guardadas (por ejemplo `Boot`, `Dtbo`, `Data`, o
las particiones lógicas si TWRP las admitía). **No** restaura la tabla `super`
antigua, `metadata`, `vbmeta`, `modem`, `EFS`, `persist` ni `bootloader` salvo
que se hayan guardado explícitamente y sean escribibles. La copia del
instalador (`ColorOS17-backup`) contiene **solo `boot.img` y `dtbo.img`**.

## 11. Qué está en la v1 y qué no

Ya en la **v1**:

- `/system/apex/com.android.vndk.v30.apex` (APEX VNDK 30) y
  `ro.vndk.version=30` en el vendor Samsung;
- el mapeo SELinux **30.0** en `/system/etc/selinux/mapping/30.0.cil` y
  `30.0.compat.cil`; la política compila fuera del teléfono con los argumentos
  de `init` de Android 17 (solo comprobación estática, véase
  [`ROUTE.md`](ROUTE.md));
- matriz VINTF vacía `level="4"` en
  `/system/etc/vintf/compatibility_matrix.4.xml`;
- branding **for x1s by tt:@flobrg59** en `system/build.prop`
  (`ro.build.display.id` y `ro.build.display.id.show`).

**No** en la **v1**:

- la corrección VINTF cosmética `hw/vintf/fix-vintf-check.sh` (añade
  `<sepolicy-version>30.0</sepolicy-version>` y `<vendor-ndk>30</vendor-ndk>`).
  La v1 registra un error VINTF y muestra el diálogo no bloqueante «internal
  problem». La corrección se incluirá en la próxima versión; no bloquea el
  arranque.

## 12. Después del primer arranque

Si Android arranca, use [`FIRST-BOOT-CHECK.md`](FIRST-BOOT-CHECK.md) para las
comprobaciones: branding en About phone, cámara, huella, red/llamadas y FOD.
No declare una función como operativa hasta verla funcionar en el teléfono. No
publique IMEI, número de serie ni capturas personales.

## Enlaces

- [Descarga y campos del paquete](DOWNLOAD.md)
- [Comprobaciones del primer arranque y registros](FIRST-BOOT-CHECK.md)
- [Estado: probado / no probado, probabilidad de arranque](ROUTE.md)
- [Estado del proyecto](STATE.md)
- [Notas de versión v1](../releases/RELEASE_NOTES.md)
- [English](INSTALL.md) · [Français](INSTALL.fr.md)
