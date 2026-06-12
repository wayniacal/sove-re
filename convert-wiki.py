#!/usr/bin/env python3
"""Convert wiki.sove.re Wiki.js content to Zola site structure."""

import os
import re
import shutil
import yaml
from pathlib import Path

WIKI_DIR = Path("/tmp/wiki.sove.re")
CONTENT_DIR = Path(os.path.expanduser("~/sites/sove-re/content"))
STATIC_DIR = Path(os.path.expanduser("~/sites/sove-re/static"))

# Files that are section index pages (they have a matching directory with children)
# Detected automatically: if foo.md exists and foo/ directory exists with .md files, foo.md -> foo/_index.md
# Special case: home.md -> _index.md (site root)

# Skip these files
SKIP_FILES = {"CLAUDE.md"}

# Image extensions
IMG_EXTS = {".jpg", ".jpeg", ".png", ".svg", ".gif", ".webp"}


def find_all_md_files():
    """Find all markdown files in wiki repo, excluding .git and CLAUDE.md."""
    files = []
    for f in WIKI_DIR.rglob("*.md"):
        rel = f.relative_to(WIKI_DIR)
        if ".git" in rel.parts:
            continue
        if rel.name in SKIP_FILES:
            continue
        files.append(rel)
    return sorted(files)


def find_all_images():
    """Find all image files in wiki repo."""
    images = []
    for f in WIKI_DIR.rglob("*"):
        if ".git" in f.relative_to(WIKI_DIR).parts:
            continue
        if f.suffix.lower() in IMG_EXTS:
            images.append(f.relative_to(WIKI_DIR))
    return sorted(images)


def detect_sections(md_files):
    """
    Determine which .md files should become _index.md (section pages).
    A file X.md is a section if directory X/ exists with .md children.
    home.md is always the root _index.md.
    """
    sections = set()
    dirs_with_children = set()

    for f in md_files:
        # Track which parent directories contain .md files
        for parent in f.parents:
            if parent != Path("."):
                dirs_with_children.add(parent)

    for f in md_files:
        stem_path = f.parent / f.stem
        if stem_path in dirs_with_children:
            sections.add(f)
        elif f.name == "home.md" and f.parent == Path("."):
            sections.add(f)

    return sections


def parse_wikijs_frontmatter(content):
    """Parse Wiki.js YAML frontmatter, return (metadata_dict, body)."""
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            try:
                meta = yaml.safe_load(parts[1]) or {}
                body = parts[2].lstrip("\n")
                return meta, body
            except yaml.YAMLError:
                # YAML failed — try manual parsing for common Wiki.js patterns
                meta = {}
                for line in parts[1].strip().split("\n"):
                    line = line.strip()
                    if ":" in line:
                        key, _, val = line.partition(":")
                        key = key.strip()
                        val = val.strip()
                        if key in ("title", "description", "date", "dateCreated", "editor", "published"):
                            if val.lower() == "true":
                                meta[key] = True
                            elif val.lower() == "false":
                                meta[key] = False
                            elif not val:
                                meta[key] = ""
                            else:
                                meta[key] = val
                body = parts[2].lstrip("\n")
                if meta:
                    return meta, body
    return {}, content


def escape_toml_string(s):
    """Escape a string for TOML double-quoted format."""
    return s.replace("\\", "\\\\").replace('"', '\\"')


def make_zola_frontmatter(meta, is_section=False):
    """Convert Wiki.js metadata to Zola TOML frontmatter."""
    title = escape_toml_string(meta.get("title", "Untitled"))
    description = escape_toml_string(meta.get("description", "") or "")
    date = meta.get("date", "")

    lines = ["+++"]
    lines.append(f'title = "{title}"')
    if description:
        lines.append(f'description = "{description}"')
    if not is_section:
        if date:
            date_str = str(date)[:10]
        else:
            date_str = "2024-12-01"  # default for undated pages
        lines.append(f'date = {date_str}')

    if is_section:
        lines.append("sort_by = \"title\"")

    lines.append("+++")
    return "\n".join(lines)


