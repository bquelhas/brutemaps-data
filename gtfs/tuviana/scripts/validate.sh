#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
for n in tuviana beja; do
  rm -rf "/tmp/val_$n"
  java -jar /tmp/opencode/gtfs-validator.jar -i "$n.zip" -o "/tmp/val_$n" -c PT
  echo "validated $n.zip -> /tmp/val_$n/report.json"
done
