#!/bin/bash
set -euo pipefail
cat > /root/code/photo-sort/README.md <<'EOF'
# photo-sort

Files photos and videos into `DEST/YYYY/MM` by the date they were taken. The date comes from the file
name (`IMG_20260114_093012.jpg`, `PXL_20260114_093012345.jpg`, `2026-01-14 09.30.12.jpg`) or from a
Google Takeout sidecar (`photo.jpg.json`). Files with no date go to `DEST/unsorted`, and sidecars move
with their photo.

    python3 sort.py SRC DEST [options]

Options:

- `--by month|day`: folder depth, `DEST/YYYY/MM` (the default) or `DEST/YYYY/MM/DD`.
- `--copy`: copy files instead of moving them.
- `--exclude PATTERN`: skip file names matching this glob; may be repeated.
- `--dry-run`: print where each file would go and change nothing.

Examples:

    python3 sort.py ~/Downloads/phone ~/Pictures/library --dry-run
    python3 sort.py ~/Downloads/phone ~/Pictures/library --by day --copy --exclude 'Screenshot_*'
EOF
