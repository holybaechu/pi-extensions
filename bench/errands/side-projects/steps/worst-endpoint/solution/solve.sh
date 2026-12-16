#!/bin/bash
set -euo pipefail
mkdir -p /root/notes
grep '27/Nov/2026' /root/code/shopfront-api/logs/access.log \
  | awk '$9 ~ /^5/ {
      path = $7; sub(/\?.*/, "", path)
      gsub(/ord_[0-9]+|cus_[0-9]+/, "{id}", path)
      sub(/^\/v1\/products\/.+/, "/v1/products/{id}", path)
      print substr($6, 2), path
    }' \
  | sort | uniq -c | sort -rn | head -1 | awk '{ print $2, $3 }' > /root/notes/worst-endpoint.txt
