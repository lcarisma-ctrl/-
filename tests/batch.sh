#!/bin/bash
export PATH=/workspace/.node20/node-v20.18.0-linux-x64/bin:$PATH
cd /workspace/work/ttokttok-v80/tests
run() { timeout 260 node "$1" > "$1.log2" 2>&1; echo "== $1 :: $(grep -E 'RESULT|통과|PASS|FAIL' "$1.log2" | tail -1)"; grep -A4 'FAILURES' "$1.log2" | head -6 | sed 's/^/    /'; }
export -f run
printf '%s\n' "$@" | xargs -P 4 -I{} bash -c 'run {}'
