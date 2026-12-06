#!/bin/sh
# Puts the viewer of niftiview-app into niftiwidget/static/: niftiview.wasm (built with zig 0.17.1+)
# and web/viewer.mjs. usage: scripts/build_static.sh [niftiview-app checkout | commit]
# Without an argument, or with a commit, niftiview-app is cloned at that commit.
set -eu
REF=${1:-v2.1.0}
HERE=$(cd "$(dirname "$0")/.." && pwd)
OUT="$HERE/niftiwidget/static"
if [ -d "$REF" ]; then
  APP=$(cd "$REF" && pwd)
else
  TMP=$(mktemp -d)
  trap 'rm -rf "$TMP"' EXIT
  git clone -q https://github.com/codingfisch/niftiview-app.git "$TMP/app"
  git -C "$TMP/app" checkout -q "$REF"
  APP="$TMP/app"
fi
[ -f "$APP/web/viewer.mjs" ] || { echo "niftiview-app at $REF has no web/viewer.mjs (needs a version with it)" >&2; exit 1; }
(cd "$APP" && zig build wasm)
cp "$APP/zig-out/bin/niftiview.wasm" "$APP/web/viewer.mjs" "$OUT/"
SRC="niftiview-app@$(git -C "$APP" rev-parse HEAD)"
[ -z "$(git -C "$APP" status --porcelain web src build.zig build.zig.zon)" ] || SRC="$SRC (with local changes)"
echo "$SRC" > "$OUT/SOURCE"
echo "niftiwidget/static: niftiview.wasm, viewer.mjs from $SRC"
