"""A style is a JSON file that says what is normal for one kind of video."""
import json
import os
from pathlib import Path

FOLDER = Path(__file__).parent / "styles"
FIELDS = {"length", "first_second", "movement", "active_seconds", "cuts", "longest_freeze", "dead_screen",
          "colour_shifts", "loop_gap", "loudness", "sound_start"}


def list_styles():
    return {p.stem: load_style(p.stem)["about"] for p in sorted(FOLDER.glob("*.json"))}


def load_style(name):
    """Load a built-in style by name, or any style file by path."""
    path = Path(name) if os.path.isfile(name) else FOLDER / f"{name}.json"
    if not path.is_file():
        raise ValueError(f"no style called {name!r}. Built in: {', '.join(sorted(p.stem for p in FOLDER.glob('*.json')))}")
    style = json.loads(path.read_text(encoding="utf-8"))
    validate(style, path.name)
    return style


def validate(style, where="style"):
    for key in ("about", "based_on", "rules"):
        if not style.get(key):
            raise ValueError(f"{where}: missing {key!r}")
    for r in style["rules"]:
        if r.get("measure") not in FIELDS:
            raise ValueError(f"{where}: unknown measure {r.get('measure')!r}. Use one of: {', '.join(sorted(FIELDS))}")
        if "min" not in r and "max" not in r:
            raise ValueError(f"{where}: rule for {r['measure']} needs a min, a max or both")
        if not r.get("name") or not r.get("fix"):
            raise ValueError(f"{where}: rule for {r['measure']} needs a name and a fix")


def check(numbers, style="story"):
    """Compare measured numbers with a style. Returns only the rules that failed."""
    if isinstance(style, str):
        style = load_style(style)
    failed = []
    for r in style["rules"]:
        got = numbers[r["measure"]]
        if got is None or got < r.get("min", float("-inf")) or got > r.get("max", float("inf")):
            failed.append({"name": r["name"], "measure": r["measure"], "got": got,
                           "min": r.get("min"), "max": r.get("max"), "fix": r["fix"]})
    if (numbers["width"], numbers["height"]) != (1080, 1920):
        failed.append({"name": "Upright at full size", "measure": "size", "got": f"{numbers['width']}x{numbers['height']}",
                       "min": None, "max": None, "fix": "export at 1080x1920"})
    return failed
