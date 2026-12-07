import unittest

from clockbridge.fifo import simulate


class ClockBridgeTests(unittest.TestCase):
    def test_write_heavy_has_full_stalls_and_drains(self):
        report = simulate()
        self.assertGreater(report["summary"]["write_stalls"], 0)
        self.assertEqual(report["summary"]["peak"], 8)
        self.assertEqual(report["events"][-1]["occupancy"], 0)

    def test_read_heavy_has_empty_stalls(self):
        report = simulate(mode="read-heavy")
        self.assertGreater(report["summary"]["read_stalls"], 0)
        self.assertEqual(report["summary"]["write_stalls"], 0)

    def test_scoreboard_trace_agrees_across_depths_and_seeds(self):
        for depth in (4, 8, 16, 32):
            for mode in ("write-heavy", "read-heavy", "alternating"):
                for seed in (7, 42, 725):
                    with self.subTest(depth=depth, mode=mode, seed=seed):
                        report = simulate(depth, mode, 380, seed)
                        writes = [event["write_data"] for event in report["events"] if event["w_ok"]]
                        reads = [event["read_data"] for event in report["events"] if event["r_ok"]]
                        self.assertEqual(writes, list(range(1, len(reads) + 1)))
                        self.assertEqual(reads, writes)
                        self.assertTrue(all(0 <= event["occupancy"] <= depth for event in report["events"]))

    def test_deterministic_trace(self):
        self.assertEqual(simulate(seed=19), simulate(seed=19))

    def test_unbounded_and_unrecognized_settings_are_rejected(self):
        for args in ({"depth": 3}, {"mode": "missing"}, {"cycles": 1401}, {"seed": False}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                simulate(**args)
