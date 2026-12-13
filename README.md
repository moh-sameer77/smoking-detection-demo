# Smoking Detection: Synthetic Event Pipeline

An offline portfolio demo for turning **simulated, already-labeled predictions** into a stable alert. It does not inspect images, run a vision model, identify people, or connect to cameras. No dependencies, network calls, credentials, or real data.

## Run

Python 3.10 or newer:

```sh
python3 smoking_demo.py
python3 -m unittest -v
```

The built-in stream starts with an isolated high score. It then delivers three consecutive high-confidence hits at seconds 2, 3, and 4. The filter emits:

```json
{"type": "demo_alert", "stream": "synthetic-A", "t": 4, "event_id": "sample-4"}
```

A second streak at seconds 7–9 does not emit an alert because it is within the cooldown. You can replay your own synthetic JSON Lines using `python3 smoking_demo.py --stdin` (one record per line, with fields `stream`, `id`, `t`, `label`, and `score`).

## Behavior and limits

- Per stream, three successive `smoking` labels with score ≥ 0.8 and gaps ≤ 2 seconds produce at most one alert per streak. A clear or low-score event breaks a streak.
- A ten-second cooldown suppresses further streaks. Repeated IDs are ignored per stream, and new events with invalid fields or out-of-order timestamps are rejected. The CLI reports rejected lines to stderr, continues processing, and exits with status 1 if any were rejected.
- This is a single-process example. Dedupe and alert state are in memory; a long-running implementation would need bounded retention and persistence. Synthetic predictions do not establish real-world model accuracy.
