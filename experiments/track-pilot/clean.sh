#!/usr/bin/env bash
# In a fresh git archive. Optional absolute path to the phase-one runtime.
set -euo pipefail
cd "$(dirname "$0")/../.."
D=$(mktemp -d)
python3 -ISB experiments/skill-delivery/verify.py > "$D/release.log"
cmp experiments/track-pilot/checks/delivery.log "$D/release.log"
cat "$D/release.log"
python3 -ISB docs/audits/T45-Webots/recompute.py > "$D/audit.json"
cmp experiments/track-pilot/checks/audit.json "$D/audit.json"
(
 cd experiments/track-design
 python3 -ISB check.py > "$D/static.json"
 cmp static.json "$D/static.json"
 python3 -ISB check.py "$D/scenes"
 diff -ru scenes "$D/scenes"
 python3 -ISB audit.py > "$D/check.json"
 cmp results.json "$D/check.json"
 python3 -ISB verify_desk.py
 echo "Stage two and local T45 audit OK"
)
cd experiments/track-pilot
python3 -ISB verify.py > "$D/pilot.json"
cmp results.json "$D/pilot.json"
python3 -ISB qualify.py confirm > "$D/confirm.json"
cmp repeats.json "$D/confirm.json"
python3 -ISB cross.py > "$D/cross.json"
cmp cross.json "$D/cross.json"
python3 -ISB sensitivity.py > "$D/sensitivity.json"
cmp sensitivity.json "$D/sensitivity.json"
echo "Paired entries, traces, timing, evidence and confirmation gates OK"
python3 -ISB review_check.py
if [[ $# -gt 0 ]]; then
 W=$1
 export PATH="$W/tools/usr/bin:$W/run-env/bin:/usr/bin:/bin"
 export LD_LIBRARY_PATH="$W/tools/usr/lib/x86_64-linux-gnu"
 export WEBOTS_BIN="$W/tools/usr/local/webots/webots"
 python -IB verify.py --src "$W/upstream" > "$D/drivers.json"
 cmp results.json "$D/drivers.json"
 echo "Controls and pilot isolated driver replay OK"
 python -IB qualify.py confirm --src "$W/upstream" > "$D/cold.json"
 cmp repeats.json "$D/cold.json"
 echo "Repeat isolated driver replay OK"
 sha256sum ../../docs/webots-pilot.html > "$D/original.sha256"
 python -IB view.py
 sha256sum -c "$D/original.sha256"
fi
