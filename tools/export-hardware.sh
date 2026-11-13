#!/usr/bin/env bash
set -euo pipefail

# Export fabrication, assembly, documentation, and 3D render artifacts for
# KiCad 10 projects in this repository using local kicad-cli or a
# kicad/kicad:10.0 Docker fallback.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

KICAD_DOCKER_IMAGE="${KICAD_DOCKER_IMAGE:-kicad/kicad:10.0}"
OUT_DIR="dist/hardware"
TARGET_PROJECT="all"
FORCE_DOCKER=0

usage() {
  cat <<'EOF'
Usage: tools/export-hardware.sh [options]

Export Gerbers + Excellon drills (.zip), pick-and-place CSV, CSV BOM,
schematic PDF, 3D STEP, and 3D PNG renders for the KiCad 10 projects.

Options:
  -o, --out DIR       Output directory relative to repo root (default: dist/hardware)
  -p, --project NAME  Project to export: all, circuit, protoshield (default: all)
      --docker        Force using Docker image kicad/kicad:10.0 instead of local kicad-cli
  -h, --help          Show this help message

Environment:
  KICAD_DOCKER_IMAGE  Docker image for fallback (default: kicad/kicad:10.0)
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -o|--out)
      OUT_DIR="$2"
      shift 2
      ;;
    -p|--project)
      TARGET_PROJECT="$2"
      shift 2
      ;;
    --docker)
      FORCE_DOCKER=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Error: unknown argument: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

case "$TARGET_PROJECT" in
  all|circuit|protoshield) ;;
  *)
    echo "Error: invalid project '$TARGET_PROJECT' (expected: all, circuit, protoshield)" >&2
    exit 1
    ;;
esac

cd "$REPO_ROOT"

USE_DOCKER=0
if [[ "$FORCE_DOCKER" -eq 1 ]]; then
  USE_DOCKER=1
elif ! command -v kicad-cli >/dev/null 2>&1; then
  USE_DOCKER=1
fi

if [[ "$USE_DOCKER" -eq 1 ]]; then
  if ! command -v docker >/dev/null 2>&1; then
    echo "Error: neither kicad-cli nor docker is available on PATH." >&2
    exit 1
  fi
  echo "Using Docker fallback: ${KICAD_DOCKER_IMAGE}"
else
  echo "Using local kicad-cli: $(command -v kicad-cli)"
fi

run_kicad() {
  if [[ "$USE_DOCKER" -eq 1 ]]; then
    docker run --rm \
      -u "$(id -u):$(id -g)" \
      -e HOME=/tmp \
      -v "${REPO_ROOT}:/workspace" \
      -w /workspace \
      "${KICAD_DOCKER_IMAGE}" \
      kicad-cli "$@"
  else
    kicad-cli "$@"
  fi
}

zip_dir() {
  local src_dir="$1"
  local zip_path="$2"
  rm -f "$zip_path"
  if command -v zip >/dev/null 2>&1; then
    (cd "$src_dir" && zip -qr "${REPO_ROOT}/${zip_path}" .)
  elif command -v python3 >/dev/null 2>&1; then
    python3 - "$src_dir" "$zip_path" <<'PY'
import os, sys, zipfile
src, dst = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zf:
    for root, _, files in os.walk(src):
        for name in sorted(files):
            full = os.path.join(root, name)
            zf.write(full, os.path.relpath(full, src))
PY
  else
    echo "Error: neither zip nor python3 is available to create ${zip_path}" >&2
    exit 1
  fi
}

export_pcb_artifacts() {
  local slug="$1"
  local pcb_path="$2"
  local dest="${OUT_DIR}/${slug}"
  local gerber_dir="${dest}/gerbers"

  mkdir -p "${gerber_dir}" "${dest}/renders"

  echo "==> [${slug}] Exporting Gerbers..."
  run_kicad pcb export gerbers \
    --output "${gerber_dir}/" \
    --layers "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts" \
    --subtract-soldermask \
    --use-drill-file-origin \
    "${pcb_path}"

  echo "==> [${slug}] Exporting Excellon drill files..."
  run_kicad pcb export drill \
    --output "${gerber_dir}/" \
    --format excellon \
    --drill-origin plot \
    --excellon-units mm \
    --generate-map \
    --map-format gerberx2 \
    "${pcb_path}"

  echo "==> [${slug}] Packaging Gerbers + drills zip..."
  zip_dir "${gerber_dir}" "${dest}/${slug}-gerbers.zip"

  echo "==> [${slug}] Exporting Pick-and-Place CSV..."
  run_kicad pcb export pos \
    --output "${dest}/${slug}-pos.csv" \
    --format csv \
    --units mm \
    --side both \
    --use-drill-file-origin \
    "${pcb_path}"

  echo "==> [${slug}] Exporting 3D STEP model..."
  run_kicad pcb export step \
    --output "${dest}/${slug}.step" \
    --subst-models \
    "${pcb_path}"

  echo "==> [${slug}] Rendering 3D PNG views..."
  run_kicad pcb render \
    --output "${dest}/renders/${slug}-top.png" \
    --side top \
    --width 1600 \
    --height 1000 \
    --background transparent \
    --quality high \
    "${pcb_path}"

  run_kicad pcb render \
    --output "${dest}/renders/${slug}-bottom.png" \
    --side bottom \
    --width 1600 \
    --height 1000 \
    --background transparent \
    --quality high \
    "${pcb_path}"
}

export_sch_artifacts() {
  local slug="$1"
  local sch_path="$2"
  local dest="${OUT_DIR}/${slug}"

  mkdir -p "${dest}"

  echo "==> [${slug}] Exporting CSV BOM..."
  run_kicad sch export bom \
    --output "${dest}/${slug}-bom.csv" \
    "${sch_path}"

  echo "==> [${slug}] Exporting schematic PDF..."
  run_kicad sch export pdf \
    --output "${dest}/${slug}-schematic.pdf" \
    "${sch_path}"
}

mkdir -p "${OUT_DIR}"

if [[ "$TARGET_PROJECT" == "all" || "$TARGET_PROJECT" == "circuit" ]]; then
  export_sch_artifacts \
    "bcr2omr-mega2560-circuit" \
    "hardware/BCR2OMR Mega2560 Circuit/BCR2OMR Mega2560 Circuit.kicad_sch"
  export_pcb_artifacts \
    "bcr2omr-mega2560-circuit" \
    "hardware/BCR2OMR Mega2560 Circuit/BCR2OMR Mega2560 Circuit.kicad_pcb"
fi

if [[ "$TARGET_PROJECT" == "all" || "$TARGET_PROJECT" == "protoshield" ]]; then
  export_pcb_artifacts \
    "ks0005-protoshield-v3" \
    "hardware/protoshield-v3/KS0005-reference.kicad_pcb"
fi

echo "Done. Exported hardware artifacts to ${OUT_DIR}/"
