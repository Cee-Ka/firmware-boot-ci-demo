#!/usr/bin/env bash
set -euo pipefail

if (($# < 2)); then
    echo "usage: $0 IMAGE COMMAND [ARG ...]" >&2
    exit 2
fi

image=$1
shift
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
container=$(docker create --interactive --workdir /workspace "$image" \
    sh -c 'mkdir -p build && tar -xf - -C /workspace && exec "$@"' sh "$@")
temporary_output=
cleanup() {
    if [[ -n "$temporary_output" ]]; then
        rm -rf "$temporary_output"
    fi
    docker rm -f "$container" >/dev/null 2>&1 || true
}
trap cleanup EXIT

set +e
tar -C "$root" --exclude=.git -cf - . | docker start --attach --interactive "$container"
status=$?
set -e

temporary_output=$(mktemp -d "$root/.container-output.XXXXXX")
if docker cp "$container:/workspace/build/." "$temporary_output/"; then
    rm -rf "$root/build"
    mv "$temporary_output" "$root/build"
    temporary_output=
else
    status=1
fi

docker rm "$container" >/dev/null
trap - EXIT
exit "$status"
