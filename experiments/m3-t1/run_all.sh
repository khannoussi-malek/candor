#!/bin/bash
# M3a runs, cheapest first. Each: validation (calibration fit) -> test -> analysis. Run via experiments/run.sh.
set -e
run() {  # model shots
  python experiments/m3-t1/t1.py score --model $1 --shots $2 --split validation --n 600
  python experiments/m3-t1/t1.py score --model $1 --shots $2 --split test
  python experiments/m3-t1/t1.py analyze --model $1 --shots $2
  sysctl vm.swapusage
}
run 0.8b-8 9
run 4b-8 9
run 4b-8 0
