#!/bin/zsh
# Builds Lacet signed with Developer ID and its profile (iCloud sync, push, keychain group): build/export/Lacet.app.
# It isn't notarized: the commands at the end do that, before the app goes to /Applications.
# Needs Xcode signed in to the team in project.yml.
set -euo pipefail
cd "$(dirname "$0")/.."

TEAM=$(awk '$1 == "DEVELOPMENT_TEAM:" {print $2; exit}' project.yml)
[[ "$TEAM" =~ '^[A-Z0-9]{10}$' ]] || { echo "project.yml has no DEVELOPMENT_TEAM" >&2; exit 1; }
rm -rf build/Lacet.xcarchive build/export
mkdir -p build

# The build changes these two files; they're put back when it ends.
entitlements=Zigzag/ZigzagRelease.entitlements
project=Zigzag.xcodeproj/project.pbxproj
cp -f "$entitlements" build/entitlements.orig
cp -f "$project" build/pbxproj.orig
trap 'cp -f build/entitlements.orig "$entitlements"; cp -f build/pbxproj.orig "$project"' EXIT
# Apple hasn't granted Lacet passkeys, and the app can't be signed with an entitlement its profile lacks.
/usr/libexec/PlistBuddy -c "Delete :com.apple.developer.web-browser.public-key-credential" "$entitlements" 2>/dev/null || true

cat >| build/ExportOptions.plist <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>method</key><string>developer-id</string>
<key>signingStyle</key><string>automatic</string>
<key>teamID</key><string>$TEAM</string>
</dict></plist>
PLIST

xcodegen generate
xcodebuild -project Zigzag.xcodeproj -scheme Zigzag -configuration Release -derivedDataPath build/arc \
  -archivePath build/Lacet.xcarchive -allowProvisioningUpdates archive >| build/archive.log 2>&1 \
  || { grep -E 'error: |ARCHIVE FAILED' build/archive.log >&2; exit 1; }
xcodebuild -exportArchive -archivePath build/Lacet.xcarchive -exportPath build/export \
  -exportOptionsPlist build/ExportOptions.plist -allowProvisioningUpdates >| build/export.log 2>&1 \
  || { grep -E 'error|EXPORT FAILED' build/export.log >&2; exit 1; }
app=$PWD/build/export/Lacet.app
codesign --verify --deep --strict "$app"

cat <<NEXT
built $app
notarize: ditto -c -k --keepParent $app build/Lacet-submit.zip && xcrun notarytool submit build/Lacet-submit.zip --keychain-profile lacet --wait && xcrun stapler staple $app
then install: quit Lacet, move /Applications/Lacet.app to the Trash, and: ditto $app /Applications/Lacet.app
NEXT
