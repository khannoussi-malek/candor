#!/bin/bash
# M3b: trained heads on hidden states (0.8B, then 4B) + no-LLM baseline, incl. unseen-category test.
set -e
for m in 0.8b-8 4b-8; do
  python experiments/m3-t1/head.py features --model $m
  python experiments/m3-t1/head.py fit --model $m --unseen
  sysctl vm.swapusage
done
