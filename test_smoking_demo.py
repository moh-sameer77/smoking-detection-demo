import io
import json
import unittest

from smoking_demo import AlertFilter, replay, synthetic_events


def hit(t, stream="A", event_id=None, label="smoking", score=0.95):
    return {"stream": stream, "id": event_id or str(t), "t": t, "label": label, "score": score}


class AlertFilterTests(unittest.TestCase):
    def test_demo_emits_one_alert_after_three_hits(self):
        detector = AlertFilter()
        alerts = [r for event in synthetic_events() if (r := detector.process(event))]
        self.assertEqual([(a["stream"], a["t"]) for a in alerts], [("synthetic-A", 4)])

    def test_duplicate_does_not_advance_streak(self):
        detector = AlertFilter()
        self.assertIsNone(detector.process(hit(0)))
        self.assertIsNone(detector.process(hit(1)))
        self.assertIsNone(detector.process(hit(1)))
        self.assertIsNotNone(detector.process(hit(2)))

    def test_gap_and_cooldown(self):
        detector = AlertFilter()
        events = [hit(0), hit(3), hit(4), hit(5), hit(6, label="clear"),
                  hit(7), hit(8), hit(9), hit(13, label="clear"),
                  hit(14), hit(15), hit(16)]
        self.assertEqual([r["t"] for event in events if (r := detector.process(event))], [5, 16])

    def test_streams_have_independent_ordering_and_dedupe(self):
        detector = AlertFilter()
        for stream in ("A", "B"):
            for t in (0, 1):
                self.assertIsNone(detector.process(hit(t, stream)))
            self.assertEqual(detector.process(hit(2, stream))["stream"], stream)

    def test_rejects_invalid_and_out_of_order_without_stopping_stream(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        lines = [json.dumps(hit(1)), "{broken", json.dumps(hit(0)),
                 json.dumps(hit(4, score=True)), json.dumps(hit(2)), json.dumps(hit(3))]
        self.assertEqual(replay(lines, stdout, stderr), 1)
        self.assertEqual(json.loads(stdout.getvalue())["t"], 3)
        self.assertEqual(len(stderr.getvalue().splitlines()), 3)


if __name__ == "__main__":
    unittest.main()
