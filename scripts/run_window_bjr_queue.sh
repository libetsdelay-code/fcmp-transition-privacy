#!/bin/bash
cd /root/fcmpbjr
mkdir -p windows100k
LOG=/root/fcmpbjr/windows100k/bjr_queue.log
echo "bjr window queue started $(date -u)" >> "$LOG"
while [ ! -f /root/fcmpbjr/windows100k/ready ]; do
  sleep 30
done
for label in w3750 w3550 w3350 w3150; do
  echo "=== $label bjr start $(date -u) ===" >> "$LOG"
  docker run --rm --name "bjrwin_${label}" -v /root/fcmpbjr:/data -e R_LIBS_USER=/data/Rlib r-base:4.4.1 Rscript /data/run_bjr_window.R "$label" >> "$LOG" 2>&1
  echo "=== $label bjr end rc=$? $(date -u) ===" >> "$LOG"
done
echo DONE > /root/fcmpbjr/windows100k/bjr.done
