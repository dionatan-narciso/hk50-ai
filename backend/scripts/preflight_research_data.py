"""Offline integrity and declared-permission check, not a data approval."""
import argparse
import hashlib
import json
from pathlib import Path
import re


USES = {"signal-research", "execution-research"}
KINDS = {"cash-index", "listed-future"}


def _unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate field")
        result[key] = value
    return result


def _has_text(obj, fields):
    return all(isinstance(obj.get(field), str) and obj[field].strip() for field in fields)


def preflight(manifest_path: Path, artifact_path: Path, intended_use: str) -> list[str]:
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"), object_pairs_hook=_unique_fields)
    except (OSError, ValueError, RecursionError):
        return ["invalid_manifest"]
    if not isinstance(manifest, dict) or type(manifest.get("version")) is not int or manifest["version"] != 1:
        return ["unsupported_manifest"]

    errors = []
    source = manifest.get("source")
    if not isinstance(source, dict) or not _has_text(
        source, ("provider", "dataset_id", "dataset_version", "manifest_owner")
    ):
        errors.append("missing_provenance")
    instrument = manifest.get("instrument")
    if (
        not isinstance(instrument, dict)
        or not _has_text(instrument, ("symbol", "kind"))
        or instrument["kind"] not in KINDS
    ):
        errors.append("invalid_instrument")
    elif intended_use == "execution-research":
        if instrument["kind"] != "listed-future" or instrument["symbol"].strip().upper() == "^HSI":
            errors.append("not_an_execution_instrument")
        elif not _has_text(instrument, ("venue", "contract_id")):
            errors.append("missing_contract_identity")

    rights = manifest.get("rights")
    if (
        not isinstance(rights, dict)
        or rights.get("status") != "review_recorded"
        or not _has_text(rights, ("terms_version", "review_reference"))
    ):
        errors.append("missing_rights_review")
    else:
        uses = rights.get("uses")
        if (
            intended_use not in USES
            or not isinstance(uses, list)
            or any(not isinstance(use, str) or use not in USES for use in uses)
            or intended_use not in uses
        ):
            errors.append("intended_use_not_recorded")

    digest = manifest.get("sha256")
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        errors.append("invalid_sha256")
    if errors:
        return errors  # Never open the artifact when declared rights or provenance fail.
    try:
        if not artifact_path.is_file():
            return ["artifact_unreadable"]
        with artifact_path.open("rb") as artifact:
            actual = hashlib.file_digest(artifact, "sha256").hexdigest()
    except OSError:
        return ["artifact_unreadable"]
    return [] if actual == digest else ["sha256_mismatch"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("artifact", type=Path)
    parser.add_argument("--use", required=True, choices=sorted(USES))
    args = parser.parse_args()
    errors = preflight(args.manifest, args.artifact, args.use)
    print(json.dumps({"status": "blocked" if errors else "preflight_passed", "errors": errors,
                      "qualification": "not_established"}))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
