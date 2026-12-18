"""Network-free regression tests for the provider-check diagnostic snapshot."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import provider_check


class ProviderCatalogTest(unittest.TestCase):
    def fixture(self):
        router = Mock()
        router.models = ["fixture/a:free"]
        router.key = "fixture-secret-never-written"
        router.snapshot = {
            "remote": True, "catalog": ["fixture/b:free"],
            "discovered": 1, "reason": "no_match", "models": [[], [], []],
        }
        return router

    def test_no_match_persists_without_another_request(self):
        router = self.fixture()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(provider_check, "STUDIO", root), \
                    patch.object(provider_check, "Router", return_value=router), \
                    patch.object(provider_check, "ProductionModels") as factory, \
                    patch.dict("os.environ", {"FREELLMAPI_EXPERIMENTS": "cover-ab-v1"}), \
                    contextlib.redirect_stdout(io.StringIO()) as output:
                router.enabled = True
                factory.return_value._remote_choice.return_value = (None, "no_match")
                self.assertEqual(provider_check.main(), 2)
                factory.return_value._remote_choice.assert_called_once_with()
            report = (root / "checks/available-models.json").read_text()
            self.assertNotIn(router.key, report)
            self.assertEqual(json.loads(report)["catalog"], ["fixture/b:free"])
            self.assertEqual(json.loads(report)["approved_free_intersection"], [])
            self.assertFalse(json.loads(report)["pricing_and_terms_verified"])
            self.assertEqual(json.loads(output.getvalue())["catalog_snapshot"], "saved")
            router.status.assert_not_called()
            router.call.assert_not_called()

    def test_no_snapshot_does_not_replace_previous_evidence(self):
        router = self.fixture()
        router.snapshot = None
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catalog.json"
            path.write_text("previous")
            self.assertEqual(provider_check.save_catalog(router, path), "not_observed")
            self.assertEqual(path.read_text(), "previous")
            router.status.assert_not_called()

    def test_io_error_does_not_retry(self):
        router = self.fixture()
        with patch.object(provider_check, "atomic_write", side_effect=OSError) as writer:
            self.assertEqual(provider_check.save_catalog(router, Path("unused")), "write_failed")
            writer.assert_called_once()
            router.call.assert_not_called()

    def test_intersection_is_explicit_and_suffix_restricted(self):
        router = self.fixture()
        router.models = ["fixture/a:free", "fixture/paid"]
        router.snapshot["models"][0] = ["fixture/a:free", "fixture/b:free", "fixture/paid"]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catalog.json"
            self.assertEqual(provider_check.save_catalog(router, path), "saved")
            self.assertEqual(json.loads(path.read_text())["approved_free_intersection"], ["fixture/a:free"])


if __name__ == "__main__":
    unittest.main()