def build_path_map(md_files, sections):
    """
    Build a mapping from wiki URL paths to Zola content paths.
    Used for link rewriting.
    """
    path_map = {}

    for f in md_files:
        # Wiki.js URL path (lowercase, no .md extension)
        if f.name == "home.md" and f.parent == Path("."):
            wiki_path = "/"
        else:
            wiki_path = "/" + str(f.with_suffix("")).replace("\\", "/")

        # Zola content path
        if f in sections:
            if f.name == "home.md" and f.parent == Path("."):
                zola_path = "@/_index.md"
            else:
                zola_path = "@/" + str(f.parent / f.stem / "_index.md").replace("\\", "/")
        else:
            zola_path = "@/" + str(f).replace("\\", "/")

        path_map[wiki_path.lower()] = zola_path

    return path_map


def rewrite_links(body, path_map):
    """Rewrite Wiki.js internal links to Zola @/ format."""

    def replace_md_link(match):
        text = match.group(1)
        url = match.group(2)
        anchor = ""

        # Split anchor from path
        if "#" in url:
            url, anchor = url.split("#", 1)
            anchor = "#" + anchor

        # Only rewrite internal wiki links (start with /)
        if not url.startswith("/"):
            return match.group(0)

        # Skip external-looking paths and image paths
        if url.startswith("/_") or url.startswith("/http"):
            return match.group(0)

        # Look up in path map (case-insensitive)
        lookup = url.lower().rstrip("/")
        if lookup in path_map:
            return f"[{text}]({path_map[lookup]}{anchor})"

        # Try without trailing segments for fuzzy match
        # Leave as-is if not found — will be a relative URL
        return match.group(0)

    # Match markdown links: [text](/path) or [text](/path#anchor)
    body = re.sub(r'\[([^\]]*)\]\((/[^)]*)\)', replace_md_link, body)

    return body


def rewrite_images(body):
    """Rewrite image paths from /image.png to /images/image.png."""

    def replace_img(match):
        alt = match.group(1)
        path = match.group(2)

        if path.startswith("/") and not path.startswith("//"):
            # Strip leading slash, flatten to images/
            filename = path.split("/")[-1]
            return f"![{alt}](/images/{filename})"
        return match.group(0)

    body = re.sub(r'!\[([^\]]*)\]\((/[^)]*)\)', replace_img, body)
    return body


def strip_leading_h1(body):
    """
    Remove leading H1 if it duplicates the title in frontmatter.
    Many wiki pages start with # Title which is redundant with Zola's title.
    """
    lines = body.split("\n")
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("# "):
            # Remove this line and any following blank line
            remaining = lines[i+1:]
            while remaining and not remaining[0].strip():
                remaining.pop(0)
            return "\n".join(remaining)
        break
    return body


def process_file(rel_path, sections, path_map):
    """Process a single wiki markdown file into Zola content."""
    src = WIKI_DIR / rel_path
    content = src.read_text(encoding="utf-8")

    is_section = rel_path in sections
    meta, body = parse_wikijs_frontmatter(content)

    # For files without frontmatter (countries, nomadics), create minimal meta
    if not meta:
        # Try to extract title from first H1
        h1_match = re.match(r'^#\s+(.+?)(?:\s*—.*)?$', body.strip().split("\n")[0])
        if h1_match:
            meta["title"] = h1_match.group(1).strip()
        else:
            meta["title"] = rel_path.stem.replace("-", " ").title()

    # Build Zola frontmatter
    frontmatter = make_zola_frontmatter(meta, is_section)

    # Strip leading H1 if title is in frontmatter
    if meta.get("title"):
        body = strip_leading_h1(body)

    # Rewrite links and images
    body = rewrite_links(body, path_map)
    body = rewrite_images(body)

    # Determine output path
    if is_section:
        if rel_path.name == "home.md" and rel_path.parent == Path("."):
            out_path = CONTENT_DIR / "_index.md"
        else:
            out_path = CONTENT_DIR / rel_path.parent / rel_path.stem / "_index.md"
    else:
        out_path = CONTENT_DIR / rel_path

    # Handle the weird nested news path
    # news/news/zuzalu-community-newsletter/... -> news/zuzalu-community-newsletter/...
    out_str = str(out_path)
    out_str = out_str.replace("/news/news/zuzalu-community-newsletter/news/zuzalu-community-newsletter/", "/news/zuzalu-community-newsletter/")
    out_str = out_str.replace("/news/news/", "/news/")
    out_path = Path(out_str)

    # Handle Misc/Regen-Library2.md -> skip (duplicate of misc/regen-library.md)
    if "Misc" in rel_path.parts:
        print(f"  SKIP (uppercase Misc duplicate): {rel_path}")
        return

    # Create output directory
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Write file
    output = frontmatter + "\n\n" + body
    out_path.write_text(output, encoding="utf-8")

    kind = "SECTION" if is_section else "page"
    print(f"  {kind}: {rel_path} -> {out_path.relative_to(CONTENT_DIR)}")


