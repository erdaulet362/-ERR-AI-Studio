import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from production_env import build_env, DEFAULT_URL


class ProductionEnvTest(unittest.TestCase):
    def test_allowlist_preserves_secret_and_explicit_empty_allowlist(self):
        result=build_env({"FREELLMAPI_URL":"http://127.0.0.1:8080/v1",
                          "FREELLMAPI_KEY":"fixture-only","FREE_MODELS":"",
                          "ANOTHER_SECRET":"fixture-never-forward","PYTHONPATH":"/path/ignored"})
        self.assertEqual(result["FREELLMAPI_KEY"],"fixture-only")
        self.assertEqual(result["FREE_MODELS"],"")
        self.assertNotIn("ANOTHER_SECRET",result)
        self.assertNotIn("/path/ignored",result["PYTHONPATH"])

    def test_default_url_without_fabricated_key(self):
        result=build_env({})
        self.assertEqual(result["FREELLMAPI_URL"],DEFAULT_URL)
        self.assertNotIn("FREELLMAPI_KEY",result)


if __name__=="__main__":
    unittest.main()
