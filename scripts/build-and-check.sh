#!/usr/bin/env bash
# G4 image build and check (brief phase 4, plan 05-06; DECISIONS D-01, D-02, RO-4).
#
# Run this on the host the owner chose, only after gate G4 is approved. It is never run in the
# build container (no Docker daemon there). It builds the image for both architectures, proves the
# SQLite floor inside the image, proves the process is not root, starts the service on the host
# loopback, polls /healthz and drives the MCP smoke script over Streamable HTTP and stdio.
# No token, key or URL is set here: the smoke run uses a store with no secrets and no scheduler.
set -euo pipefail

if [ "${GLI_G4_APPROVED:-}" != "1" ]; then
  echo "gli: build-and-check runs only after gate G4 is approved (set GLI_G4_APPROVED=1 on the chosen host)" >&2
  exit 2
fi

cd "$(dirname "${BASH_SOURCE[0]}")/.."

PLATFORMS="${GLI_PLATFORMS:-linux/amd64,linux/arm64}"
OCI_TAR="${TMPDIR:-/tmp}/gli-oci.tar"
CONTAINER="gli-check"
VOLUME="gli-check-data"
URL="http://127.0.0.1:18080"
RESULTS=()

record() { RESULTS+=("$1"); echo "== $1"; }

cleanup() {
  docker rm -f "$CONTAINER" >/dev/null 2>&1 || true
  docker volume rm -f "$VOLUME" >/dev/null 2>&1 || true
}
trap cleanup EXIT

summary() {
  echo
  echo "build-and-check summary"
  for line in "${RESULTS[@]}"; do
    echo "  $line"
  done
}

docker version
BASE_DIGEST="$(grep -m1 -o 'sha256:[0-9a-f]*' Dockerfile)"
echo "base image index digest in Dockerfile: ${BASE_DIGEST}"
echo "re-read the digest from the registry now and compare before accepting this build (D-01)"

# 1. Multi-architecture proof: both platforms build from the one Dockerfile.
docker buildx build --platform "$PLATFORMS" --output "type=oci,dest=${OCI_TAR}" .
record "multi-arch build ok (${PLATFORMS}) -> ${OCI_TAR}"

# 2. Native build, loaded into the local daemon.
docker buildx build --load -t gli:check .
record "native build ok (gli:check)"

# 3. SQLite inside the image must meet the WAL-reset floor (equal to gli.store.db.MIN_SQLITE).
SQLITE_VERSION="$(docker run --rm --entrypoint python gli:check -I -c \
  "import sqlite3,sys; print(sqlite3.sqlite_version); sys.exit(0 if sqlite3.sqlite_version_info >= (3, 51, 3) else 1)")"
record "sqlite inside the image: ${SQLITE_VERSION} (floor 3.51.3)"

# 4. The container user must not be root.
UID_IN_IMAGE="$(docker run --rm --entrypoint id gli:check -u)"
if [ "$UID_IN_IMAGE" = "0" ]; then
  echo "gli: the image runs as root" >&2
  exit 1
fi
record "non-root user in the image (uid ${UID_IN_IMAGE})"

# 5. Start the service on the host loopback and poll /healthz for up to 60 seconds.
cleanup
docker run -d --name "$CONTAINER" -p 127.0.0.1:18080:8080 -v "${VOLUME}:/data" \
  gli:check serve --host 0.0.0.0 --port 8080 --no-scheduler >/dev/null
healthy=0
for _ in $(seq 1 60); do
  if curl -fsS -o /dev/null "${URL}/healthz"; then
    healthy=1
    break
  fi
  sleep 1
done
if [ "$healthy" != "1" ]; then
  echo "gli: /healthz did not answer within 60 seconds" >&2
  docker logs "$CONTAINER" >&2 || true
  exit 1
fi
record "healthz answered on ${URL}"

# 6. MCP smoke over Streamable HTTP, then over stdio (the smoke script arrives with plan 05-14).
uv run python scripts/mcp_smoke.py --url "${URL}/mcp"
record "mcp smoke over Streamable HTTP ok"
uv run python scripts/mcp_smoke.py --stdio -- docker run --rm -i -v "${VOLUME}:/data" gli:check mcp
record "mcp smoke over stdio ok"

summary
