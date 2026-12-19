import unittest
from unittest.mock import patch

import benchmark


class BenchmarkContracts(unittest.TestCase):
    def test_failed_job_remains_in_results(self):
        with patch.object(benchmark, "request", side_effect=[
            {"id": "fixture"},
            {"status": "failed", "file_count": 0, "error": "Clone failed"},
        ]):
            rows = benchmark.benchmark("http://localhost", ["https://github.com/example/example"], 1, 1)
        self.assertEqual(rows[0]["status"], "failed")
        self.assertEqual(rows[0]["error"], "Clone failed")
        self.assertIsNotNone(rows[0]["seconds"])

    def test_completed_run_records_evidence(self):
        with patch.object(benchmark, "request", side_effect=[
            {"id": "fixture"},
            {"status": "completed", "file_count": 2, "commit_sha": "a" * 40},
            {"nodes": [1, 2], "edges": [1]},
            {"provider": "rule-based", "model": "structural-v1"},
        ]):
            rows = benchmark.benchmark("http://localhost", ["https://github.com/example/example"], 1, 1)
        self.assertEqual(rows[0]["nodes"], 2)
        self.assertEqual(rows[0]["commit_sha"], "a" * 40)
        text = benchmark.report({"started_at": "fixture", "environment": "test", "results": rows})
        self.assertIn("Completed: 1/1", text)
        self.assertIn("not a maximum-capacity claim", text)

    def test_connection_error_is_recorded(self):
        with patch.object(benchmark, "request", side_effect=TimeoutError("fixture")):
            rows = benchmark.benchmark("http://localhost", ["https://github.com/example/example"], 1, 1)
        self.assertEqual(rows[0]["status"], "error")
        self.assertEqual(rows[0]["error"], "TimeoutError")


if __name__ == "__main__":
    unittest.main()
