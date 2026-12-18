import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import capture_storage as storage


class CaptureStorageTests(unittest.TestCase):
    def test_limits_raw_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "chunk_0000.bgra").write_bytes(b"123")
            with patch.object(storage, "MAX_RAW_BYTES", 2):
                with self.assertRaises(RuntimeError):
                    storage.check_storage(directory)

    def test_requires_free_space(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(storage, "MIN_FREE_BYTES", 10**30):
                with self.assertRaises(RuntimeError):
                    storage.check_storage(Path(tmp))

    def test_cleanup_preserves_manifest_and_other_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            video = directory / "video.mp4"
            video.write_bytes(b"encoded")
            manifest = directory / "capture-complete.json"
            manifest.write_text("{}")
            raw = directory / "chunk_0000.bgra"
            raw.write_bytes(b"raw")
            other = directory / "other.bgra"
            other.write_bytes(b"keep")
            storage.remove_encoded_raw(directory, video)
            self.assertFalse(raw.exists())
            self.assertTrue(manifest.exists())
            self.assertTrue(other.exists())

    def test_cleanup_requires_video_and_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            raw = directory / "frames.bgra"
            raw.write_bytes(b"raw")
            with self.assertRaises(ValueError):
                storage.remove_encoded_raw(directory, directory / "missing.mp4")
            self.assertTrue(raw.exists())


if __name__ == "__main__":
    unittest.main()
