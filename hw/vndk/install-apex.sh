#!/bin/sh
# Installe l'APEX VNDK 30 dans un arbre system extrait (avant gravure EROFS).
#
#   sh hw/vndk/install-apex.sh check  --tree <arbre>
#   sh hw/vndk/install-apex.sh apply  --tree <arbre> --src out/com.android.vndk.v30.apex
#   sh hw/vndk/install-apex.sh revert --tree <arbre>
#
# Cible unique : <arbre>/system/apex/com.android.vndk.v30.apex
# (ou <arbre>/apex/... si l'arbre est la racine de la partition system).
# L'empreinte sha256 est imposée ; un APEX absent de l'arbre peut être vérifié
# avec check, et apply refuse toute source dont l'empreinte diffère.

set -eu

MODE=${1:-}
shift || true
TREE=
SRC=
while [ $# -gt 0 ]; do
    case "$1" in
        --tree) TREE=${2:-}; shift 2 ;;
        --src)  SRC=${2:-}; shift 2 ;;
        *) echo "argument inconnu: $1" >&2; exit 2 ;;
    esac
done

NAME=com.android.vndk.v30.apex
WANT=af0c5575e50d067e46bf40a732dc27abbed87c57728d761d08e0c8e9bc6eb97b

say() { echo "$*"; }
die() { echo "ERREUR: $*" >&2; exit 2; }

case "$MODE" in check|apply|revert) ;; *) die "usage: $0 check|apply|revert --tree <arbre> [--src APEX]" ;; esac
[ -n "$TREE" ] || die "--tree manquant"
[ -d "$TREE" ] || die "pas un répertoire: $TREE"

if [ -d "$TREE/system" ]; then
    DEST="$TREE/system/apex/$NAME"
else
    DEST="$TREE/apex/$NAME"
fi

have() {
    [ -f "$DEST" ] && sha256sum "$DEST" | cut -d' ' -f1
}

STATE=absent
H=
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
            ours)  echo "$NAME: déjà en place"; exit 0 ;;
            other) die "$DEST contient un autre fichier ($H)" ;;
        esac
        [ -n "$SRC" ] || die "--src APEX manquant (ou lancer hw/vndk/fetch.sh)"
        [ -f "$SRC" ] || die "source absente: $SRC"
        SH=$(sha256sum "$SRC" | cut -d' ' -f1)
        [ "$SH" = "$WANT" ] || die "empreinte source incorrecte: $SH"
        mkdir -p "$(dirname "$DEST")"
        cp "$SRC" "$DEST.tmp"
        chmod 0644 "$DEST.tmp"
        mv "$DEST.tmp" "$DEST"
        [ "$(have)" = "$WANT" ] || die "écriture incorrecte: $DEST"
        echo "$NAME: installé dans $DEST ($(wc -c < "$DEST") octets)"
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
