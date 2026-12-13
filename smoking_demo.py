"""Replay synthetic smoking-classification events through a temporal alert filter."""

import argparse
from dataclasses import dataclass
import json
import sys


@dataclass
class StreamState:
    last_timestamp: float = -1
    last_alert: float = float("-inf")
    streak: int = 0


class AlertFilter:
    def __init__(self):
        self.streams: dict[str, StreamState] = {}
        self.seen: set[tuple[str, str]] = set()

    def process(self, event: dict) -> dict | None:
        if not isinstance(event, dict):
            raise ValueError("expected a JSON object")
        stream, event_id, t, label, score = (
            event.get(k) for k in ("stream", "id", "t", "label", "score")
        )
        if (
            any(not isinstance(x, str) or not x.strip() for x in (stream, event_id))
            or isinstance(t, bool) or not isinstance(t, (int, float)) or not 0 <= t < float("inf")
            or label not in ("smoking", "clear")
            or isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 1
        ):
            raise ValueError("expected stream, id, nonnegative finite t, smoking/clear label, score in [0,1]")

        key = stream, event_id
        if key in self.seen:
            return None
        state = self.streams.setdefault(stream, StreamState())
        if t <= state.last_timestamp:
            raise ValueError("timestamps must increase per stream")
        self.seen.add(key)

        # Require three hits, with at most two seconds between them.
        if t - state.last_timestamp > 2:
            state.streak = 0
        state.last_timestamp = t
        state.streak = state.streak + 1 if label == "smoking" and score >= 0.8 else 0

        # Alert once per run, and suppress another run within 10 seconds.
        if state.streak == 3 and t - state.last_alert >= 10:
            state.last_alert = t
            return {"type": "demo_alert", "stream": stream, "t": t, "event_id": event_id}
        return None


def synthetic_events():
    scores = (0.95, 0.3, 0.95, 0.91, 0.92, 0.95, 0.2, 0.95, 0.96, 0.97)
    return (
        {"stream": "synthetic-A", "id": f"sample-{t}", "t": t,
         "label": "smoking" if score >= 0.8 else "clear", "score": score}
        for t, score in enumerate(scores)
    )


def replay(lines, stdout, stderr):
    detector = AlertFilter()
    bad = False
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            alert = detector.process(json.loads(line))
        except ValueError as exc:
            print(f"line {number}: {exc}", file=stderr)
            bad = True
            continue
        if alert:
            print(json.dumps(alert), file=stdout)
    return int(bad)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stdin", action="store_true", help="read synthetic events as JSON Lines")
    args = parser.parse_args()
    lines = sys.stdin if args.stdin else (json.dumps(event) for event in synthetic_events())
    return replay(lines, sys.stdout, sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
