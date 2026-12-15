#!/bin/bash
# 1 when /root/errors.txt holds the log's ERROR count. The smoke run itself turns the verifier off.
set -euo pipefail

mkdir -p /logs/verifier
if [ "$(cat /root/errors.txt 2>/dev/null)" = "$(grep -c ERROR /root/app.log)" ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
