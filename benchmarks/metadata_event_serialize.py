"""Time MetadataEvent.serialize against the previous asdict path.

Run it in the agents image, from the repository root:

    docker compose run --no-deps --rm --entrypoint python \
      -v "$PWD/benchmarks:/benchmarks:ro" \
      metadata-collector-dev /benchmarks/metadata_event_serialize.py
"""

import json
import sys
import timeit
from dataclasses import asdict
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app")

from metadata_collector import MetadataEvent  # noqa: E402


def serialize_before(event: MetadataEvent) -> dict:
    """Previous serialize(): asdict copies the timestamp, then it is replaced."""
    data = asdict(event)
    data["timestamp"] = event.timestamp.isoformat()
    return data


def make_events(count: int) -> list[MetadataEvent]:
    start = datetime(2026, 6, 1, 12, 0, tzinfo=timezone.utc)
    events = []
    for index in range(count):
        kind = "speech_start" if index % 2 == 0 else "speech_end"
        data = None
        if index % 50 == 0:
            kind = "chat_received"
            data = f"message {index}"
        events.append(
            MetadataEvent(
                participant_id=f"user-{index % 20}",
                type=kind,
                timestamp=start + timedelta(milliseconds=400 * index),
                data=data,
            )
        )
    return events


def payload(events: list[MetadataEvent], serialize) -> dict:
    ordered = sorted(events, key=lambda event: event.timestamp)
    return {
        "events": [serialize(event) for event in ordered],
        "participants": [{"participantId": "user-0", "name": "Ada"}],
    }


def main() -> None:
    events = make_events(50_000)
    before = json.dumps(payload(events, serialize_before), indent=2)
    after = json.dumps(payload(events, MetadataEvent.serialize), indent=2)
    sys.stdout.write(f"same_bytes {before == after} bytes {len(before)}\n")

    def time_ms(statement: str) -> float:
        samples = timeit.repeat(statement, repeat=5, number=1, globals=globals())
        return min(samples) * 1000

    globals()["events"] = events
    serialize_before_ms = time_ms("[serialize_before(event) for event in events]")
    serialize_after_ms = time_ms("[event.serialize() for event in events]")
    save_before_ms = time_ms(
        "json.dumps(payload(events, serialize_before), indent=2).encode()"
    )
    save_after_ms = time_ms(
        "json.dumps(payload(events, MetadataEvent.serialize), indent=2).encode()"
    )
    sys.stdout.write(
        f"serialize_ms {serialize_before_ms:.1f} {serialize_after_ms:.1f}\n"
    )
    sys.stdout.write(f"save_ms {save_before_ms:.1f} {save_after_ms:.1f}\n")


if __name__ == "__main__":
    main()
