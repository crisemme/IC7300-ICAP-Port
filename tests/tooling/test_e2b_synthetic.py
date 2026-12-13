"""Exercise the E2B tools with original synthetic instruction and table inputs."""

import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[2] / "tools"


class E2BSyntheticTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.scratch = Path(directory.name)

    def invoke(self, tool, *args):
        return subprocess.run(
            [sys.executable, "-B", str(TOOLS / tool), *map(str, args)],
            capture_output=True, text=True, timeout=30,
        )

    @unittest.skipUnless(shutil.which("arm-none-eabi-objdump"), "requires GNU Arm objdump")
    def test_function_diff(self):
        cases = {
            "A32": (struct.pack("<II", 0xE3A00001, 0xE12FFF1E),
                    struct.pack("<II", 0xE3A00002, 0xE12FFF1E), []),
            "Thumb": (struct.pack("<HH", 0x2001, 0x4770),
                      struct.pack("<HH", 0x2002, 0x4770), ["--thumb"]),
        }
        for mode, (first, second, flags) in cases.items():
            with self.subTest(mode=mode):
                left = self.scratch / "first.raw"
                right = self.scratch / "second.raw"
                left.write_bytes(first)
                right.write_bytes(second)
                window = ["0x1000", "0x1000", len(first), "0x1000", len(second), *flags]
                tool = "firmware-analysis/fndiff.py"
                changed = self.invoke(tool, left, right, *window)
                self.assertEqual(changed.returncode, 0, changed.stderr)
                self.assertIn("ratio 0.500", changed.stdout)
                self.assertIn("replace", changed.stdout)
                identical = self.invoke(tool, left, left, *window)
                self.assertEqual(identical.returncode, 0, identical.stderr)
                self.assertIn("ratio 1.000", identical.stdout)
                self.assertNotIn("replace", identical.stdout)
                missing = self.invoke(tool, self.scratch / "missing.raw", right, *window)
                self.assertNotEqual(missing.returncode, 0)

    def test_shared_state(self):
        source = self.scratch / "access.tsv"
        output = self.scratch / "shared.tsv"
        source.write_text(
            "root\taddr\tkind\n"
            "svc.demo\t0x1000\tREAD\nhook.demo\t0x1000\tWRITE\n"
            "svc.demo\t0x2000\tPTR\nhook.demo\t0x2000\tPTR\n"
        )
        result = self.invoke("firmware-analysis/shared_state.py", source, output)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(set(output.read_text().splitlines()[1:]), {
            "svc.demo\thook.demo\texact_w\t1\t0x1000",
            "svc.demo\thook.demo\tptr_base\t1\t0x2000",
        })

    def test_patch_inventory(self):
        body = self.scratch / "toy.raw"
        operations = self.scratch / "toy.json"
        report = self.scratch / "toy.tsv"
        data = struct.pack("<II", 0xE3A00001, 0xE12FFF1E)
        body.write_bytes(data)
        operations.write_text(json.dumps({
            "load_address": 0x1000,
            "image_size": len(data),
            "input": {"main_md5": hashlib.md5(data).hexdigest()},
            "ops": [{"at": "0x1000", "hex": "0200a0e3"}],
        }))
        result = self.invoke("firmware-analysis/sq6emm_inventory.py", operations, body, report)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(report.read_text().splitlines()[1].split("\t")[:6],
                         ["0x00001000", "stock", "hex", "4", "0100a0e3", "0200a0e3"])

    def test_stock_verifier_rejects_synthetic_input(self):
        dat = self.scratch / "synthetic.dat"
        dat.write_bytes(b"synthetic invalid input")
        result = self.invoke("verification/checkpoint0_verify.py", dat,
                             self.scratch / "run1", self.scratch / "run2")
        self.assertEqual(result.returncode, 1)
        self.assertIn("AssertionError", result.stderr)

    def test_patcher_qa_preflight_without_running_generator(self):
        tool = "verification/patcher_qa.py"
        self.assertEqual(self.invoke(tool, "--help").returncode, 0)
        patcher = self.scratch / "patcher"
        patcher.mkdir()
        stock = self.scratch / "absent-stock.dat"
        candidate = self.scratch / "absent-candidate.dat"
        nested = patcher / "scratch"
        result = self.invoke(tool, patcher, stock, candidate, nested)
        self.assertEqual(result.returncode, 2)
        self.assertIn("must be outside", result.stderr)
        self.assertFalse(nested.exists())
        sibling = self.scratch / "scratch"
        result = self.invoke(tool, patcher, stock, candidate, sibling)
        self.assertEqual(result.returncode, 2)
        self.assertIn("missing input file", result.stderr)
        self.assertFalse(sibling.exists())


if __name__ == "__main__":
    unittest.main()
