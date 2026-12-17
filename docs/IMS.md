# c. Téléphonie / IMS : les 13 permissions et VoLTE Samsung

## 1. Décisions sur les 13 permissions conservées

Détail et preuves : `reports/ims-permissions-13.tsv`.
**9 gardées, 4 retirées.**

### Gardées (9)

| Permission | Raison |
|---|---|
| `/system/etc/permissions/platform-oplus.xml` | Mappe la permission `com.oplus.permission.ai.AI_PATH_READ_WRITE` sur le gid `system_ai` ; fichier système Oplus léger, sans dépendance HAL ; retirer casserait les apps Oplus qui lisent ce gid. |
| `/system/etc/permissions/privapp-permissions-oplus.xml` | Liste blanche privapp de **73 packages** Oplus (dont apps système restantes) ; sans elle, les apps privées Oplus perdent leurs permissions ou le boot logue des erreurs CTS. |
| `/product/etc/permissions/UimGba.xml` | Déclare `uimgbalibrary.jar` (8 394 B) présent dans `/product/framework` ; nécessaire à UIM GBA (GSMA) si utilisé. |
| `/product/etc/permissions/UimGbaManager.xml` | Déclare `uimgbamanagerlibrary.jar` (7 142 B) présent, dépend de UimGba gardé. |
| `/product/etc/permissions/com.android.imsserviceentitlement.xml` | Donne `READ_PRIVILEGED_PHONE_STATE` et `MODIFY_PHONE_STATE` à `ImsServiceEntitlement.apk` (6,8 Mo) présent dans `my_region/priv-app` ; utile pour le provisionnement IMS/VoLTE. |
| `/product/etc/permissions/ims_ext_common.xml` | Déclare `ims-ext-common.jar` (205 998 B) présent ; bibliothèque commune IMS. |
| `/system_ext/etc/permissions/android.hardware.telephony.gsm.xml` | Déclare les features GSM/telecom/radio/subscription/calling/data/messaging ; nécessaire pour que le framework expose la téléphonie. |
| `/system_ext/etc/permissions/android.hardware.telephony.ims.xml` | Déclare `android.hardware.telephony.ims` ; garde la feature IMS. Sans stack IMS elle ne bloque pas le boot, elle signale juste la capacité. |
| `/system_ext/etc/permissions/com.android.carrierconfig.xml` | Permissions privées de `com.android.carrierconfig` (`CarrierConfig.apk`, 308 591 B, présent) : `READ_PRIVILEGED_PHONE_STATE`, `MODIFY_PHONE_STATE`, `WRITE_SECURE_SETTINGS` ; indispensable au RRO CarrierConfig FR. |

### Retirées (4)

| Permission | Raison |
|---|---|
| `/product/etc/permissions/UimService.xml` | Déclare `uimservicelibrary.jar` avec `dependency="qti-telephony-hidl-wrapper-prd"`, mais le XML de cette dépendance (`/product/etc/permissions/qti_telephony_hidl_wrapper_prd.xml`) a été retiré à la neutralisation (HAL QTI absent) ; la bibliothèque ne se charge pas. De plus le service UIM dépend d'un HAL QTI UIM absent du vendor Samsung. |
| `/product/etc/permissions/lpa.xml` | Déclare `uimlpalibrary.jar` `/product/framework/uimlpalibrary.jar` : **absent** de l'OTA (vérifié). XML mort, à retirer. |
| `/system_ext/etc/permissions/vendor.qti.imsdatachannel.xml` | Dépend de la stack QTI IMS data channel et de HAL QTI absents du vendor Samsung ; le jar existe mais le service QTI n'est pas supporté. |
| `/system_ext/etc/permissions/vendor.qti.imsdcservice.xml` | Même stack QTI `imsdcservice` (data channel) sans HAL QTI côté Samsung ; à retirer. |

## 2. Inventaire IMS mesuré

- Jars dans `/product/framework` : `uimgbalibrary.jar` 8 394 B,
  `uimgbamanagerlibrary.jar` 7 142 B, `uimservicelibrary.jar` 104 898 B,
  `ims-ext-common.jar` 205 998 B, `qti-telephony-hidl-wrapper-prd.jar`
  29 978 B (XML de lib retiré), `qti-telephony-utils-prd.jar` absent ;
  **`uimlpalibrary.jar` absent**.
- Jars `/system_ext/framework` : `vendor.qti.imsdatachannel.jar` 66 634 B,
  `vendor.qti.ims.datachannelservice-V3-java.jar` 70 344 B (stack QTI data
  channel).
- Apps : `CarrierConfig.apk` 308 591 B, `ImsServiceEntitlement.apk`
  6 793 924 B, `ImsDataChannelService.apk` 139 678 B, `uimgbaservice.apk`
  29 086 B, `uimremoteclient.apk` 127 264 B, `uimremoteserver.apk`
  114 976 B, `EuiccGoogle`, `GoogleDialer`, `Messages`, `PhoneManager`.
- Vendor Samsung radio : HIDL `android.hardware.radio@1.5` (slot1/slot2),
  `radio.config@1.1`, `ISap@1.2`, `vendor.samsung.hardware.radio@2.2`,
  bridge et channel. ColorOS garde les bibliothèques HIDL radio 1.0–1.6,
  `deprecated@1.0`, `config@1.0`, `radio-V2-ndk` dans `/system/lib64`, mais
  sa FCM 202604 exige l'AIDL radio : sans la matrice niveau 4 vide, c'est un
  écart VINTF ; avec elle, le vérificateur ne l'exige plus mais le framework
  doit parler au HIDL Samsung via le bridge `sehradiomanager`.
- Aucune stack IMS Samsung/AOSP enregistrée comme `ImsService` radio
  (MMTEL/RCS) mesurée dans ColorOS : `ImsServiceEntitlement` et
  `ImsDataChannelService` ne remplacent pas cette stack.

## 3. Ce qu'il faut pour garder IMS / VoLTE Samsung

1. **Stack IMS (blocage principal)** : intégrer un `ImsService`
   (AOSP/Lineage ou Samsung) avec `BIND_IMS_SERVICE`, rôles téléphonie,
   `config_ims_*` et le bridge `vendor.samsung.hardware.radio@2.2::ISehRadio`
   / `sehradiomanager` vers le RIL Samsung ; ajouter les permissions
   framework et règles SELinux associées. **Non fourni ici.**
2. **CarrierConfig FR** : source RRO prête `hw/ims/carrierconfig/` (Orange,
   SFR, Bouygues, Free ; `carrier_volte_available_bool=true`, WFC/VT=false).
   À compiler avec `aapt2` puis placer dans `/system_ext/overlay` ou
   `/product/overlay` ; non compilée ici (`aapt2` absent). Cible
   `com.android.carrierconfig` correspond à `CarrierConfig.apk`.
3. **APN** : fragment `hw/ims/apns/apns-conf-fr.xml` à fusionner dans
   `/product/etc/apns-conf.xml` (ne pas remplacer), MMS non devinés.
4. **Props radio** : `hw/ims/props/10-ims-port.prop` ne contient **aucune
   prop active** ; candidats commentés (nombre de slots, RAT) à n'activer
   qu'après preuve. Jamais dans un `system.prop` : vendor/odm ou resetprop.
5. **SELinux** : `hw/ims/sepolicy/radio_vendor.te`, règles candidates toutes
   commentées, noms de types Samsung non vérifiés ; ajouter seulement sur
   déni `avc`.
6. **Vérification** : aucun test data/appel/SMS/VoLTE n'est fait dans ce tour.
   Sans stack IMS, ne pas annoncer VoLTE fonctionnel.
