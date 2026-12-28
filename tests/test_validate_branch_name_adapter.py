from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from check_branch_name import valid_name
from validate_branch_name import PATTERN, is_valid_branch_name


class StaticBranchValidatorAdapterTests(unittest.TestCase):
    def test_literal_pattern_matches_existing_validator(self):
        cases = (
            "main",
            "fix/issue-15",
            "chore/issue-10",
            "audit/issue-123-recovery-1",
            "",
            "feature/issue-15",
            "fix/issue-0",
            "fix/issue-015",
            "fix/issue-15-slug",
            "fix/issue-15-recovery-0",
            "main/issue-15",
        )
        for name in cases:
            with self.subTest(name=name):
                self.assertEqual(PATTERN.fullmatch(name) is not None, valid_name(name))
                self.assertEqual(is_valid_branch_name(name), valid_name(name))

    def test_adapter_returns_a_boolean(self):
        for name in ("main", "fix/issue-15", "not/a/valid-branch"):
            with self.subTest(name=name):
                self.assertIs(type(is_valid_branch_name(name)), bool)


if __name__ == "__main__":
    unittest.main()
