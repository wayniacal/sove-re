export PATH := env_var('HOME') + "/.local/share/mise/shims:" + env_var('HOME') + "/bin:" + env_var('PATH')

default: check

check:
    zola check --skip-external-links

fix:
    @echo "no auto-fixers for a zola site" >&2; exit 1

test: check

# zola build + pagefind (build.sh also fixes abridge's stripped </head>,
# which otherwise breaks pagefind's parser)
build:
    ./build.sh

run:
    zola serve --port 8095

ship: build
    #!/usr/bin/env bash
    set -euo pipefail
    rm -rf "$HOME/sites/sove-re"
    mkdir -p "$HOME/sites/sove-re"
    cp -a public/. "$HOME/sites/sove-re/"
    chmod -R o+rX "$HOME/sites/sove-re"
    curl -sf https://sove.re | grep -q "sove.re"
    echo "live: https://sove.re"

save msg="checkpoint":
    jj commit -m "{{msg}}"
    jj bookmark set main -r @-
    -jj git push --remote origin -b main
