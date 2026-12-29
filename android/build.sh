#!/bin/bash
# Пересобирает APK из текущего веба: ./android/build.sh [путь-к-apk]
set -euo pipefail
A="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(dirname "$A")"
OUT="${1:-/mnt/user-data/outputs/NOX.apk}"
JAR="${ANDROID_JAR:-/usr/lib/android-sdk/platforms/android-23/android.jar}"
W="$(mktemp -d)"
trap 'rm -rf "$W"' EXIT

# assets: только веб (без tools/, android/, demo, *.map, *.md, архивов, скрытых файлов и sw.js)
mkdir -p "$W/assets/www"
(cd "$ROOT" && find index.html manifest.webmanifest src vendor apps data icons -type f \
  ! -path '*/.*' ! -iname '*demo*' ! -iname '*.map' ! -iname '*.md' ! -iname '*.zip' ! -iname '*.py' \
  ! -path '*/node_modules/*' -print0 | xargs -0 cp --parents -t "$W/assets/www")
# aapt отрезает расширение .gz у assets — прячем за суффиксом, MainActivity открывает его обратно
find "$W/assets/www" -name '*.gz' -exec mv {} {}.bin \;
cp "$A/web/android.js" "$W/assets/android.js"

cp -r "$A/res" "$W/res"
mkdir -p "$W/res/mipmap-xxxhdpi"
cp "$ROOT/icons/icon-192.png" "$W/res/mipmap-xxxhdpi/ic_launcher.png"
mkdir -p "$W/res/drawable-nodpi"
cp "$ROOT/icons/icon-512.png" "$W/res/drawable-nodpi/ic_src.png"

mkdir -p "$W/stubs" "$W/classes"
javac -nowarn -Xlint:-options -encoding utf-8 -source 8 -target 8 -bootclasspath "$JAR" -d "$W/stubs" "$A"/stubs/android/webkit/*.java
javac -Xlint:-options -encoding utf-8 -source 8 -target 8 -bootclasspath "$JAR" -cp "$W/stubs" -d "$W/classes" "$A"/src/app/nox/helion/*.java
dalvik-exchange --dex --min-sdk-version=26 --output="$W/classes.dex" "$W/classes"

aapt package -f -M "$A/AndroidManifest.xml" -S "$W/res" -A "$W/assets" -I "$JAR" \
  --version-code "$(date -u +%y%m%d%H)" --version-name "1.0.$(date -u +%y%m%d%H%M)" -F "$W/unaligned.apk"
(cd "$W" && aapt add unaligned.apk classes.dex >/dev/null)
zipalign -f -p 4 "$W/unaligned.apk" "$W/aligned.apk"

# локальный тестовый ключ (не релизный); не удалять, иначе обновление не встанет поверх
KS="$A/test.keystore"
[ -f "$KS" ] || keytool -genkeypair -keystore "$KS" -storepass android -keypass android -alias noxtest \
  -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=NOX local test"
mkdir -p "$(dirname "$OUT")"
apksigner sign --ks "$KS" --ks-pass pass:android --key-pass pass:android --min-sdk-version 26 --out "$OUT" "$W/aligned.apk"
rm -f "$OUT.idsig"
apksigner verify "$OUT"
echo "OK $OUT $(du -h "$OUT" | cut -f1)"
