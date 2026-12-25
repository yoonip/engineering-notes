import math
from pathlib import Path
import sys
import tempfile
import unittest
from lab import ber_upper, run_case, snapshot


class LabTests(unittest.TestCase):
    def test_ber(self):
        self.assertAlmostEqual(ber_upper(1), 0.95)
        self.assertTrue(math.isclose(ber_upper(3750000000000), 7.988619396e-13, rel_tol=1e-8))

    def test_bad_ber(self):
        for n, c in ((0, .95), (-1, .95), (10, 1), (10, 0), (1.5, .95)):
            with self.assertRaises(ValueError):
                ber_upper(n, c)

    def test_snapshot_mock(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = root / "0000:01:00.0"
            p.mkdir()
            (p / "vendor").write_text("0x10ee\n")
            r = snapshot(p.name, root)
            self.assertEqual(r["status"], "OBSERVED")
            self.assertEqual(r["attributes"]["vendor"]["value"], "0x10ee")
            self.assertIn("unavailable", r["attributes"]["device"])
            self.assertEqual(snapshot("0000:02:00.0", root)["status"], "BLOCKED")
            with self.assertRaises(ValueError):
                snapshot("../bad", root)

    def test_exit_and_timeout(self):
        self.assertEqual(run_case([sys.executable, "-c", "raise SystemExit(1)"], 1)["status"], "PASS")
        self.assertEqual(run_case([sys.executable, "-c", "raise SystemExit(1)"], 0)["status"], "FAIL")
        self.assertEqual(run_case([sys.executable, "-c", "import time; time.sleep(2)"], 0, .1)["reason"], "timeout")
        self.assertEqual(run_case(["/nonexistent/validation-tool"], 0)["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
