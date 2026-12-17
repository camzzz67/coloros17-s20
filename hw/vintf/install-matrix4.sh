#!/bin/sh
# Installe ou retire compatibility_matrix.4.xml dans un arbre system déjà extrait.
#
#   sh hw/vintf/install-matrix4.sh check  --tree <arbre>
#   sh hw/vintf/install-matrix4.sh apply  --tree <arbre>
#   sh hw/vintf/install-matrix4.sh revert --tree <arbre>
#
# L'arbre peut être la racine EROFS extraite (contenant system/) ou la racine
# de la partition system (contenant etc/vintf/). Aucun fichier n'est touché
# par --check ; --apply est idempotent ; --revert ne retire que notre copie.
# Ne fonctionne pas sur une image EROFS : passer par l'arbre avant gravure.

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

HERE=$(cd "$(dirname "$0")" && pwd)
SRC="$HERE/compatibility_matrix.4.xml"
NAME=compatibility_matrix.4.xml
REL=etc/vintf/$NAME

say() { echo "$*"; }
die() { echo "ERREUR: $*" >&2; exit 2; }

case "$MODE" in check|apply|revert) ;; *) die "usage: $0 check|apply|revert --tree <arbre>" ;; esac
[ -n "$TREE" ] || die "--tree manquant"
[ -d "$TREE" ] || die "pas un répertoire: $TREE"
[ -f "$SRC" ] || die "source absente: $SRC"

if [ -d "$TREE/system" ]; then
    DEST="$TREE/system/$REL"
else
    DEST="$TREE/$REL"
fi
WANT=$(sha256sum "$SRC" | cut -d' ' -f1)

have() {
    [ -f "$DEST" ] && sha256sum "$DEST" | cut -d' ' -f1
}

STATE=absent
if [ -f "$DEST" ]; then
    H=$(have)
    if [ "$H" = "$WANT" ]; then STATE=ours; else STATE=other; fi
fi

case "$MODE" in
    check)
        case "$STATE" in
            absent) echo "$NAME: absent (attendu $WANT)"; exit 1 ;;
            ours)   echo "$NAME: présent, identique ($WANT)"; exit 0 ;;
            other)  echo "$NAME: DIFFERENT ($H) — refusé"; exit 2 ;;
        esac
        ;;
    apply)
        case "$STATE" in
            ours)  echo "$NAME: déjà en place" ;;
            other) die "$DEST contient un autre fichier ($H)" ;;
            absent)
                mkdir -p "$(dirname "$DEST")"
                cp "$SRC" "$DEST"
                chmod 0644 "$DEST"
                [ "$(have)" = "$WANT" ] || die "écriture incorrecte: $DEST"
                echo "$NAME: installé dans $DEST"
                ;;
        esac
        ;;
    revert)
        case "$STATE" in
            absent) echo "$NAME: déjà absent"; exit 1 ;;
            other)  die "$DEST contient un autre fichier ($H) — non retiré" ;;
            ours)   rm -f "$DEST"; echo "$NAME: retiré de $DEST" ;;
        esac
        ;;
esac
exit 0
