#!/bin/bash
# End-to-end PromptTTS benchmark pipeline: generate clips for every system, score
# adherence + naturalness, fit both leaderboards. Every stage is resumable --
# checkpoints per item, so re-running after an interruption picks up where it left off.
#
# VoxCPM2, Parler-TTS, and Maya1 typically need their own virtualenvs (dependency
# conflicts with each other / with the main environment) -- override VOXCPM_PYTHON_BIN,
# PARLER_PYTHON_BIN, MAYA1_PYTHON_BIN if so.
set -uo pipefail
cd "$(dirname "$0")"

: "${GEMINI_API_KEY:?set GEMINI_API_KEY before running}"
PY="${PYTHON_BIN:-python3}"
VOXCPM_PY="${VOXCPM_PYTHON_BIN:-$PY}"
PARLER_PY="${PARLER_PYTHON_BIN:-$PY}"
MAYA1_PY="${MAYA1_PYTHON_BIN:-$PY}"

FULL_MODELS=(gemini voxcpm qwen3 maya1 openai parler)   # scored on all 200 prompts
PARTIAL_MODEL=elevenlabs
PARTIAL_N=51                                             # plan-capped coverage

echo "=== pipeline started $(date -u +%FT%TZ) ==="

echo "--- stage 1: generate clips ---"
"$VOXCPM_PY" gen_voxcpm.py 200
"$PARLER_PY" gen_parler.py 200
"$PY" gen_qwen3.py 200
"$MAYA1_PY" gen_maya1.py 200
"$PY" gen_closed.py openai
"$PY" gen_closed.py gemini
"$PY" gen_closed.py elevenlabs

echo "--- stage 2: adherence, every system ---"
for m in "${FULL_MODELS[@]}" "$PARTIAL_MODEL"; do
    echo "=== ADHERENCE: $m ==="
    "$PY" eval_adherence.py "$m" 200
done

echo "--- stage 3: naturalness, all 21 pairs ---"
for ((i = 0; i < ${#FULL_MODELS[@]}; i++)); do
    for ((j = i + 1; j < ${#FULL_MODELS[@]}; j++)); do
        a="${FULL_MODELS[$i]}"; b="${FULL_MODELS[$j]}"
        echo "=== NATURALNESS: $a vs $b ==="
        "$PY" eval_naturalness.py "$a" "$b" 200
    done
done
for m in "${FULL_MODELS[@]}"; do
    echo "=== NATURALNESS: $m vs $PARTIAL_MODEL ==="
    "$PY" eval_naturalness.py "$m" "$PARTIAL_MODEL" "$PARTIAL_N"
done

echo "--- stage 4: fit both leaderboards ---"
"$PY" fit_and_report.py
"$PY" fit_and_report.py --with-elevenlabs

echo "PIPELINE_DONE $(date -u +%FT%TZ)"
