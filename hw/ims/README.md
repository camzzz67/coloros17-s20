# Téléphonie / IMS : état et préparation VoLTE Samsung

## Constat statique (ColorOS 17 + vendor Samsung x1s API 30)

- Les 13 permissions IMS conservées sont tranchées dans
  `reports/ims-permissions-13.tsv` : **9 gardées, 4 retirées**.
  - Gardées : `platform-oplus.xml`, `privapp-permissions-oplus.xml`,
    `UimGba.xml`, `UimGbaManager.xml`,
    `com.android.imsserviceentitlement.xml`, `ims_ext_common.xml`,
    `android.hardware.telephony.gsm.xml`, `android.hardware.telephony.ims.xml`,
    `com.android.carrierconfig.xml`.
  - Retirées : `UimService.xml` (dépend de `uimlpalibrary.jar` absent et d'un
    HAL UIM QTI absent), `lpa.xml` (jar cible absent),
    `vendor.qti.imsdatachannel.xml` et `vendor.qti.imsdcservice.xml` (stack
    QTI IMS data channel, HAL QTI absent du vendor Samsung).
- Jars encore présents dans `/product/framework` : `uimgbalibrary.jar`,
  `uimgbamanagerlibrary.jar`, `uimservicelibrary.jar`, `ims-ext-common.jar`,
  `vendor.qti.imsdatachannel.jar`,
  `vendor.qti.ims.datachannelservice-V3-java.jar` ; `uimlpalibrary.jar` absent.
  `qti-telephony-hidl-wrapper-prd.jar` existe mais son XML
  `UimService.xml` est retiré.
- Apps : `CarrierConfig.apk` (system_ext), `ImsServiceEntitlement.apk`
  (my_region, 6,8 Mo), `ImsDataChannelService.apk`, `EuiccGoogle`,
  `GoogleDialer`, `Messages`. **Aucune stack IMS Samsung/AOSP complète**
  (`ImsService` enregistrant `MMTEL`/`RCS` via `ImsServiceEntitlement` n'est
  pas équivalente à un service IMS radio).
- Vendor Samsung radio : HIDL `android.hardware.radio@1.5` (slot1/2),
  `radio.config@1.1`, `ISap@1.2`, `vendor.samsung.hardware.radio@2.2`,
  bridge et channel. ColorOS 17 garde dans `/system/lib64` les bibliothèques
  HIDL radio 1.0–1.6, `deprecated@1.0`, `config@1.0` et `radio-V2-ndk`, mais
  sa matrice FCM 202604 demande l'AIDL radio : sans matrice niveau 4 vide,
  c'est un écart VINTF ; avec la matrice niveau 4, l'AIDL radio n'est plus
  exigé par le vérificateur mais le framework doit tout de même parler au
  HIDL Samsung (bridge `sehradiomanager`).
- Feature `android.hardware.telephony.ims` conservée : ne bloque pas le boot ;
  sans stack IMS elle laisse simplement VoLTE/VoWiFi indisponibles.

## Ce qu'il faut pour garder IMS / VoLTE Samsung

1. **Stack IMS** : intégrer un service IMS complet (AOSP/Lineage ou Samsung)
   enregistré comme `android.telephony.ims.ImsService` et utiliser le bridge
   `vendor.samsung.hardware.radio@2.2::ISehRadio` / `sehradiomanager` pour
   l'enregistrement IMS sur le RIL Samsung ; ajouter les permissions
   `android.permission.BIND_IMS_SERVICE` / rôles téléphonie et vérifier les
   `config_*` framework. **Non fourni ici** : c'est le vrai blocage VoLTE.
2. **CarrierConfig RRO France** : source prête dans `carrierconfig/`
   (`carrier_volte_available_bool=true`, etc.). À compiler avec `aapt2` puis
   placer dans `/system_ext/overlay` ou `/product/overlay` ; non compilée ici
   (`aapt2` absent). La cible `com.android.carrierconfig` correspond au
   paquet `CarrierConfig.apk` présent dans ColorOS.
3. **APN** : fragment `apns/apns-conf-fr.xml` (données seulement, MMS non
   devinés) à fusionner dans le fichier APN ColorOS existant, pas à remplacer.
4. **Props radio** : `props/10-ims-port.prop` ne contient **aucune prop
   active** ; candidats commentés (slots SIM, réseau par défaut). Ne jamais
   mettre ces props dans un `system.prop` : elles vont dans le vendor/odm ou
   via resetprop après preuve.
5. **SELinux** : `sepolicy/radio_vendor.te` liste des règles candidates
   **toutes commentées** ; les noms de types Samsung ne sont pas vérifiés sur
   ce vendor, ajouter seulement sur déni `avc` réel.
6. **Vérification** : aucun test radio, appel, SMS, data ou VoLTE n'a été fait
   dans ce tour. Sans stack IMS, ne pas annoncer VoLTE fonctionnel.

Provenance : ces sources viennent de `camzzz67/originos7-s20`
(`hw/ims/`, GPL-3.0-or-later), adaptées à ColorOS 17 / x1s ; les APN et
valeurs carrier sont des données opérateurs publiques.
