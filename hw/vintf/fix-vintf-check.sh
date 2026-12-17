#!/bin/sh
# Corrige les deux échecs VINTF statiques de la v1 dans un arbre system extrait.
#
#   sh hw/vintf/fix-vintf-check.sh check  --tree <arbre>
#   sh hw/vintf/fix-vintf-check.sh apply  --tree <arbre>
#   sh hw/vintf/fix-vintf-check.sh revert --tree <arbre>
#
# Deux modifications, idempotentes :
#   1. etc/vintf/compatibility_matrix.device.xml : ajoute
#      <sepolicy-version>30.0</sepolicy-version> dans <sepolicy>.
#      Cette matrice ColorOS sans level est fusionnée au niveau 4 du vendor
#      (combine() remplit level=4) ; sa liste SELinux 31.0..202604 refusait
#      le manifeste vendor Samsung (sepolicy 30.0).
#   2. etc/vintf/manifest.xml : ajoute <vendor-ndk><version>30</version>
#      </vendor-ndk> avant <system-sdk>. Le manifeste framework ColorOS 17
#      ne déclare aucun vendor-ndk ; la matrice device Samsung exige 30.
#
# L'arbre peut être la racine EROFS extraite (contenant system/) ou la racine
# de la partition system (contenant etc/vintf/). Ne modifie pas une image EROFS.
# Non testé sur téléphone ; aucun boot n'est prouvé par ce script.

set -eu

MODE=${1:-}
shift || true
TREE=
while [ $# -gt 0 ]; do
    case "$1" in
        --tree) TREE=${2:-}; shift 2 ;;
        *) echo "argument inconnu: $1" >&2; exit 2 ;;
    esac
done

[ -n "$TREE" ] || { echo "ERREUR: --tree manquant" >&2; exit 2; }
[ -d "$TREE" ] || { echo "ERREUR: pas un répertoire: $TREE" >&2; exit 2; }
case "$MODE" in check|apply|revert) ;; *) echo "usage: $0 check|apply|revert --tree <arbre>" >&2; exit 2 ;; esac

if [ -d "$TREE/system/etc/vintf" ]; then
    BASE="$TREE/system"
elif [ -d "$TREE/etc/vintf" ]; then
    BASE="$TREE"
else
    echo "ERREUR: etc/vintf introuvable sous $TREE" >&2
    exit 2
fi

python3 - "$MODE" "$BASE" <<'PY'
import hashlib
import os
import stat
import sys
import xml.etree.ElementTree as ET

mode, base = sys.argv[1], sys.argv[2]
matrix = os.path.join(base, "etc/vintf/compatibility_matrix.device.xml")
manifest = os.path.join(base, "etc/vintf/manifest.xml")

EXP_SEPOLICY = "        <sepolicy-version>30.0</sepolicy-version>\n"
ANCHOR_SEPOLICY = "        <kernel-sepolicy-version>30</kernel-sepolicy-version>\n"
VNDK_BLOCK = "    <vendor-ndk>\n        <version>30</version>\n    </vendor-ndk>\n"
ANCHOR_SSDK = "    <system-sdk>\n"

for path in (matrix, manifest):
    if not os.path.isfile(path):
        sys.exit("ERREUR: fichier absent: %s" % path)


def read(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def fixed_matrix(text):
    return EXP_SEPOLICY in text


def fixed_manifest(text):
    return "<vendor-ndk>" in text and "<version>30</version>" in text.split("<vendor-ndk>", 1)[1].split("</vendor-ndk>", 1)[0]


def apply_matrix(text):
    if fixed_matrix(text):
        return text
    if text.count(ANCHOR_SEPOLICY) != 1:
        sys.exit("ERREUR: ancre <kernel-sepolicy-version>30</kernel-sepolicy-version> absente ou multiple dans compatibility_matrix.device.xml")
    return text.replace(ANCHOR_SEPOLICY, ANCHOR_SEPOLICY + EXP_SEPOLICY, 1)


def revert_matrix(text):
    return text.replace(EXP_SEPOLICY, "", 1)


def apply_manifest(text):
    if fixed_manifest(text):
        return text
    if text.count(ANCHOR_SSDK) != 1:
        sys.exit("ERREUR: ancre <system-sdk> absente ou multiple dans manifest.xml")
    return text.replace(ANCHOR_SSDK, VNDK_BLOCK + ANCHOR_SSDK, 1)


def revert_manifest(text):
    return text.replace(VNDK_BLOCK, "", 1)


m0, f0 = read(matrix), read(manifest)
state = (fixed_matrix(m0), fixed_manifest(f0))

if mode == "check":
    if state == (True, True):
        print("VINTF fixes: presents (sepolicy 30.0=%s, vendor-ndk 30=%s)" % state)
        sys.exit(0)
    print("VINTF fixes: absents (sepolicy 30.0=%s, vendor-ndk 30=%s)" % state)
    sys.exit(1)

if mode == "revert":
    m1 = revert_matrix(m0)
    f1 = revert_manifest(f0)
else:  # apply
    m1 = apply_matrix(m0)
    f1 = apply_manifest(f0)

# Validité XML avant d'écrire
for path, text in ((matrix, m1), (manifest, f1)):
    try:
        ET.fromstring(text)
    except ET.ParseError as e:
        sys.exit("ERREUR: XML invalide après édition de %s: %s" % (path, e))

for path, before, after in ((matrix, m0, m1), (manifest, f0, f1)):
    if after != before:
        st = os.stat(path)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(after)
        os.chmod(tmp, stat.S_IMODE(st.st_mode))
        os.replace(tmp, path)
        print("%s: modifie (%s -> %s)" % (path, hashlib.sha256(before.encode()).hexdigest()[:12], hashlib.sha256(after.encode()).hexdigest()[:12]))
    else:
        print("%s: inchange" % path)

# Contrôle final
m2, f2 = read(matrix), read(manifest)
if mode == "apply":
    if not (fixed_matrix(m2) and fixed_manifest(f2)):
        sys.exit("ERREUR: controle final: modification absente")
else:
    if fixed_matrix(m2) or fixed_manifest(f2):
        sys.exit("ERREUR: controle final: marqueur encore present")
print("OK (%s)" % mode)
PY
