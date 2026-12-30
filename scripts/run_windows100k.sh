#!/bin/bash
cd /root
mkdir -p /root/windows100k
LOG=/root/windows100k/windows100k.log
echo "windows100k start $(date -u)" >> "$LOG"
for spec in "w3750 3750000" "w3550 3550000" "w3350 3350000" "w3150 3150000"; do
  set -- $spec
  label=$1; H=$2
  echo "=== $label start $H $(date -u) ===" >> "$LOG"
  python3 /root/ring_age_fast.py --start-height "$H" --target-inputs 100000 --out "/root/windows100k/rings_${label}.csv" >> "$LOG" 2>&1
  rc=$?
  echo "=== $label extract rc=$rc $(date -u) ===" >> "$LOG"
  if [ "$rc" -eq 0 ]; then
    python3 /root/window_prep.py "/root/windows100k/rings_${label}.csv" "/root/windows100k/rings_transformed_${label}.csv" "/root/windows100k/direct_pava_${label}.csv" >> "$LOG" 2>&1
    echo "=== $label prep rc=$? $(date -u) ===" >> "$LOG"
  fi
done
echo DONE > /root/windows100k/prep.done
