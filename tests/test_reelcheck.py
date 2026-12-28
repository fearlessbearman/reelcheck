import json
import subprocess

import pytest

from reelcheck import check, contact_sheet, list_styles, load_style, measure
from reelcheck.cli import main
from reelcheck.measure import VideoError
from reelcheck.styles import FOLDER, validate


def make(path, video, audio="sine=frequency=330:duration=10", seconds=10):
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", video]
    if audio:
        cmd += ["-f", "lavfi", "-i", audio, "-af", "loudnorm=I=-14:TP=-1.5", "-c:a", "aac"]
    subprocess.run(cmd + ["-t", str(seconds), "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast", str(path)], check=True)
    return str(path)


@pytest.fixture(scope="session")
def clips(tmp_path_factory):
    d = tmp_path_factory.mktemp("clips")
    busy = "testsrc2=s=1080x1920:r=24:d=10,scroll=vertical=0.02,hue=h='40*t'"
    return {
        "busy": make(d / "busy.mp4", busy),
        "frozen": make(d / "frozen.mp4", "color=c=navy:s=1080x1920:r=24:d=10", audio=None),
        "stops": make(d / "stops.mp4", busy + ",tpad=stop_mode=clone:stop_duration=10", seconds=12),
        "wide": make(d / "wide.mp4", "testsrc2=s=640x360:r=24:d=10"),
    }


def failed(path, style="story"):
    return {f["measure"] for f in check(measure(path), style)}


def test_busy_clip_moves(clips):
    n = measure(clips["busy"])
    assert n["active_seconds"] >= 80 and n["longest_freeze"] == 0
    assert -15.5 <= n["loudness"] <= -12.5
    assert not {"first_second", "active_seconds", "longest_freeze", "size", "loudness", "sound_start"} & failed(clips["busy"])


def test_frozen_clip_is_caught(clips):
    bad = failed(clips["frozen"])
    assert {"first_second", "active_seconds", "dead_screen", "colour_shifts", "longest_freeze", "loudness", "sound_start"} <= bad


def test_freeze_is_found_where_it_starts(clips):
    n = measure(clips["stops"])
    assert n["longest_freeze"] >= 1.5
    assert n["freeze_at"] >= 9.5


def test_wrong_size(clips):
    assert "size" in failed(clips["wide"])


def test_sheet(clips, tmp_path):
    out = tmp_path / "s.jpg"
    contact_sheet(clips["wide"], str(out))
    assert out.stat().st_size > 10_000


def test_bad_files(tmp_path):
    with pytest.raises(VideoError):
        measure(str(tmp_path / "missing.mp4"))
    fake = tmp_path / "fake.mp4"
    fake.write_text("hello")
    with pytest.raises(VideoError):
        measure(str(fake))


def test_command_line(clips, capsys):
    assert main([clips["frozen"]]) == 1
    assert "Moving in the first second" in capsys.readouterr().out
    assert main([clips["frozen"], "--json"]) == 1
    assert json.loads(capsys.readouterr().out)[0]["length"] == 10.0
    assert main(["nope.mp4"]) == 2


@pytest.mark.parametrize("path", sorted(FOLDER.glob("*.json")), ids=lambda p: p.stem)
def test_every_style_is_valid(path):
    validate(json.loads(path.read_text(encoding="utf-8")), path.name)
    assert path.stem in list_styles()


def test_style_mistakes_are_explained():
    with pytest.raises(ValueError, match="unknown measure"):
        validate({"about": "x", "based_on": "x", "rules": [{"measure": "vibes", "min": 1}]})
    with pytest.raises(ValueError, match="no style called"):
        load_style("nope")
