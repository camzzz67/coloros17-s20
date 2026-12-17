#!/bin/sh
# Remplace ro.build.display.id et ro.build.display.id.show dans tous les
# build.prop d'un arbre extrait (prochain build uniquement).
#
#   sh hw/ui/branding/apply-branding.sh check <arbre>
#   sh hw/ui/branding/apply-branding.sh apply <arbre>
#
# Ne reconstruit ni image ni zip. Ne touche qu'aux fichiers build.prop qui
# contiennent ro.build.display.id ; ajoute .show dans ces memes fichiers si
# absent. Un fichier sans ro.build.display.id est laisse intact.

set -eu

VALUE='for x1s by tt:@flobrg59'
MODE=${1:-}
TREE=${2:-}

say() { echo "$*"; }
die() { echo "ERREUR: $*" >&2; exit 2; }

case "$MODE" in check|apply) ;; *) die "usage: $0 check|apply <arbre>" ;; esac
[ -n "$TREE" ] || die "arbre manquant"
[ -d "$TREE" ] || die "pas un repertoire: $TREE"

FILES=$(find "$TREE" -type f -name build.prop 2>/dev/null | sort)
[ -n "$FILES" ] || die "aucun build.prop sous $TREE"

FOUND=0
TODO=0
CHANGED=0

while IFS= read -r f; do
    [ -n "$f" ] || continue
    grep -q '^ro\.build\.display\.id=' "$f" 2>/dev/null || continue
    FOUND=$((FOUND + 1))

    if grep -q "^ro\.build\.display\.id=$VALUE\$" "$f" &&
       grep -q "^ro\.build\.display\.id\.show=$VALUE\$" "$f" &&
       [ "$(grep -c '^ro\.build\.display\.id=' "$f")" -eq 1 ] &&
       [ "$(grep -c '^ro\.build\.display\.id\.show=' "$f")" -eq 1 ]; then
        say "OK    $f"
        continue
    fi
    TODO=$((TODO + 1))

    if [ "$MODE" = check ]; then
        say "A REMPLACER $f"
        grep -nE '^ro\.build\.display\.id(\.show)?=' "$f" | sed 's/^/    /'
        continue
    fi

    TMP="$f.branding.tmp"
    awk -v val="$VALUE" '
        /^ro\.build\.display\.id=/ {
            print "ro.build.display.id=" val
            seen_id = 1
            next
        }
        /^ro\.build\.display\.id\.show=/ {
            print "ro.build.display.id.show=" val
            seen_show = 1
            next
        }
        { print }
        END {
            if (!seen_show) print "ro.build.display.id.show=" val
        }
    ' "$f" > "$TMP"
    MODE_BITS=$(stat -c '%a' "$f" 2>/dev/null || echo 644)
    chmod "$MODE_BITS" "$TMP"
    if cmp -s "$f" "$TMP"; then
        rm -f "$TMP"
        continue
    fi
    mv "$TMP" "$f"
    CHANGED=$((CHANGED + 1))
    say "MODIFIE $f"
done <<EOF
$FILES
EOF

if [ "$FOUND" -eq 0 ]; then
    die "aucun build.prop avec ro.build.display.id sous $TREE"
fi
say "Resume: $FOUND build.prop avec ro.build.display.id, $TODO a remplacer"
if [ "$MODE" = check ]; then
    [ "$TODO" -eq 0 ] && exit 0 || exit 1
fi
say "Termine: $CHANGED fichier(s) modifie(s)"
exit 0
