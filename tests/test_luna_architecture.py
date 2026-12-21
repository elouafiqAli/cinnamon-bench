import hashlib
import json
from pathlib import Path

import pytest

from scripts import luna_architecture as reader


def test_all_system_sections_preserve_whitespace():
    saved = reader.read("policies")
    for key, policy in reader.policies(saved).items():
        parts = reader.sections(policy)
        assert "".join(parts.values()) == saved[key]["system"]
        assert ("example" in parts) == (key in "MN")
        assert ("contract" in parts) == (key not in "BHK")
        if key != "B":
            assert parts["protocol"] == reader.d.live.PROTOCOL
    saved["N"]["behavior"] = "replacement" * 5
    with pytest.raises(ValueError, match="Configuration drift"):
        reader.policies(saved)


def test_public_reader_has_no_private_replay(tmp_path):
    page = tmp_path / "public.html"
    reader.build(page)
    text = page.read_text()
    assert "default-src 'none'" in text and "<script src" not in text
    assert "__JS__" not in text and "__STYLE__" not in text
    data = json.loads(
        text.split('<script id="data" type="application/json">')[1].split("</script>")[
            0
        ]
    )
    stats = data["stats"]
    assert not stats["private"]
    assert data["runs"] == reader.read("runs")
    assert len(data["runs"]) == 264
    assert not any(
        "answer" in t or "check" in t or "context" in t
        for r in data["runs"]
        for t in r["steps"]
    )
    for k, v in stats["arms"].items():
        assert hashlib.sha256(v["system"].encode()).hexdigest() == v["hash"]
        assert v["parent"] in (*reader.ORDER, None)
        assert set(v["focus"]) == {
            "continuity",
            "evidence",
            "decision",
            "reply",
            "clarify",
        }
        if k in stats["training"]["arms"]:
            s = stats["training"]["arms"][k]
            assert s["validation"][s["best"]]["text"] == v["behavior"]
    assert "boot();" in text


def test_bad_destination_rejected_before_study():
    with pytest.raises(ValueError, match="separate"):
        reader.build(
            Path("/workspace/my-ledger/reader.html"), Path("/workspace/my-ledger")
        )
    with pytest.raises(ValueError, match="HTML"):
        reader.build(Path("reader.txt"))
