#!/usr/bin/env bash
# Build the custom macOS notifier app bundle with the socius icon.
# Requires: terminal-notifier installed via Homebrew; macOS sips/iconutil/codesign.
set -euo pipefail

if [ "$(uname -s 2>/dev/null)" != "Darwin" ]; then
  echo "build-notifier-app.sh: macOS only (requires iconutil/sips/codesign)" >&2
  echo "On Windows/Linux the role-notify extension uses the host notifier; no app bundle is needed." >&2
  exit 1
fi

root="$(git rev-parse --show-toplevel)"
icon="${PI_NOTIFY_ICON:-$root/.pi/assets/socius-icon.png}"
app="$HOME/.pi/agent/SociusNotifier.app"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

[[ -f "$icon" ]] || { echo "missing icon: $icon" >&2; exit 1; }
command -v iconutil >/dev/null || { echo "iconutil is required (macOS)" >&2; exit 1; }
command -v sips >/dev/null || { echo "sips is required (macOS)" >&2; exit 1; }
command -v codesign >/dev/null || { echo "codesign is required (macOS)" >&2; exit 1; }

brew_bin="$(command -v brew 2>/dev/null || true)"
[[ -n "$brew_bin" ]] || brew_bin="/opt/homebrew/bin/brew"
prefix="$("$brew_bin" --prefix terminal-notifier 2>/dev/null || true)"
notifier_src="${prefix:+$prefix/terminal-notifier.app}"
[[ -n "$notifier_src" && -d "$notifier_src" ]] || {
  echo "terminal-notifier.app not found; install it with: brew install terminal-notifier" >&2
  exit 1
}

mkdir "$work/icon.iconset"
for spec in "16 icon_16x16" "32 icon_16x16@2x" "32 icon_32x32" "64 icon_32x32@2x" "128 icon_128x128" "256 icon_128x128@2x" "256 icon_256x256" "512 icon_256x256@2x" "512 icon_512x512" "1024 icon_512x512@2x"; do
  size="${spec%% *}"
  name="${spec##* }"
  sips -z "$size" "$size" "$icon" --out "$work/icon.iconset/$name.png" >/dev/null
done
iconutil -c icns "$work/icon.iconset" -o "$work/Terminal.icns"

cp -R "$notifier_src" "$work/SociusNotifier.app"
cp "$work/Terminal.icns" "$work/SociusNotifier.app/Contents/Resources/Terminal.icns"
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
