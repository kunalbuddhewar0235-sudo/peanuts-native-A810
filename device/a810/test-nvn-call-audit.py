import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("nvn-call-audit.py")
SPEC = importlib.util.spec_from_file_location("nvn_call_audit", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class NvnCallAuditTests(unittest.TestCase):
    def test_joins_runtime_counts_to_unimplemented_warnings(self):
        tsv = (
            "# kind: nvn-per-frame\n"
            "frame\tname\tvalue\n"
            "0\tnvnDeviceInitialize\t1\n"
            "1\tnvnCommandBufferBeginRecording\t3\n"
            "1\tnvnCommandBufferBeginRecording\t2\n"
            "2\tnvnMemoryPoolMapVirtual\t1\n"
        )
        log = (
            "[RED] NVN unimplemented function called: nvnMemoryPoolMapVirtual (x0=0)\n"
            "[RED] NVN unimplemented function called: nvnNeverInTsv (x0=0)\n"
        )
        result = MODULE.analyse(tsv, log)
        self.assertEqual(result["runtime_function_count"], 3)
        self.assertEqual(result["runtime_call_count"], 7)
        self.assertEqual(result["called_unimplemented"], ["nvnMemoryPoolMapVirtual"])
        self.assertEqual(result["warning_only_unimplemented"], ["nvnNeverInTsv"])
        rows = {row["name"]: row for row in result["functions"]}
        self.assertEqual(rows["nvnCommandBufferBeginRecording"]["calls"], 5)
        self.assertEqual(rows["nvnCommandBufferBeginRecording"]["frames"], 1)
        self.assertFalse(rows["nvnDeviceInitialize"]["unimplemented"])
        self.assertTrue(rows["nvnMemoryPoolMapVirtual"]["unimplemented"])

    def test_no_static_function_list_is_invented(self):
        result = MODULE.analyse("", "")
        self.assertEqual(result["runtime_function_count"], 0)
        self.assertEqual(result["called_unimplemented"], [])
        self.assertIn("captured session only", result["coverage_note"])


if __name__ == "__main__":
    unittest.main()
