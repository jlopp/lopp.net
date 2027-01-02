"""Regression checks for the index generator's historical page cache."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import generate_ai_index as index


class GitBlobTests(unittest.TestCase):
    def test_batch_matches_single_reads_including_missing_and_non_utf8(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(index, "ROOT", Path(tmp)), \
                patch.object(index, "_GIT_BLOB_CACHE", {}):
            def git(*args):
                subprocess.run(["git", *args], cwd=tmp, check=True)

            git("init", "-q")
            paths = ["missing.html", "empty.php", "bad.html", "has spaces.html"]
            for name, content in zip(paths[1:], [b"", b"\xff", "é\nsecond line".encode()]):
                (Path(tmp) / name).write_bytes(content)
            git("add", ".")
            git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "fixture")

            expected = [index.git_blob_text("HEAD", name) for name in paths]
            index._GIT_BLOB_CACHE.clear()
            with patch.object(subprocess, "check_output", wraps=subprocess.check_output) as calls:
                index.prefetch_git_blobs(["HEAD"], paths)
                actual = [index.git_blob_text("HEAD", name) for name in paths]
                self.assertEqual(expected, actual)
                self.assertEqual(calls.call_count, 1)