def create_missing_section_indexes():
    """Create _index.md for directories that need them but don't have a parent .md file."""
    # directories that need _index.md: countries, meta, news (sub-levels)
    needed = {
        "countries": ("Countries", "Nomad notes by country"),
        "meta": ("Meta", "About this wiki"),
    }

    for dir_name, (title, desc) in needed.items():
        idx = CONTENT_DIR / dir_name / "_index.md"
        if not idx.exists():
            idx.parent.mkdir(parents=True, exist_ok=True)
            content = f"""+++
title = "{title}"
description = "{desc}"
sort_by = "title"
paginate_by = 0
+++

"""
            idx.write_text(content, encoding="utf-8")
            print(f"  CREATED section index: {dir_name}/_index.md")

    # Also create _index.md for news/zuzalu-community-newsletter if it has children
    newsletter_dir = CONTENT_DIR / "news" / "zuzalu-community-newsletter"
    if newsletter_dir.exists() and not (newsletter_dir / "_index.md").exists():
        content = """+++
title = "Zuzalu Community Newsletter"
description = ""
sort_by = "date"
paginate_by = 0
+++

"""
        (newsletter_dir / "_index.md").write_text(content, encoding="utf-8")
        print(f"  CREATED section index: news/zuzalu-community-newsletter/_index.md")


def copy_images():
    """Copy all images to static/images/."""
    img_dir = STATIC_DIR / "images"
    img_dir.mkdir(parents=True, exist_ok=True)

    images = find_all_images()
    for img in images:
        src = WIKI_DIR / img
        # Flatten all images into static/images/
        dst = img_dir / img.name
        if dst.exists():
            # Check if same file
            if dst.stat().st_size == src.stat().st_size:
                continue
            # Rename to avoid collision
            dst = img_dir / f"{img.parent.name}_{img.name}".replace("/", "_")
        shutil.copy2(src, dst)
        print(f"  IMAGE: {img} -> images/{dst.name}")


def main():
    print("=== Wiki.js to Zola Converter ===\n")

    # Clean content dir (preserve any templates)
    if CONTENT_DIR.exists():
        shutil.rmtree(CONTENT_DIR)
    CONTENT_DIR.mkdir(parents=True)

    md_files = find_all_md_files()
    print(f"Found {len(md_files)} markdown files\n")

    sections = detect_sections(md_files)
    print(f"Detected {len(sections)} section pages:")
    for s in sorted(sections):
        print(f"  {s}")
    print()

    path_map = build_path_map(md_files, sections)
    print(f"Built path map with {len(path_map)} entries\n")

    print("Processing files:")
    for f in md_files:
        process_file(f, sections, path_map)

    print("\nCreating missing section indexes:")
    create_missing_section_indexes()

    print("\nCopying images:")
    copy_images()

    print("\nDone!")


if __name__ == "__main__":
    main()
