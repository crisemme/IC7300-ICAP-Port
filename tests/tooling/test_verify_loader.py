"""Synthetic tests for the standalone verifier's A32 branch decoder."""

import sys
import unittest
from pathlib import Path

VERIFICATION = Path(__file__).resolve().parents[2] / "tools" / "verification"
sys.path.insert(0, str(VERIFICATION))
from verify_loader import bl_target


class BranchTargetTests(unittest.TestCase):
    def test_forward_branch_includes_pc_bias(self):
        self.assertEqual(bl_target(0xEB000002, 0x1000), 0x1010)

    def test_backward_branch_sign_extends_displacement(self):
        self.assertEqual(bl_target(0xEBFFFFFC, 0x1000), 0x0FF8)

    def test_non_link_branch_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "not an A32 BL"):
            bl_target(0xEA000000, 0x1000)


if __name__ == "__main__":
    unittest.main()
