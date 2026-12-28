import argparse
import json
import os
import sys

from . import __version__
from .measure import VideoError, contact_sheet, measure
from .styles import check, list_styles, load_style

UNITS = {"length": " s", "longest_freeze": " s", "active_seconds": "%", "dead_screen": "%", "loudness": " LUFS"}


def _limit(f):
    u = UNITS.get(f["measure"], "")
    if f["min"] is not None and f["max"] is not None:
        return f" (wanted {f['min']} to {f['max']}{u})"
    if f["min"] is not None:
        return f" (wanted at least {f['min']}{u})"
    return f" (wanted at most {f['max']}{u})" if f["max"] is not None else ""


def _detail(f, n):
    got = "no sound" if f["got"] is None else f"{f['got']}{UNITS.get(f['measure'], '')}"
    if f["measure"] == "longest_freeze":
        got += f", starting at {n['freeze_at']} s"
    if f["measure"] == "active_seconds" and n["slow_seconds"]:
        got += ", slow at second " + ", ".join(map(str, n["slow_seconds"][:12]))
    return got


def main(argv=None):
    p = argparse.ArgumentParser(prog="reelcheck", description="Find the stiff, frozen or broken parts of a vertical video.")
    p.add_argument("videos", nargs="*", help="one or more video files")
    p.add_argument("--style", default="story", help="built-in style name, or a path to your own .json (default: story)")
    p.add_argument("--sheet", metavar="FOLDER", help="also save one picture per video with every beat laid out")
    p.add_argument("--json", action="store_true", help="print the numbers as JSON")
    p.add_argument("--styles", action="store_true", help="list the built-in styles")
    p.add_argument("--version", action="version", version=__version__)
    a = p.parse_args(argv)
    if a.styles:
        for name, about in list_styles().items():
            print(f"{name:10} {about}")
        return 0
    if not a.videos:
        p.error("give me at least one video")
    try:
        style = load_style(a.style)
    except ValueError as e:
        p.error(str(e))
    out, errors, bad = [], 0, 0
    for path in a.videos:
        try:
            n = measure(path)
            if a.sheet:
                os.makedirs(a.sheet, exist_ok=True)
                contact_sheet(path, os.path.join(a.sheet, os.path.splitext(n["file"])[0] + ".jpg"))
        except VideoError as e:
            print(f"error: {e}", file=sys.stderr)
            errors += 1
            continue
        failed = check(n, style)
        bad += bool(failed)
        out.append({**n, "warnings": failed})
        if not a.json:
            print(f"{n['file']}: " + ("no warnings" if not failed else f"{len(failed)} warning{'s' * (len(failed) > 1)}"))
            for f in failed:
                print(f"  - {f['name']}: {_detail(f, n)}{_limit(f)}\n    Try: {f['fix']}.")
    if a.json:
        print(json.dumps(out, indent=2))
    return 2 if errors else 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
