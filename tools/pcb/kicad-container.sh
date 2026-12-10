#!/usr/bin/env bash
# Run a command inside the hardware toolchain container (KiCad 10 CLI, pcbnew
# Python, KiCad libraries, Freerouting). Nothing needs installing on the host
# except podman or docker.
#
#   tools/pcb/kicad-container.sh kicad-cli version
#   tools/pcb/kicad-container.sh python3 tools/pcb/netlist.py show x.net
#   tools/pcb/kicad-container.sh freerouting --help
#   tools/pcb/kicad-container.sh            # interactive shell
#
# The repository is mounted at /work and the command runs in the same relative
# directory you call it from. The image is built from
# .devcontainer/hardware/Dockerfile on first use and rebuilt when that file
# changes. Set CONTAINER_ENGINE=docker or =podman to choose an engine.
set -euo pipefail

repo=$(git -C "$(dirname "${BASH_SOURCE[0]}")" rev-parse --show-toplevel)
dockerfile="$repo/.devcontainer/hardware/Dockerfile"

engine=${CONTAINER_ENGINE:-}
if [[ -z "$engine" ]]; then
    if command -v podman >/dev/null 2>&1; then engine=podman
    elif command -v docker >/dev/null 2>&1; then engine=docker
    else echo "kicad-container: need podman or docker" >&2; exit 1
    fi
fi

tag="ha-water-tank-sensor-hw:$(sha256sum "$dockerfile" | cut -c1-12)"
if ! "$engine" image exists "$tag" >/dev/null 2>&1 && \
   ! "$engine" image inspect "$tag" >/dev/null 2>&1; then
    echo "kicad-container: building $tag (first run takes a few minutes)" >&2
    "$engine" build -q -t "$tag" -f "$dockerfile" "$(dirname "$dockerfile")" >&2
    # drop images built from older versions of the Dockerfile
    "$engine" images --format '{{.Repository}}:{{.Tag}}' \
        | grep -E '(^|/)ha-water-tank-sensor-hw:' | grep -v ":${tag#*:}$" \
        | xargs -r "$engine" rmi >/dev/null 2>&1 || true
fi

rel=$(realpath --relative-to="$repo" "$PWD")
[[ "$rel" == ..* ]] && rel=.

args=(run --rm -i
      -v "$repo:/work"
      -w "/work/$rel"
      -e HOME=/tmp/home
      --security-opt label=disable)   # no SELinux relabelling of the repo
[[ -t 0 && -t 1 ]] && args+=(-t)
if [[ "$engine" == podman ]]; then
    args+=(--userns=keep-id)          # files stay owned by the calling user
else
    args+=(--user "$(id -u):$(id -g)")
fi

if [[ $# -eq 0 ]]; then set -- bash; fi
# Fresh $HOME per run: seed KiCad's global library tables so the standard
# symbol/footprint libraries resolve (otherwise ERC/DRC report missing libraries).
setup='cfg="$HOME/.config/kicad/10.0" && mkdir -p "$cfg" &&
for t in sym-lib-table fp-lib-table; do cp /usr/share/kicad/template/$t "$cfg/$t"; done &&
exec "$@"'
exec "$engine" "${args[@]}" "$tag" sh -c "$setup" sh "$@"
