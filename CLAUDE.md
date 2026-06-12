# sove-re

Zola site (abridge theme) at https://sove.re. Search via pagefind.

## Commands

- `just check`: zola check
- `just build`: build.sh — zola build, fix abridge's stripped </head>
  (pagefind's parser needs it), then pagefind
- `just ship`: build, then replace ~/sites/sove-re (the live root)
- `just save "msg"`: jj checkpoint + push

## Invariants

- `~/sites/sove-re/` is a deploy target. Never edit it by hand.
- `public/` here is generated and gitignored; the shipped copy is the artifact.
- The sed head-fix in build.sh must run before pagefind or search silently
  indexes nothing.
