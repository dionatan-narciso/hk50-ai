"""Exercise the public CLI with synthetic files, without any provider calls."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "preflight_research_data.py"


class OfflinePreflightTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.manifest_path = Path(workspace.name) / "manifest.json"
        self.artifact = Path(workspace.name) / "prices.txt"
        content = b"synthetic fixture, not market data\n"
        self.artifact.write_bytes(content)
        self.manifest = {
            "version": 1,
            "source": {"provider": "fixture", "dataset_id": "example", "dataset_version": "1",
                       "manifest_owner": "synthetic"},
            "instrument": {"symbol": "DEMO", "kind": "listed-future", "venue": "fixture",
                           "contract_id": "DEMO209912"},
            "rights": {"status": "review_recorded", "terms_version": "fixture",
                       "review_reference": "fixture", "uses": ["execution-research"]},
            "sha256": hashlib.sha256(content).hexdigest(),
        }

    def check(self, errors=(), *, raw=None, use="execution-research"):
        self.manifest_path.write_text(json.dumps(self.manifest) if raw is None else raw, encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(SCRIPT), str(self.manifest_path), str(self.artifact), "--use", use],
            check=False, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 1 if errors else 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "status": "blocked" if errors else "preflight_passed",
            "errors": list(errors), "qualification": "not_established",
        })

    def test_matching_synthetic_artifact(self):
        self.check()

    def test_bad_and_duplicate_json(self):
        for raw in ("{", '{"version":1,"version":2}'):
            with self.subTest(raw=raw):
                self.check(("invalid_manifest",), raw=raw)

    def test_boolean_schema_version_is_rejected(self):
        self.manifest["version"] = True
        self.check(("unsupported_manifest",))

    def test_missing_provenance(self):
        self.manifest["source"]["dataset_version"] = "  "
        self.check(("missing_provenance",))

    def test_missing_contract_identity(self):
        del self.manifest["instrument"]["contract_id"]
        self.check(("missing_contract_identity",))

    def test_cash_index_reference_never_supports_execution(self):
        self.manifest["instrument"] = {"symbol": "^HSI", "kind": "cash-index"}
        self.check(("not_an_execution_instrument",))
        self.manifest["instrument"]["kind"] = "listed-future"
        self.check(("not_an_execution_instrument",))

    def test_cash_index_can_pass_signal_preflight(self):
        self.manifest["instrument"] = {"symbol": "^HSI", "kind": "cash-index"}
        self.manifest["rights"]["uses"] = ["signal-research"]
        self.check(use="signal-research")

    def test_rights_failure_precedes_artifact_read(self):
        self.manifest["rights"]["status"] = "pending"
        self.artifact.unlink()
        self.check(("missing_rights_review",))

    def test_rights_must_match_requested_use(self):
        self.manifest["rights"]["uses"] = ["signal-research"]
        self.check(("intended_use_not_recorded",))

    def test_missing_artifact(self):
        self.artifact.unlink()
        self.check(("artifact_unreadable",))

    def test_invalid_digest(self):
        self.manifest["sha256"] = "unverified"
        self.check(("invalid_sha256",))

    def test_tampered_artifact(self):
        self.artifact.write_bytes(b"changed")
        self.check(("sha256_mismatch",))
