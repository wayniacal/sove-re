#!/bin/bash
# Optimize images in static/images/ using ffmpeg
# - Resize anything wider than 1600px
# - Convert large PNGs to JPEG (photos/screenshots)
# - Keep small images and heraldry as-is

IMG_DIR="$HOME/sites/sove-re/static/images"
THRESHOLD_KB=200  # Only optimize images larger than 200KB
MAX_WIDTH=1600

cd "$IMG_DIR" || exit 1

for f in *; do
    size_kb=$(du -k "$f" | cut -f1)

    # Skip small images
    if [ "$size_kb" -lt "$THRESHOLD_KB" ]; then
        echo "SKIP (small): $f (${size_kb}KB)"
        continue
    fi

    ext="${f##*.}"
    base="${f%.*}"

    if [ "$ext" = "png" ]; then
        # Convert large PNGs to optimized JPEG (most are photos/screenshots)
        echo "PNG->JPG: $f (${size_kb}KB)"
        ffmpeg -y -i "$f" -vf "scale='min($MAX_WIDTH,iw)':'-1'" -q:v 3 "${base}.jpg" 2>/dev/null
        if [ -f "${base}.jpg" ]; then
            new_size=$(du -k "${base}.jpg" | cut -f1)
            echo "  -> ${base}.jpg (${new_size}KB)"
            rm "$f"
        fi
    elif [ "$ext" = "jpg" ] || [ "$ext" = "jpeg" ]; then
        # Resize large JPEGs
        echo "RESIZE: $f (${size_kb}KB)"
        ffmpeg -y -i "$f" -vf "scale='min($MAX_WIDTH,iw)':'-1'" -q:v 3 "${base}_opt.jpg" 2>/dev/null
        if [ -f "${base}_opt.jpg" ]; then
            new_size=$(du -k "${base}_opt.jpg" | cut -f1)
            echo "  -> ${new_size}KB"
            mv "${base}_opt.jpg" "$f"
        fi
    fi
done

echo ""
echo "Total size after optimization:"
du -sh "$IMG_DIR"
