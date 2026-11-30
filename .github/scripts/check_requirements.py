"""Check the integration's manifest.json requirements against PyPI.

Dependabot cannot read Home Assistant's manifest.json, so this script fills
that gap: every pinned requirement is compared with the latest stable PyPI
release. Safe updates are applied to manifest.json with --bump so the caller
can open a pull request; anything that may change behaviour (a different
major version, or a 0.x minor which semver treats as breaking) is only
reported for human review.

Output lines are pipe-separated so the workflow can parse them:
    SAFE|<name>|<current>|<latest>      same-major update, safe to propose
    REVIEW|<name>|<current>|<latest>    cross-major (or 0.x cross-minor) update
    UNCHANGED|<name>|<version>          already on the latest stable release
    SKIP|<name>|<reason>                requirement not understood by this script
    ERROR|<name>|<reason>               PyPI lookup failed
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

from packaging.version import InvalidVersion, Version

MANIFEST = (
    Path(__file__).resolve().parents[2]
    / "custom_components"
    / "cn_im_hub"
    / "manifest.json"
)
PYPI_API = "https://pypi.org/pypi/{name}/json"
_REQ_RE = re.compile(
    r"^(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)\s*(?P<op>>=|==|~=|>)\s*(?P<version>[0-9][^\s,;]*)\s*$"
)


def fetch_latest_stable(name: str) -> str | None:
    """Return the latest non-prerelease version on PyPI, or None on failure."""
    try:
        with urllib.request.urlopen(PYPI_API.format(name=name), timeout=30) as resp:
            data = json.load(resp)
    except Exception:
        return None
    version = str(data.get("info", {}).get("version") or "").strip()
    if not version:
        return None
    try:
        if Version(version).is_prerelease:
            return None
    except InvalidVersion:
        pass
    return version


def parse_requirements(requirements: list[str]) -> list[tuple[str, str, str]]:
    """Yield (name, operator, version) for the requirement specs we understand."""
    parsed: list[tuple[str, str, str]] = []
    for raw in requirements:
        match = _REQ_RE.match(str(raw).strip())
        if match:
            parsed.append((match["name"], match["op"], match["version"]))
    return parsed


def is_safe_update(current: Version, latest: Version) -> bool:
    """Same major version; for 0.x, also the same minor (minor = breaking)."""
    if latest <= current:
        return False
    if current.major != latest.major:
        return False
    if current.major == 0 and current.minor != latest.minor:
        return False
    return True


def bump_requirements(requirements: list[str], target: str, latest: str) -> list[str]:
    updated: list[str] = []
    for raw in requirements:
        match = _REQ_RE.match(str(raw).strip())
        if match and match["name"] == target:
            updated.append(f"{match['name']}{match['op']}{latest}")
        else:
            updated.append(str(raw))
    return updated


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", action="store_true", help="compare against PyPI and print findings")
    parser.add_argument(
        "--bump",
        metavar="NAME",
        action="append",
        default=[],
        help="rewrite manifest.json pinning NAME to its latest stable release",
    )
    args = parser.parse_args()

    raw_manifest = MANIFEST.read_text(encoding="utf-8")
    manifest = json.loads(raw_manifest)
    requirements = list(manifest.get("requirements", []))
    parsed = parse_requirements(requirements)
    recognized = {name for name, _op, _version in parsed}

    for spec in requirements:
        if not any(str(spec).strip().startswith(name) for name in recognized):
            print(f"SKIP|{spec}|unsupported requirement syntax")

    findings: dict[str, str] = {}
    fetch_errors = 0
    for name, _op, current in parsed:
        latest = fetch_latest_stable(name)
        if latest is None:
            fetch_errors += 1
            print(f"ERROR|{name}|pypi lookup failed")
            continue
        try:
            current_v = Version(current)
            latest_v = Version(latest)
        except InvalidVersion:
            print(f"ERROR|{name}|unparseable version {latest!r}")
            fetch_errors += 1
            continue
        if latest_v <= current_v:
            print(f"UNCHANGED|{name}|{current}")
            continue
        if is_safe_update(current_v, latest_v):
            findings[name] = latest
            print(f"SAFE|{name}|{current}|{latest}")
        else:
            print(f"REVIEW|{name}|{current}|{latest}")

    if args.bump:
        for target in args.bump:
            if target not in findings:
                print(f"ERROR|{target}|no safe update found; refusing to bump", file=sys.stderr)
                return 1
        new_requirements = requirements
        for target in args.bump:
            new_requirements = bump_requirements(new_requirements, target, findings[target])
            print(f"BUMPED|{target}|{findings[target]}")
        manifest["requirements"] = new_requirements
        rendered = json.dumps(manifest, ensure_ascii=False, indent=2)
        if raw_manifest.endswith("\n"):
            rendered += "\n"
        MANIFEST.write_text(rendered, encoding="utf-8")

    # Every lookup failing is a broken run, not a clean "nothing to do".
    if parsed and fetch_errors == len(parsed):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
