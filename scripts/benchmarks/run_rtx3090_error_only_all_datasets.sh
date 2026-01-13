#!/usr/bin/env bash
set -euo pipefail

# Local (no Slurm) runner for RTX3090 timing numbers across ALL datasets/scenes.
# Runs ONLY the "error_only" method (opacity-only, no hybrid, EMA=0.9) at 30k,
# and records wall-clock time to reach 10k and 30k via train.py -> timing.yml.
#
# Defaults:
# - Uses output/benchmark_scenes.txt to discover scenes (synthetic + real, 25/50/75 views)
# - Runs VIEWS_LIST="25 50 75"
# - Runs DATASETS_LIST="synthetic_dataset real_dataset"
#
# Path rewriting for rented machines:
# The repo's scene list uses /scratch/elrawy/r2_gaussian/data/...
# On your rented instance, set:
#   PATH_REWRITE_FROM=/scratch/elrawy/r2_gaussian/data
#   PATH_REWRITE_TO=/path/to/your/data
#
# Example:
#   export PYTHON=python
#   export OUT_ROOT=./output_rtx3090_error_only_all
#   export PATH_REWRITE_FROM=/scratch/elrawy/r2_gaussian/data
#   export PATH_REWRITE_TO=/mnt/data
#   bash scripts/benchmarks/run_rtx3090_error_only_all_datasets.sh

PYTHON="${PYTHON:-python}"
SCENES_FILE="${SCENES_FILE:-/home/elrawy/scratch/r2_gaussian/output/benchmark_scenes.txt}"
OUT_ROOT="${OUT_ROOT:-/home/elrawy/scratch/r2_gaussian/output_rtx3090_error_only_all}"
ITERATIONS="${ITERATIONS:-30000}"
VIEWS_LIST="${VIEWS_LIST:-25 50 75}"
DATASETS_LIST="${DATASETS_LIST:-synthetic_dataset real_dataset}"

PATH_REWRITE_FROM="${PATH_REWRITE_FROM:-}"
PATH_REWRITE_TO="${PATH_REWRITE_TO:-}"

SKIP_EXISTING="${SKIP_EXISTING:-1}"

if [[ ! -f "$SCENES_FILE" ]]; then
  echo "ERROR: SCENES_FILE not found: $SCENES_FILE"
  exit 2
fi

mkdir -p "$OUT_ROOT"

echo "== RTX3090 timing run (error-only, all datasets/scenes) =="
echo "SCENES_FILE=$SCENES_FILE"
echo "OUT_ROOT=$OUT_ROOT"
echo "ITERATIONS=$ITERATIONS"
echo "VIEWS_LIST=$VIEWS_LIST"
echo "DATASETS_LIST=$DATASETS_LIST"
echo "PATH_REWRITE_FROM=${PATH_REWRITE_FROM:-<none>}"
echo "PATH_REWRITE_TO=${PATH_REWRITE_TO:-<none>}"
echo "SKIP_EXISTING=$SKIP_EXISTING"
echo ""

# Common training flags (match benchmark_array.sbatch)
COMMON_FLAGS=(
  --densify_from_iter 500
  --densification_interval 75
  --prune_from_iter 500
  --density_min_threshold 1e-5
  --density_min_threshold_late 2e-5
  --density_min_threshold_late_iter 3500
  --densify_scale_threshold 0.1
  --max_num_gaussians 800000
)

# "error-only" method (opacity-only, no hybrid, EMA=0.9) + thresholds used in prior benchmarks
ERROR_ONLY_FLAGS=(
  --use_error_densification
  --error_ema_decay 0.9
  --densify_grad_threshold 4e-5
  --densify_grad_threshold_end 2.5e-5
  --error_densify_threshold 3.5e-5
  --error_densify_threshold_end 2e-5
)

rewrite_path() {
  local p="$1"
  if [[ -n "${PATH_REWRITE_FROM}" && -n "${PATH_REWRITE_TO}" ]]; then
    # replace only a leading prefix
    if [[ "$p" == "$PATH_REWRITE_FROM"* ]]; then
      echo "${PATH_REWRITE_TO}${p#$PATH_REWRITE_FROM}"
      return 0
    fi
  fi
  echo "$p"
}

for ds in $DATASETS_LIST; do
  for v in $VIEWS_LIST; do
    echo ""
    echo "=== Dataset=$ds  Views=${v}v ==="
    # Filter scene list by dataset and view count
    mapfile -t scenes < <(grep -E "/${ds}/cone_ntrain_${v}_angle_360/" "$SCENES_FILE" | sed '/^\s*$/d')
    echo "Found ${#scenes[@]} scenes"
    if [[ ${#scenes[@]} -eq 0 ]]; then
      continue
    fi

    for scene in "${scenes[@]}"; do
      scene="$(echo "$scene" | tr -d '\r')"
      scene_local="$(rewrite_path "$scene")"
      scene_name="$(basename "$scene_local")"

      MODEL_DIR="$OUT_ROOT/error_only_${ds}_${v}v_${ITERATIONS}/${scene_name}"
      mkdir -p "$MODEL_DIR"

      if [[ "$SKIP_EXISTING" == "1" && -f "$MODEL_DIR/timing.yml" ]]; then
        # Skip if we already have 30k timing
        if "$PYTHON" - <<PY >/dev/null 2>&1
import yaml
from pathlib import Path
p=Path("$MODEL_DIR/timing.yml")
d=yaml.safe_load(p.read_text()) or {}
ms=d.get("milestones",{})
assert "iter_030000" in ms
PY
        then
          echo "SKIP (already has iter_030000): $MODEL_DIR"
          continue
        fi
      fi

      if [[ ! -d "$scene_local" && ! -f "$scene_local" ]]; then
        echo "ERROR: scene path missing after rewrite: $scene_local"
        echo "  original: $scene"
        echo "  rewrite : $scene_local"
        exit 3
      fi

      echo ""
      echo "==> $ds ${v}v  scene=$scene_local"
      echo "==> model_dir=$MODEL_DIR"

      # Run from repo root so relative imports work.
      (cd "$(dirname "$0")/../.." && \
        PYTHONPATH="$(pwd)" "$PYTHON" train.py \
          -s "$scene_local" \
          -m "$MODEL_DIR" \
          --iterations "$ITERATIONS" \
          --test_iterations 10000 30000 \
          --checkpoint_iterations 10000 \
          "${COMMON_FLAGS[@]}" \
          "${ERROR_ONLY_FLAGS[@]}")
    done
  done
done

echo ""
echo "Done. Next, summarize with:"
echo "  python scripts/benchmarks/summarize_timing.py --model-root \"$OUT_ROOT\" --out-csv \"$OUT_ROOT/timing_all.csv\" --out-md \"$OUT_ROOT/timing_all.md\""

