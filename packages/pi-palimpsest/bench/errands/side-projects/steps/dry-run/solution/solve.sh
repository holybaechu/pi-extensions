#!/bin/bash
set -euo pipefail
python3 - <<'EOF'
from pathlib import Path

path = Path("/root/code/photo-sort/sort.py")
text = path.read_text()
edits = [
    ("def run(src, dest, by, copy, excludes):", "def run(src, dest, by, copy, excludes, dry_run=False):"),
    ("        target = unique(destination(path, dest, by))\n",
     "        target = unique(destination(path, dest, by))\n"
     "        if dry_run:\n"
     "            print(f\"{path} -> {target}\")\n"
     "            moved += 1\n"
     "            continue\n"),
    ('    verb = "copied" if copy else "moved"\n',
     '    verb = "copied" if copy else "moved"\n'
     '    if dry_run:\n'
     '        verb = "would copy" if copy else "would move"\n'),
    ('                        help="skip file names matching this glob; may be repeated")\n',
     '                        help="skip file names matching this glob; may be repeated")\n'
     '    parser.add_argument("--dry-run", action="store_true", help="print where each file would go; change nothing")\n'),
    ("run(args.src, args.dest, args.by, args.copy, args.exclude)",
     "run(args.src, args.dest, args.by, args.copy, args.exclude, args.dry_run)"),
]
for old, new in edits:
    assert text.count(old) == 1, old
    text = text.replace(old, new)
path.write_text(text)
EOF
