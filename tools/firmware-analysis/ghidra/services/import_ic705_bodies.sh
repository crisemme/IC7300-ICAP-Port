#!/bin/bash
# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
set -u
if [ "$#" -ne 5 ]; then
  echo "Usage: $0 ANALYZE_HEADLESS PROJECT_DIR PROJECT_NAME STOCK_BODY COMPARISON_BODY" >&2
  exit 2
fi
headless=$1
project_dir=$2
project_name=$3
shift 3
export GHIDRA_MAXMEM=3G
status=0
for f in "$@"; do
  echo "=== $f $(date -Is)"
  "$headless" "$project_dir" "$project_name" -import "$f" -loader BinaryLoader -loader-baseAddr 0x20005000 -processor ARM:LE:32:v7 -analysisTimeoutPerFile 7200 -max-cpu 4
  rc=$?
  echo "=== exit $rc $(date -Is)"
  if [ "$rc" -ne 0 ]; then
    status=$rc
  fi
done
exit "$status"
