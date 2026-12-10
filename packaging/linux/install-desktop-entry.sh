#!/bin/sh
# Add LUCK to the applications menu of the current user (LUCK-103).
#
# Usage, from the folder where the package was extracted:
#   ./install-desktop-entry.sh              add or update the menu entry
#   ./install-desktop-entry.sh --uninstall  remove the menu entry
#
# The entry points to this folder: run the script again after moving it. Nothing is
# written outside the applications folder of the user (no administrator rights needed).
set -eu

appDir=$(cd "$(dirname "$0")" && pwd -P)
entryDir="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
entryFile="$entryDir/luck.desktop"

if [ "${1:-}" = "--uninstall" ]; then
    rm -f "$entryFile"
    echo "LUCK menu entry removed: $entryFile"
    exit 0
elif [ $# -gt 0 ]; then
    echo "Unknown option: $1 (use --uninstall to remove the menu entry)" >&2
    exit 2
fi

if [ ! -x "$appDir/Luck" ] || [ ! -f "$appDir/luck.desktop.in" ]; then
    echo "Run this script from the extracted LUCK folder: Luck or luck.desktop.in is missing in $appDir" >&2
    exit 1
fi
case "$appDir" in
    *[\"\`\$\\]*)
        echo "The folder path cannot contain the characters \" \` \$ or \\: $appDir" >&2
        exit 1 ;;
esac

#Escape the characters that sed treats as special in the replacement
escapedDir=$(printf '%s\n' "$appDir" | sed 's/[&|]/\\&/g')
mkdir -p "$entryDir"
sed "s|@APPDIR@|$escapedDir|g" "$appDir/luck.desktop.in" > "$entryFile"
chmod 644 "$entryFile"
#Refresh the menu cache where the desktop keeps one; most desktops watch the folder
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$entryDir"
fi
echo "LUCK menu entry installed: $entryFile"
