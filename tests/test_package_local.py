"""Exercise the Neighborhoods download offline, writing only to the test directory."""

import io
import json
from zipfile import ZipFile

import pytest

from scripts import package_local as pack


@pytest.fixture
def snapshot(tmp_path):
    for name in pack.PINNED:
        path = tmp_path / pack.DATA / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((pack.ROOT / pack.DATA / name).read_bytes())
    for name in pack.NOTICES:
        (tmp_path / name).write_text(f"Notice for {name}\n")
    return tmp_path


def test_reviewed_coverage_and_spend(snapshot):
    files = pack.release(snapshot)
    manifest = json.loads(files[pack.MANIFEST])
    assert manifest["release"] == "0.3.0"
    assert manifest["counts"] == {
        "guided": {
            "cases": 24,
            "conversations": 168,
            "turns": 504,
            "receipts": 1202,
            "complete_routes": 7,
        },
        "control": {
            "cases": 24,
            "conversations": 155,
            "turns": 465,
            "receipts": 1156,
            "complete_routes": 6,
        },
    }
    guided = json.loads((snapshot / pack.DATA / "spend.json").read_bytes())["total"]
    control = json.loads((snapshot / pack.DATA / "control/spend.json").read_bytes())[
        "total"
    ]
    assert (guided["settled"], guided["cost_usd"], guided["cache_adjusted_usd"]) == (
        1202,
        0.295651040,
        0.210512368,
    )
    assert (control["settled"], control["cost_usd"], control["cache_adjusted_usd"]) == (
        1154,
        0.233212350,
        0.168009486,
    )
    assert (control["held"], control["held_usd"], control["rejected"]) == (
        1,
        0.07628,
        1,
    )


def test_archive_is_reproducible_and_allowlisted(snapshot):
    (snapshot / pack.DATA / "private.json").write_text("must never appear")
    files = pack.release(snapshot)
    assert files == pack.release(snapshot)
    manifest = json.loads(files[pack.MANIFEST])
    approved = {pack.DATA + name for name in pack.PINNED} | set(pack.NOTICES)
    assert len(pack.PINNED) == 14 and len(approved) == 21
    assert {f["path"] for f in manifest["files"]} == approved
    blob = files[pack.ZIP]
    assert (
        files[pack.ZIP + ".sha256"] == f"{pack.sha(blob)}  neighborhoods.zip\n".encode()
    )
    with ZipFile(io.BytesIO(blob)) as archive:
        assert archive.namelist() == sorted(approved | {pack.MANIFEST})
        assert archive.read(pack.MANIFEST) == files[pack.MANIFEST]
        for entry in manifest["files"]:
            raw = archive.read(entry["path"])
            assert raw == (snapshot / entry["path"]).read_bytes()
            assert (len(raw), pack.sha(raw)) == (entry["bytes"], entry["sha256"])


def test_check_is_read_only_and_detects_new_notices(snapshot):
    with pytest.raises(ValueError, match="Stale download"):
        pack.package(snapshot, check=True)
    assert not (snapshot / pack.MANIFEST).exists()
    pack.package(snapshot)
    pack.package(snapshot, check=True)
    before = (snapshot / pack.ZIP).read_bytes()
    (snapshot / "LICENSE.md").write_text("Updated terms")
    with pytest.raises(ValueError, match="Stale download"):
        pack.package(snapshot, check=True)
    assert (snapshot / pack.ZIP).read_bytes() == before


def test_unreviewed_data_or_linked_notice_rejected(snapshot):
    notice = snapshot / "NEIGHBORHOODS.md"
    notice.unlink()
    notice.symlink_to(snapshot / "LICENSE.md")
    with pytest.raises(ValueError, match="unsafe file"):
        pack.release(snapshot)
    suspect = snapshot / pack.DATA / "control/results.json"
    suspect.write_bytes(suspect.read_bytes() + b" ")
    with pytest.raises(ValueError, match="Unapproved snapshot"):
        pack.release(snapshot)


@pytest.mark.parametrize(
    "key", ["calls", "cache_adjusted_usd", "cost_usd", "held_usd", "completed"]
)
def test_spend_is_recomputed_from_receipts(snapshot, key):
    members = {
        pack.DATA + name: (snapshot / pack.DATA / name).read_bytes()
        for name in pack.PINNED
    }
    name = pack.DATA + "control/spend.json"
    spend = json.loads(members[name])
    spend["models"]["gemini-35"][key] += 1
    members[name] = json.dumps(spend).encode()
    with pytest.raises(ValueError, match="ismatch"):
        pack.coverage(members, "control/")
