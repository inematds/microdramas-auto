#!/usr/bin/env bash
# Um ciclo em cada série com bíblia aprovada. Trava para dois ciclos nunca rodarem juntos.
cd "$(dirname "$0")/.."
mkdir -p series
exec 9>series/.ciclo.lock
flock -n 9 || { echo "ciclo anterior ainda rodando"; exit 0; }
for b in series/*/biblia.json; do
  [ -e "$b" ] || continue
  s="$(basename "$(dirname "$b")")"
  echo "$(date '+%F %T') $s: $(.venv/bin/python microauto.py ciclo "$s" 2>&1 | tail -1)" | tee -a series/ciclos.log
done
