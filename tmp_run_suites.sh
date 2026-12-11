#!/bin/bash
export PATH=/workspace/.tools/node20/bin:$PATH
cd /workspace/work/ttokttok-v80/tests || exit 1
OUT=/workspace/tmp/suites97.txt
: > "$OUT"
for f in app.v*.test.js; do
  r=$(timeout 180 node "$f" 2>&1 | tail -4 | tr '\n' ' ')
  echo "$f :: $r" >> "$OUT"
done
echo "DONE" >> "$OUT"
