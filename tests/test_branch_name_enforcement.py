from __future__ import annotations

import sys
import urllib.error
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from enforce_branch_name import enforce_created_ref, valid_branch_name


class BranchNameValidationTests(unittest.TestCase):
    def test_accepts_only_issue_linked_primary_and_recovery_names(self):
        for name in ("main", "feat/issue-123", "docs/issue-1005", "fix/issue-7-recovery-1"):
            with self.subTest(name=name):
                self.assertTrue(valid_branch_name(name))
        for name in (
            "docs/issue-1005-automatic-rollout",
            "feat/issue-0",
            "feat/issue-01",
            "feat/issue-123-extra",
            "fix/issue-123-recovery-0",
            "fix/issue-123-recovery-1-extra",
            "feature/issue-123",
        ):
            with self.subTest(name=name):
                self.assertFalse(valid_branch_name(name))

    def test_tags_are_ignored(self):
        calls = []
        def request(method, path, repository, token):
            calls.append((method, path))
        event = {"ref_type": "tag", "ref": "v1.0", "repository": {"default_branch": "main"}}
        self.assertEqual(enforce_created_ref(event, "owner/repo", "token", request), 0)
        self.assertEqual(calls, [])

    def test_valid_branch_is_kept_without_api_calls(self):
        calls = []
        def request(method, path, repository, token):
            calls.append((method, path))
        event = {"ref_type": "branch", "ref": "feat/issue-123", "repository": {"default_branch": "main"}}
        self.assertEqual(enforce_created_ref(event, "owner/repo", "token", request), 0)
        self.assertEqual(calls, [])

    def test_invalid_branch_is_reported_without_mutating_ref(self):
        calls = []
        def request(method, path, repository, token):
            calls.append((method, path, repository, token))
            return {
                "ref": "refs/heads/docs/issue-1005-automatic-rollout",
                "object": {"sha": "a" * 40},
            }
        event = {
            "ref_type": "branch",
            "ref": "docs/issue-1005-automatic-rollout",
            "repository": {"default_branch": "main"},
        }
        self.assertEqual(enforce_created_ref(event, "owner/repo", "token", request), 1)
        self.assertEqual(calls, [
            ("GET", "git/ref/heads/docs/issue-1005-automatic-rollout", "owner/repo", "token"),
        ])

    def test_already_absent_invalid_branch_fails_closed_without_mutation(self):
        def request(method, path, repository, token):
            raise urllib.error.HTTPError("url", 404, "not found", {}, None)
        event = {
            "ref_type": "branch",
            "ref": "docs/issue-1005-automatic-rollout",
            "repository": {"default_branch": "main"},
        }
        self.assertEqual(enforce_created_ref(event, "owner/repo", "token", request), 2)

    def test_invalid_default_branch_is_never_deleted(self):
        calls = []
        def request(method, path, repository, token):
            calls.append(method)
        event = {"ref_type": "branch", "ref": "master", "repository": {"default_branch": "master"}}
        self.assertEqual(enforce_created_ref(event, "owner/repo", "token", request), 2)
        self.assertEqual(calls, [])

    def test_detector_never_attempts_a_write_method(self):
        calls = []
        def request(method, path, repository, token):
            calls.append(method)
            self.assertEqual(method, "GET")
            return {
                "ref": "refs/heads/docs/issue-1005-automatic-rollout",
                "object": {"sha": "b" * 40},
            }
        event = {
            "ref_type": "branch",
            "ref": "docs/issue-1005-automatic-rollout",
            "repository": {"default_branch": "main"},
        }
        self.assertEqual(enforce_created_ref(event, "owner/repo", "token", request), 1)
        self.assertEqual(calls, ["GET"])

    def test_invalid_branch_readback_reports_exact_ref_and_sha(self):
        def request(method, path, repository, token):
            self.assertEqual(method, "GET")
            return {
                "ref": "refs/heads/docs/issue-1005-automatic-rollout",
                "object": {"sha": "c" * 40},
            }
        event = {
            "ref_type": "branch",
            "ref": "docs/issue-1005-automatic-rollout",
            "repository": {"default_branch": "main"},
        }
        self.assertEqual(enforce_created_ref(event, "owner/repo", "token", request), 1)


if __name__ == "__main__":
    unittest.main()
