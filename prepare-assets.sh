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

# Replace the packaged browser app with the WebViewer HTML from the user's SpaceSV 10.9 AIA.
BROWSER_APP_BUNDLE="browser-app/SpaceSV_Pages_Browser_Fix_10_9.zip"
if [ -f "$BROWSER_APP_BUNDLE" ]; then
  unzip -oq "$BROWSER_APP_BUNDLE" -d "$ASSETS_DIR"
fi

# Apply small, separately versioned landing-page enhancements without
# modifying the original APK, browser app, Firebase configuration or archive.
if [ -d "site-enhancements" ]; then
  cp site-enhancements/spacesv-enhancements.js "$ASSETS_DIR"/
  cp site-enhancements/spacesv-enhancements.css "$ASSETS_DIR"/
  cp site-enhancements/space-assistant.js "$ASSETS_DIR"/
  cp site-enhancements/space-assistant.css "$ASSETS_DIR"/
  cp site-enhancements/browser-launch-fix.js "$ASSETS_DIR"/
  python3 - "$ASSETS_DIR/index.html" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
html = path.read_text(encoding="utf-8")
css = '<link rel="stylesheet" href="/spacesv-enhancements.css">'
js = '<script defer src="/spacesv-enhancements.js"></script>'
browser_js = '<script defer src="/browser-launch-fix.js"></script>'
assistant_css = '<link rel="stylesheet" href="/space-assistant.css">'
assistant_js = '<script defer src="/space-assistant.js"></script>'
if assistant_css not in html:
    html = html.replace("</head>", assistant_css + "\n</head>", 1)
if css not in html:
    if "</head>" not in html:
        raise SystemExit("ERROR: cannot inject enhancements: </head> not found")
    html = html.replace("</head>", css + "\n</head>", 1)
if assistant_js not in html:
    html = html.replace("</body>", assistant_js + "\n</body>", 1)
if js not in html:
    if "</body>" not in html:
        raise SystemExit("ERROR: cannot inject enhancements: </body> not found")
    html = html.replace("</body>", js + "\n</body>", 1)
if browser_js not in html:
    if "</body>" not in html:
        raise SystemExit("ERROR: cannot inject browser launch fix: </body> not found")
    html = html.replace("</body>", browser_js + "\n</body>", 1)
# Add accurate search metadata and structured data for the public project homepage.
seo = """<meta name="description" content="SpaceSV is an independent astronomy project featuring sky exploration, astronomy learning resources, digital tools and development updates.">
<meta name="robots" content="index,follow">
<link rel="canonical" href="https://spacesv.pages.dev/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="SpaceSV">
<meta property="og:title" content="SpaceSV — Independent Astronomy Project">
<meta property="og:description" content="Explore the sky, learn astronomy and follow the development of SpaceSV.">
<meta property="og:url" content="https://spacesv.pages.dev/">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="SpaceSV — Independent Astronomy Project">
<meta name="twitter:description" content="An independent astronomy project for sky exploration, learning and digital tools.">
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "WebSite",
      "@id": "https://spacesv.pages.dev/#website",
      "url": "https://spacesv.pages.dev/",
      "name": "SpaceSV",
      "description": "Independent astronomy project for sky exploration, astronomy education and digital tools.",
      "inLanguage": ["en", "ru", "hy"]
    },
    {
      "@type": "Organization",
      "@id": "https://spacesv.pages.dev/#project",
      "name": "SpaceSV",
      "url": "https://spacesv.pages.dev/",
      "description": "An independent astronomy-focused digital project in development.",
      "sameAs": [
        "https://github.com/seryojahm-art/SpaceSV",
        "https://spacesvai.seryojahm.workers.dev/"
      ]
    }
  ]
}
</script>"""
if 'name="description"' not in html and "</head>" in html:
    html = html.replace("</head>", seo + "\\n</head>", 1)
path.write_text(html, encoding="utf-8")
PY
fi


# Publish crawl instructions and a sitemap with only verified public URLs.
cat > "$ASSETS_DIR/robots.txt" <<'EOF'
User-agent: *
Allow: /
Sitemap: https://spacesv.pages.dev/sitemap.xml
EOF

cat > "$ASSETS_DIR/sitemap.xml" <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://spacesv.pages.dev/</loc></url>
</urlset>
EOF

rm -rf "$EXTRACT_DIR"
echo "SpaceSV assets prepared in $ASSETS_DIR"
