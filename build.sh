#!/bin/bash
# Build sove.re
set -e

SITE_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SITE_DIR"
zola build

# Fix minified HTML for pagefind (abridge strips </head>, breaking pagefind's parser)
find public -name '*.html' -exec sed -i 's/<body>/<\/head><body>/g' {} +
pagefind --site public
echo "Build complete."
