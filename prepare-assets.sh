#!/usr/bin/env bash
set -euo pipefail

ARCHIVE="SpaceSV_10_9_Browser_Fix_v2.zip"
EXTRACT_DIR=".spacesv-package-extract"
ASSETS_DIR="SpaceSV_10_9_Browser_Fix_v2"

if [ ! -f "$ARCHIVE" ]; then
  echo "ERROR: required archive not found: $ARCHIVE" >&2
  exit 1
fi

rm -rf "$EXTRACT_DIR"
mkdir -p "$EXTRACT_DIR"
unzip -oq "$ARCHIVE" -d "$EXTRACT_DIR"

INDEX_FILE="$(find "$EXTRACT_DIR" -type f -name index.html -print -quit)"
if [ -z "$INDEX_FILE" ]; then
  echo "ERROR: index.html was not found in the SpaceSV archive." >&2
  exit 1
fi

SOURCE_DIR="$(dirname "$INDEX_FILE")"
if [ ! -f "$SOURCE_DIR/app.html" ]; then
  echo "ERROR: app.html was not found beside index.html; refusing to publish an incomplete package." >&2
  exit 1
fi

rm -rf "$ASSETS_DIR"
mkdir -p "$ASSETS_DIR"
cp -a "$SOURCE_DIR"/. "$ASSETS_DIR"/
rm -rf "$EXTRACT_DIR"

echo "SpaceSV assets prepared in $ASSETS_DIR"
