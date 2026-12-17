"""Release integrity and disclosure gates. Everything runs offline."""

import io
import json
import zipfile

import pytest

from scripts import build_release as release


def test_downloads_match_verified_snapshot():
    generated = release.release()
    for name, content in generated.items():
        assert (release.DATA / name).read_bytes() == content, name
    blob = generated[release.ARCHIVE]
    assert generated[release.ARCHIVE + ".sha256"].decode().split()[0] == release.sha(
        blob
    )
    manifest = json.loads(generated["manifest.json"])
    counts = manifest["counts"]
    assert counts["cases"] == 160 and counts["observations"] == 6591
    assert counts["conversations"] == 160 * counts["completed_routes"]
    assert counts["turns"] == 433 * counts["completed_routes"]
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        members = {i["path"] for i in manifest["files"]}
        assert set(release.NOTICES) <= members
        assert set(archive.namelist()) == members | {"docs/data/manifest.json"}
        assert archive.read("docs/data/manifest.json") == generated["manifest.json"]
        for spec in manifest["files"]:
            data = archive.read(spec["path"])
            assert len(data) == spec["bytes"] and release.sha(data) == spec["sha256"]


def test_unapproved_inputs_never_become_downloads(tmp_path):
    first = next(iter(release.PINNED))
    path = tmp_path / first
    path.write_bytes((release.DATA / first).read_bytes() + b" ")
    with pytest.raises(ValueError, match="Unapproved snapshot"):
        release.approved_inputs(tmp_path)


@pytest.mark.parametrize("field", ["models", "results", "controls"])
def test_unlisted_provider_is_rejected(field):
    study = json.loads((release.DATA / "study.json").read_bytes())
    if field == "models":
        study["models"][0]["provider"] = "unknown"
    elif field == "results":
        study["results"][0]["model"] = "unknown"
    else:
        study["controls"]["repeat"]["unknown"] = {}
    with pytest.raises(ValueError, match="route|result"):
        release.validate_roster(study)


def test_archive_does_not_depend_on_input_order():
    data = {"b": b"two", "a": b"one"}
    assert release.archive(data) == release.archive(dict(reversed(data.items())))
