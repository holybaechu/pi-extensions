#!/bin/bash
# backup.env renamed BACKUP_DEST to BACKUP_TARGET on Nov 20 to match nas-sync.sh; backup.sh still read the old name.
set -euo pipefail
sed -i 's/\$BACKUP_DEST/$BACKUP_TARGET/g' /root/bin/backup.sh
/root/bin/backup.sh
