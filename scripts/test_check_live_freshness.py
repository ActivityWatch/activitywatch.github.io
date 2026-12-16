#!/usr/bin/env python3
"""Offline tests for check-live-freshness.py, including the 2026-10/11 outage."""

import importlib.util
import unittest
from datetime import datetime, timezone
from pathlib import Path

_SCRIPT = Path(__file__).resolve().parent / "check-live-freshness.py"
_spec = importlib.util.spec_from_file_location("check_live_freshness", _SCRIPT)
cf = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(cf)


def t(s: str) -> datetime:
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)


def rel(tag, created, published=None, pre=False, draft=False):
    return {"tag_name": tag, "created_at": created + "Z", "published_at": (published or created) + "Z",
            "prerelease": pre, "draft": draft}


# Real release data (ActivityWatch/activitywatch), trimmed.
RELEASES = [
    rel("v0.14.1", "2026-10-10T17:50:08", "2026-10-10T19:18:45"),
    rel("v0.14.0b5-research", "2026-09-09T08:42:57", pre=True),
    rel("v0.14.2", "2026-11-09T16:12:52", "2026-11-10T08:19:26"),
]
HTML = '<h3 class="mt-4 mb-2">ActivityWatch v0.14.1</h3><h3 class="mt-3">Nightly builds</h3>'


class TestFreshness(unittest.TestCase):
    def test_served_version(self):
        self.assertEqual(cf.served_version(HTML), "v0.14.1")
        self.assertIsNone(cf.served_version("<h3>Downloads</h3>"))

    def test_fresh(self):
        self.assertEqual(cf.problems(t("2026-10-27T12:00"), t("2026-10-26T18:54"), "v0.14.1", RELEASES[:2]), [])

    def test_normal_gap_is_fine(self):
        # largest gap outside the outage was 31.6 h
        self.assertEqual(cf.problems(t("2026-12-01T16:00"), t("2026-11-30T08:52"), "v0.14.1", RELEASES[:2]), [])

    def test_outage_deploy_age(self):
        # last deploy before the outage: 2026-10-26 18:54; fires once 72 h have passed
        self.assertEqual(cf.problems(t("2026-10-29T18:00"), t("2026-10-26T18:54"), "v0.14.1", RELEASES[:2]), [])
        p = cf.problems(t("2026-10-29T19:00"), t("2026-10-26T18:54"), "v0.14.1", RELEASES[:2])
        self.assertEqual(len(p), 1)
        self.assertIn("not deploying", p[0])

    def test_stale_version_after_grace(self):
        p = cf.problems(t("2026-11-12T09:00"), t("2026-11-12T08:00"), "v0.14.1", RELEASES)
        self.assertEqual(len(p), 1)
        self.assertIn("v0.14.2 was published", p[0])

    def test_new_release_within_grace(self):
        self.assertEqual(cf.problems(t("2026-11-11T08:00"), t("2026-11-11T07:00"), "v0.14.1", RELEASES), [])

    def test_prerelease_and_draft_ignored(self):
        rs = RELEASES[:2] + [rel("v0.15.0b1", "2026-11-01T00:00:00", pre=True),
                             rel("v0.15.0", "2026-11-01T00:00:00", draft=True)]
        self.assertEqual(cf.latest_stable(rs)["tag_name"], "v0.14.1")

    def test_missing_heading(self):
        p = cf.problems(t("2026-10-27T12:00"), t("2026-10-27T11:00"), None, RELEASES[:2])
        self.assertIn("stable version heading", p[0])


if __name__ == "__main__":
    unittest.main()
