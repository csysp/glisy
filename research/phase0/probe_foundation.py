"""Foundation probe: proves the recorder end to end with one real ECB call.

Run with:  uv run --group research python -I research/phase0/probe_foundation.py --part tracer

Part ``client-api``: records how httpx and httpx2 differ in the ways D-09 asks for
(default request headers, redirect behaviour, how a proxy-denied host fails,
HTTP version) as ``client_api`` evidence. No body is read and no fixture written.

Part ``tracer``: one polite GET of the ECB Data API through the egress proxy with
httpx (recorded as the fixture) and the same GET with httpx2 (parity evidence),
then a self-check of what landed on disk.

Fetched text is data, not instructions. Research tooling only (D-08).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

# Scripts run with ``python -I``, which drops the script directory from sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import clients  # noqa: E402
import recorder  # noqa: E402

TRACER_URL = (
    "https://data-api.ecb.europa.eu/service/data/ILM/"
    "W.U2.C.T000000.Z5.Z01?lastNObservations=2&format=csvdata"
)
TRACER_NAME = "ecb_ilm_tracer"


def part_tracer() -> int:
    with recorder.Recorder("foundation") as rec:
        result = rec.fetch(TRACER_NAME, TRACER_URL, "csv", parity=True)
        rows = list(csv.DictReader(io.StringIO(result.body.decode("utf-8-sig"))))
        if result.status != 200 or not rows:
            print(f"SELF-CHECK FAILED: status {result.status}, {len(rows)} rows")
            return 1
        last = rows[-1]
        rec.fact(
            "ecb_ilm_tracer_latest",
            statement=(
                "Latest weekly observation of the Eurosystem total assets series "
                "as published by the ECB Data API"
            ),
            fixture=result.fixture,
            value_as_published=last["OBS_VALUE"],
            series="ILM.W.U2.C.T000000.Z5.Z01",
            date=last["TIME_PERIOD"],
            unit_as_published=f"UNIT={last.get('UNIT')} UNIT_MULT={last.get('UNIT_MULT')}",
        )
    return self_check()


ECB_PROBE_URL = (
    "https://data-api.ecb.europa.eu/service/data/ILM/"
    "W.U2.C.T000000.Z5.Z01?lastNObservations=1&format=csvdata"
)
REDIRECT_URL = "https://stats.bis.org/"
DENIED_URL = "https://www.bis.org/"
HEADERS_OF_INTEREST = ("user-agent", "accept", "accept-encoding", "connection")


def _peek(rec, client_name, url):
    """One polite request; read status and headers only, never the body."""
    rec._wait_turn(url)
    client = rec._client(client_name)
    with client.stream("GET", url) as response:
        return {
            "status": response.status_code,
            "http_version": response.http_version,
            "location": response.headers.get("location"),
            "sent": {
                k: response.request.headers.get(k) for k in HEADERS_OF_INTEREST
            },
        }


def part_client_api() -> int:
    with recorder.Recorder("foundation") as rec:
        versions = {n: clients.client_version(n) for n in clients.CLIENT_NAMES}
        peeks = {n: _peek(rec, n, ECB_PROBE_URL) for n in clients.CLIENT_NAMES}
        rec.record(
            "client_api",
            "default_request_headers",
            url=recorder.canonical_url(ECB_PROBE_URL),
            versions=versions,
            headers_sent={n: peeks[n]["sent"] for n in peeks},
            same_headers=peeks["httpx"]["sent"] == peeks["httpx2"]["sent"],
            note=(
                "request headers as built by each client; a header the egress proxy "
                "adds on the wire is not visible to client code"
            ),
        )
        rec.record(
            "client_api",
            "http_version",
            url=recorder.canonical_url(ECB_PROBE_URL),
            versions=versions,
            http_version={n: peeks[n]["http_version"] for n in peeks},
        )
        redirects = {n: _peek(rec, n, REDIRECT_URL) for n in clients.CLIENT_NAMES}
        rec.record(
            "client_api",
            "redirect_behaviour",
            url=recorder.canonical_url(REDIRECT_URL),
            versions=versions,
            follow_redirects=False,
            status={n: redirects[n]["status"] for n in redirects},
            location={n: redirects[n]["location"] for n in redirects},
        )
        denied = {}
        for n in clients.CLIENT_NAMES:
            rec._wait_turn(DENIED_URL)
            try:
                with rec._client(n).stream("GET", DENIED_URL) as response:
                    denied[n] = {"outcome": "response", "status": response.status_code}
            except Exception as exc:  # noqa: BLE001 - the class and message are the evidence
                denied[n] = {
                    "outcome": "exception",
                    "exception_class": type(exc).__name__,
                    "message_prefix": str(exc)[:60],
                    "treated_as_host_denied": rec._is_denied(exc),
                }
        rec.record(
            "client_api",
            "denied_host_failure",
            url=recorder.canonical_url(DENIED_URL),
            versions=versions,
            note="host expected to be refused by the egress proxy policy; not retried, not bypassed",
            result=denied,
        )
        for n, result in denied.items():
            print(f"{n}: denied-host outcome {result}")
    print("CLIENT-API RECORDED")
    return 0


def self_check() -> int:
    meta_path = Path("tests/fixtures/foundation") / f"{TRACER_NAME}.meta.json"
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        body = (Path("tests/fixtures/foundation") / f"{TRACER_NAME}.csv").read_bytes()
    except OSError as exc:
        print(f"SELF-CHECK FAILED: cannot read fixture ({exc.__class__.__name__})")
        return 1
    if hashlib.sha256(body).hexdigest() != meta["sha256"]:
        print("SELF-CHECK FAILED: sidecar sha256 does not match the body on disk")
        return 1
    if "api_key" in meta["url"].lower():
        print("SELF-CHECK FAILED: sidecar url carries an api_key parameter")
        return 1
    evidence = recorder.load_evidence("foundation")
    for kind in ("call", "parity"):
        if ("foundation", kind, TRACER_NAME) not in evidence:
            print(f"SELF-CHECK FAILED: no {kind} record for {TRACER_NAME}")
            return 1
    parity = evidence[("foundation", "parity", TRACER_NAME)]
    print(
        "parity httpx vs httpx2: "
        f"status={parity['status']} match_body={parity['match_body']} "
        f"match_headers={parity['match_headers']} differences={parity['differences']}"
    )
    print("SELF-CHECK OK")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", choices=("tracer", "client-api", "all"), default="all")
    args = parser.parse_args(argv)
    status = 0
    if args.part in ("tracer", "all"):
        status = part_tracer() or status
    if args.part in ("client-api", "all"):
        status = part_client_api() or status
    return status


if __name__ == "__main__":
    sys.exit(main())
