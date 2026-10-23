#!/usr/bin/env bash
# Build a custom macOS notification sender with the socius icon.
# Prefers the native terminal-notifier app bundle; falls back to an AppleScript applet.
# Usage: scripts/build-notifier-app.sh
set -euo pipefail

root="$(git rev-parse --show-toplevel)"
icon="${PI_NOTIFY_ICON:-$root/.pi/assets/socius-icon.png}"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

[[ -f "$icon" ]] || { echo "missing icon: $icon" >&2; exit 1; }
command -v osacompile >/dev/null
command -v iconutil >/dev/null
command -v sips >/dev/null
command -v codesign >/dev/null

cat > "$work/notify.applescript" <<'APPLESCRIPT'
on run argv
  if (count of argv) < 2 then return
  set soundName to ""
  if (count of argv) >= 3 then set soundName to item 3 of argv
  if soundName is "" then
    display notification (item 2 of argv) with title (item 1 of argv)
  else
    display notification (item 2 of argv) with title (item 1 of argv) sound name soundName
  end if
end run
APPLESCRIPT

mkdir "$work/icon.iconset"
for spec in "16 icon_16x16" "32 icon_16x16@2x" "32 icon_32x32" "64 icon_32x32@2x" "128 icon_128x128" "256 icon_128x128@2x" "256 icon_256x256" "512 icon_256x256@2x" "512 icon_512x512" "1024 icon_512x512@2x"; do
  size="${spec%% *}"
  name="${spec##* }"
  sips -z "$size" "$size" "$icon" --out "$work/icon.iconset/$name.png" >/dev/null
done
iconutil -c icns "$work/icon.iconset" -o "$work/applet.icns"

# Preferred: a custom copy of terminal-notifier's app bundle.
notifier_src=""
if command -v terminal-notifier >/dev/null 2>&1 || [[ -x /opt/homebrew/bin/terminal-notifier ]]; then
  brew_bin="$(command -v brew 2>/dev/null || true)"
  [[ -n "$brew_bin" ]] || brew_bin="/opt/homebrew/bin/brew"
  prefix="$("$brew_bin" --prefix terminal-notifier 2>/dev/null || true)"
  if [[ -n "$prefix" && -d "$prefix/terminal-notifier.app" ]]; then
    notifier_src="$prefix/terminal-notifier.app"
  fi
fi

if [[ -n "$notifier_src" ]]; then
  app="$HOME/.pi/agent/SociusNotifier.app"
  rm -rf "$work/SociusNotifier.app"
  cp -R "$notifier_src" "$work/SociusNotifier.app"
  cp "$work/applet.icns" "$work/SociusNotifier.app/Contents/Resources/Terminal.icns"
  plist="$work/SociusNotifier.app/Contents/Info.plist"
  /usr/libexec/PlistBuddy -c 'Set :CFBundleIdentifier com.socius-engine.notifier' "$plist"
  /usr/libexec/PlistBuddy -c 'Set :CFBundleName SociusNotifier' "$plist"
  /usr/libexec/PlistBuddy -c 'Set :CFBundleDisplayName SociusNotifier' "$plist" 2>/dev/null || \
    /usr/libexec/PlistBuddy -c 'Add :CFBundleDisplayName string SociusNotifier' "$plist"
  codesign --force --deep --sign - "$work/SociusNotifier.app" >/dev/null 2>&1 || true
  rm -rf "$app"
  mkdir -p "$(dirname "$app")"
  cp -R "$work/SociusNotifier.app" "$app"
  echo "built $app"
  echo "Allow SociusNotifier in System Settings → Notifications."
  echo "First notification: $app/Contents/MacOS/terminal-notifier -title socius -message test"
  exit 0
fi

# Fallback: AppleScript applet (osascript invocation).
app="$HOME/.pi/agent/SociusNotify.app"
osacompile -o "$work/SociusNotify.app" "$work/notify.applescript"
cp "$work/applet.icns" "$work/SociusNotify.app/Contents/Resources/applet.icns"
codesign --force --deep --sign - "$work/SociusNotify.app" >/dev/null 2>&1 || true
rm -rf "$app"
mkdir -p "$(dirname "$app")"
cp -R "$work/SociusNotify.app" "$app"
echo "built $app"
echo "First run: allow SociusNotify in System Settings → Notifications."
