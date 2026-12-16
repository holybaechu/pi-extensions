#!/bin/bash
set -euo pipefail

grep -c ERROR /root/app.log > /root/errors.txt
cat /root/errors.txt
