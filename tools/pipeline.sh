#!/bin/sh
# Builds the final translation archive from the pristine translator archive and all patches, then audits it.
set -e
cd "$(dirname "$0")"
A="patches/05_manual.json patches/20_proofread.json patches/22_manual.json patches/25_names.json patches/27_terms.json patches/28_codes.json"
python -I p5s_patch.py build build/stageA $A
python -I names.py build/stageA patches/29_names2.json
python -I p5s_patch.py build build/stageB $A patches/29_names2.json
python -I merge_shorten.py build/stageB patches/40_shorten.json
python -I p5s_patch.py build build/stageC $A patches/29_names2.json patches/40_shorten.json
python -I reflow.py build/stageC work_stuck_final.json
mv patches/10_reflow.json patches/50_reflow.json
python -I p5s_patch.py build build/final $A patches/29_names2.json patches/40_shorten.json patches/50_reflow.json
python -I audit.py build/final
