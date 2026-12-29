import hashlib
from pathlib import Path
import tempfile
import unittest

from preflight_goal53_presentation import check_file


class PreflightFileTests(unittest.TestCase):
    def test_hash_and_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "film"
            with self.assertRaisesRegex(ValueError, "Missing"):
                check_file(path)
            path.touch()
            with self.assertRaisesRegex(ValueError, "Empty"):
                check_file(path)
            path.write_bytes(b"runtime footage")
            expected = hashlib.sha256(b"runtime footage").hexdigest()
            self.assertEqual(check_file(path, expected), expected)
            with self.assertRaisesRegex(ValueError, "Hash mismatch"):
                check_file(path, "incorrect")


if __name__ == "__main__":
    unittest.main()
