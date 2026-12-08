import os
import tempfile
import unittest
from unittest.mock import patch, Mock

from automat import inv_mechanism


class CachedBareCloneTests(unittest.TestCase):
    def test_existing_clone_refreshes_remote_refs(self):
        with tempfile.TemporaryDirectory() as root:
            dest = os.path.join(root, "repo.git")
            os.mkdir(dest)
            completed = Mock(returncode=0, stdout=b"", stderr=b"")
            with patch.object(inv_mechanism.subprocess, "run", return_value=completed) as run:
                ok, detail = inv_mechanism.git_clone_bare("https://github.com/x/y.git", dest)
            self.assertTrue(ok)
            run.assert_called_once()
            args = run.call_args.args[0]
            self.assertEqual(args, ["git", "-C", dest, "remote", "update", "--prune"])

    def test_refresh_failure_is_not_reported_as_cached_success(self):
        with tempfile.TemporaryDirectory() as root:
            dest = os.path.join(root, "repo.git")
            os.mkdir(dest)
            completed = Mock(returncode=128, stdout=b"", stderr=b"network unavailable")
            with patch.object(inv_mechanism.subprocess, "run", return_value=completed):
                ok, detail = inv_mechanism.git_clone_bare("https://github.com/x/y.git", dest)
            self.assertFalse(ok)
            self.assertIn("network unavailable", detail)


if __name__ == "__main__":
    unittest.main()
