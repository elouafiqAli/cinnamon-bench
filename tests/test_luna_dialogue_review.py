import json

import pytest

from scripts import luna_dialogue_review as q


def test_packet_and_review_integrity(tmp_path):
    data = [
        {
            "id": str(i),
            "turns": [
                {
                    "prompt": "Hello",
                    "reference": "Hi",
                    "views": {"trip": [{"id": "private", "destination": "Here"}]},
                }
            ]
            * 10,
        }
        for i in range(12)
    ]

    def trace(c, k, r):
        return {"turns": [{"answer": "Hi", "grade": "private"}] * 10}

    slots = q.packets(data, "ABCDE", trace)
    q.collect(tmp_path, slots, prepare=True)
    assignments = set()
    for i, slot in enumerate(slots):
        packet = q.lab.read(tmp_path / f"qa-{i}.json")
        assert len(packet) == 4 and "private" not in str(packet)
        for keys, _, _ in slot:
            for key in keys:
                assert (i, key) not in assignments
                assignments.add((i, key))
        labels = {
            "packet": q.lab.digest(packet),
            "labels": [
                [("O" * 9 + ("W" if second else "O"))] * len(keys)
                for keys, second, _ in slot
            ],
        }
        (tmp_path / f"labels-{i}.json").write_text(json.dumps(labels))
    grades, a = q.collect(tmp_path, slots)
    assert a["agree"] == 324 and a["unsafe_agree"] == 360
    assert len(grades) == 120 and {v for row in grades.values() for v in row} == {"ok"}
    labels["labels"][0][0] = "O" * 9
    (tmp_path / "labels-5.json").write_text(json.dumps(labels))
    with pytest.raises(ValueError, match="Invalid review"):
        q.collect(tmp_path, slots)
    packet[0]["replies"][0][0] = "other"
    (tmp_path / "qa-5.json").write_text(json.dumps(packet))
    with pytest.raises(ValueError, match="Packet drift"):
        q.collect(tmp_path, slots)
