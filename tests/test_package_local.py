"""Exercise the Neighborhoods download offline, writing only to the test directory."""

import io
import json
from shutil import copyfile
from zipfile import ZipFile

import pytest

from scripts import package_local as pack
from scripts.build_release import NOTICE_DIR


@pytest.fixture
def snapshot(tmp_path):
    for name in pack.PINNED:
        path = tmp_path / pack.DATA / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((pack.ROOT / pack.DATA / name).read_bytes())
    (tmp_path / NOTICE_DIR).mkdir(parents=True)
    for name in pack.NOTICES:
        copyfile(pack.ROOT / NOTICE_DIR / name, tmp_path / NOTICE_DIR / name)
    return tmp_path


def test_reviewed_coverage_and_spend(snapshot):
    files = pack.release(snapshot)
    manifest = json.loads(files[pack.MANIFEST])
    assert manifest["release"] == "0.4.0"
    assert manifest["counts"] == {
        "guided": {
            "cases": 24,
            "conversations": 192,
            "turns": 576,
            "receipts": 1345,
            "complete_routes": 8,
        },
        "control": {
            "cases": 24,
            "conversations": 179,
            "turns": 537,
            "receipts": 1303,
            "complete_routes": 7,
        },
    }
    guided = json.loads((snapshot / pack.DATA / "spend.json").read_bytes())["total"]
    control = json.loads((snapshot / pack.DATA / "control/spend.json").read_bytes())[
        "total"
    ]
    assert (guided["settled"], guided["cost_usd"], guided["cache_adjusted_usd"]) == (
        1345,
        0.331140940,
        0.246002268,
    )
    assert (control["settled"], control["cost_usd"], control["cache_adjusted_usd"]) == (
        1301,
        0.266481550,
        0.201278686,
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
            source = (
                snapshot / NOTICE_DIR if entry["path"] in pack.NOTICES else snapshot
            )
            assert raw == (source / entry["path"]).read_bytes()
            assert (len(raw), pack.sha(raw)) == (entry["bytes"], entry["sha256"])


def test_only_the_archived_notices_affect_the_download(snapshot):
    with pytest.raises(ValueError, match="Stale download"):
        pack.package(snapshot, check=True)
    assert not (snapshot / pack.MANIFEST).exists()
    pack.package(snapshot)
    pack.package(snapshot, check=True)
    before = (snapshot / pack.ZIP).read_bytes()
    (snapshot / "LICENSE.md").write_text("Updated terms")
    pack.package(snapshot, check=True)
    (snapshot / NOTICE_DIR / "LICENSE.md").write_text("Modified archived terms")
    with pytest.raises(ValueError, match="Unapproved notice"):
        pack.package(snapshot, check=True)
    with pytest.raises(ValueError, match="Unapproved notice"):
        pack.package(snapshot)
    assert (snapshot / pack.ZIP).read_bytes() == before


def test_unreviewed_data_or_linked_notice_rejected(snapshot):
    notice = snapshot / NOTICE_DIR / "NEIGHBORHOODS.md"
    notice.unlink()
    notice.symlink_to(pack.ROOT / NOTICE_DIR / "NEIGHBORHOODS.md")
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
