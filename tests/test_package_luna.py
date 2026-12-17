"""Check the contents and integrity of the separate reasoning study download."""

import io
import json
from shutil import copyfile
from zipfile import ZipFile

import pytest

from scripts import package_luna as pack


@pytest.fixture(scope="module")
def files():
    names = set(pack.INPUTS) | set(pack.NOTICES) | {pack.DATA + k for k in pack.PINNED}
    return {name: (pack.ROOT / name).read_bytes() for name in names}


def test_download_matches_verified_release(files):
    outputs = pack.release()
    assert all((pack.ROOT / path).read_bytes() == raw for path, raw in outputs.items())
    blob = outputs[pack.ZIP]
    assert outputs[pack.ZIP + ".sha256"] == f"{pack.sha(blob)}  luna.zip\n".encode()
    manifest = json.loads(outputs[pack.MANIFEST])
    counts = manifest["counts"]
    assert counts["city_conversations"] == 160
    assert counts["guided_conversations"] == 24
    assert counts["turns"] == 505
    assert (
        counts["receipts"]
        == json.loads(files[pack.DATA + "spend.json"])["total"]["calls"]
    )
    assert {entry["path"] for entry in manifest["files"]} == set(files)
    with ZipFile(io.BytesIO(blob)) as z:
        assert z.namelist() == sorted([*files, pack.MANIFEST])
        assert z.read(pack.MANIFEST) == outputs[pack.MANIFEST]
        for entry in manifest["files"]:
            raw = z.read(entry["path"])
            assert (len(raw), pack.sha(raw)) == (entry["bytes"], entry["sha256"])


@pytest.mark.parametrize("change", ["effort", "missing", "grade", "price", "spend"])
def test_coverage_checks_the_panel_grades_and_charges(files, change):
    data = dict(files)
    path = pack.DATA + "results.json"
    if change == "effort":
        path = pack.DATA + "models.json"
    elif change == "spend":
        path = pack.DATA + "spend.json"
    rows = json.loads(data[path])
    if change == "effort":
        rows[0]["effort"] = "none"
    elif change == "missing":
        rows.pop()
    elif change == "grade":
        rows[0]["passed"] = not rows[0]["passed"]
    elif change == "price":
        rows[-1]["turns"][0]["cost_usd"] += 1
    else:
        rows["total"]["calls"] += 1
    data[path] = json.dumps(rows).encode()
    with pytest.raises(ValueError):
        pack.coverage(data)


def test_only_reviewed_bytes_can_enter_download(files, tmp_path):
    for name in files:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        copyfile(pack.ROOT / name, path)
    (tmp_path / pack.DATA / "private.sqlite").write_bytes(b"must stay out")
    with pytest.raises(ValueError, match="Stale download"):
        pack.package(tmp_path, check=True)
    assert not (tmp_path / pack.MANIFEST).exists()
    pack.package(tmp_path)
    assert (tmp_path / pack.ZIP).read_bytes() == (pack.ROOT / pack.ZIP).read_bytes()
    (tmp_path / pack.DATA / "results.json").write_bytes(b"[]")
    with pytest.raises(ValueError, match="Unapproved snapshot"):
        pack.package(tmp_path)
