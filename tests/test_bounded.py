"""Hard wall-clock limits for work inside a serverless request (crawler/bounded.py)."""
import threading, time, unittest

from crawler import bounded


class TestBounded(unittest.TestCase):

    def test_result_and_errors_pass_through(self):
        self.assertEqual(bounded.run(lambda: 42, 5), 42)
        with self.assertRaises(ValueError):
            bounded.run(lambda: (_ for _ in ()).throw(ValueError("x")), 5)

    def test_overrun_returns_control_on_time(self):
        gate = threading.Event()
        self.addCleanup(gate.set)
        t0 = time.time()
        with self.assertRaises(bounded.Overrun):
            bounded.run(lambda: gate.wait(30), 0.3, name="slow")
        self.assertLess(time.time() - t0, 1.5)


if __name__ == "__main__":
    unittest.main()
