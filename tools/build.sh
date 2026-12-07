#!/bin/sh
# Builds the fixed translation from release 0.2 and the patches in patches/, then audits the result.
# Needs: P5S_GAME_DIR (installed game) and base_ru/ with LINKDATA.BIN and LINKDATA.IDX of release 0.2.
set -e
cd "$(dirname "$0")"
[ -f orig_LINKDATA.IDX ] || python -I extract_index.py
python -I p5s_patch.py build build/final \
    patches/05_manual.json patches/20_proofread.json patches/22_manual.json patches/25_names.json \
    patches/27_terms.json patches/28_codes.json patches/29_names2.json patches/40_shorten.json patches/50_reflow.json
python -I audit.py build/final
