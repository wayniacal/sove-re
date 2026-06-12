# sove-re

Zola site (abridge theme) at https://sove.re. Search via pagefind.

## Commands

- `just check`: zola check; runs automatically after every edit (hook)
- `just fix`: no auto-fixers (exits 1)
- `just test`: alias for check
- `just build`: build.sh — zola build, fix abridge's stripped </head>
  (pagefind's parser needs it), then pagefind
- `just ship`: build, replace ~/sites/sove-re, then curl the live URL and
  grep a sentinel — ship fails if the deploy didn't land
- `just save "msg"`: jj checkpoint + push

If `just` is not found: it's a mise shim; non-interactive shells need
`export PATH="$HOME/.local/share/mise/shims:$PATH"` first.

All code, comments, docs, and commit messages follow style.md. Its
"Machine tells" section is a hard rule: none of those patterns ship.

## Invariants

- `~/sites/sove-re/` is a deploy target. Never edit it by hand.
- `public/` here is generated and gitignored; the shipped copy is the artifact.
- The sed head-fix in build.sh must run before pagefind or search silently
  indexes nothing.
