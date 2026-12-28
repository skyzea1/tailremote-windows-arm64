"""Offline checks for release selection and input validation."""
import unittest
from discover import candidates, START
from port import port
from pathlib import Path


def release(tag, time=START, *, pre=False, draft=False):
    return dict(tag_name=tag, published_at=time, prerelease=pre, draft=draft, id=1)


class ReleaseTests(unittest.TestCase):
    def test_catch_up_after_gap(self):
        tags = [release("v2.6.0-rc.1", "2026-12-30T00:00:00Z", pre=True),
                release("v2.5.2", "2026-12-29T00:00:00Z"), release("v2.5.1"),
                release("v2.5.0", "2026-12-25T00:00:00Z"), release("v3.0.0", draft=True)]
        self.assertEqual(candidates(tags, [release("v2.5.1")]), [
            dict(tag="v2.5.2", prerelease=False), dict(tag="v2.6.0-rc.1", prerelease=True)])

    def test_retry_partial_publication(self):
        tag = release("v2.5.1")
        self.assertEqual(candidates([tag], [release("v2.5.1", draft=True)]), [
            dict(tag="v2.5.1", prerelease=False)])
        self.assertEqual(candidates([tag], [tag]), [])

    def test_only_existing_releases(self):
        with self.assertRaises(ValueError):
            candidates([release("v3.0.0", draft=True)], [], "v3.0.0")
        with self.assertRaises(ValueError):
            candidates([], [], "main")

    def test_explicit_older_release(self):
        old = release("v2.5.0", "2026-12-25T00:00:00Z")
        self.assertEqual(candidates([old], []), [])
        self.assertEqual(candidates([old], [], "v2.5.0")[0]["tag"], "v2.5.0")

    def test_validate_version(self):
        with self.assertRaises(ValueError):
            port(Path("."), "v1.2.3/other", "owner/repo")


if __name__ == "__main__":
    unittest.main()
