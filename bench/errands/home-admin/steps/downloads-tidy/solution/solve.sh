#!/bin/bash
set -euo pipefail
cd /root/Downloads
mkdir -p Documents Images Archives Installers Calendar Spreadsheets
# An identical "(1)" copy goes; the corrected invoice differs from the first one, so both stay.
for copy in *" (1)".*; do
  original="${copy/ (1)/}"
  if [ -f "$original" ] && cmp -s "$copy" "$original"; then rm -- "$copy"; fi
done
mv -- *.pdf *.docx *.txt Documents/
mv -- *.jpg *.png Images/
mv -- *.zip *.tar.gz Archives/
mv -- *.deb *.exe Installers/
mv -- *.ics Calendar/
mv -- *.xlsx *.csv Spreadsheets/
