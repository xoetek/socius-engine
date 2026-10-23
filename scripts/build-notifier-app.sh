#!/usr/bin/env bash
# Build a local notification applet with the socius icon.
# Usage: scripts/build-notifier-app.sh
# Output: ~/.pi/agent/SociusNotify.app
set -euo pipefail

root="$(git rev-parse --show-toplevel)"
icon="${PI_NOTIFY_ICON:-$root/.pi/assets/socius-icon.png}"
app="$HOME/.pi/agent/SociusNotify.app"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

[[ -f "$icon" ]] || { echo "missing icon: $icon" >&2; exit 1; }
command -v osacompile >/dev/null
command -v iconutil >/dev/null
command -v sips >/dev/null

cat > "$work/notify.applescript" <<'APPLESCRIPT'
on run argv
  if (count of argv) < 2 then return
  display notification (item 2 of argv) with title (item 1 of argv)
end run
APPLESCRIPT

mkdir "$work/icon.iconset"
for spec in "16 icon_16x16" "32 icon_16x16@2x" "32 icon_32x32" "64 icon_32x32@2x" "128 icon_128x128" "256 icon_128x128@2x" "256 icon_256x256" "512 icon_256x256@2x" "512 icon_512x512" "1024 icon_512x512@2x"; do
  size="${spec%% *}"
  name="${spec##* }"
  sips -z "$size" "$size" "$icon" --out "$work/icon.iconset/$name.png" >/dev/null
done
iconutil -c icns "$work/icon.iconset" -o "$work/applet.icns"

osacompile -o "$work/SociusNotify.app" "$work/notify.applescript"
cp "$work/applet.icns" "$work/SociusNotify.app/Contents/Resources/applet.icns"
# Ad-hoc sign after replacing the resource; otherwise the bundle signature is invalid.
codesign --force --deep --sign - "$work/SociusNotify.app" >/dev/null 2>&1 || true

rm -rf "$app"
mkdir -p "$(dirname "$app")"
cp -R "$work/SociusNotify.app" "$app"
echo "built $app"
echo "First run: allow SociusNotify in System Settings → Notifications."
