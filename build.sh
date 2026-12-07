#!/bin/bash
# Build sove.re. Search is the theme's elasticlunr index, which zola writes
# itself (build_search_index in config.toml); nothing else to run.
set -e

SITE_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SITE_DIR"
zola build
echo "Build complete."
