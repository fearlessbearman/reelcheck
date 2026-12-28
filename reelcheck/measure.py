"""Everything here is plain measuring. The opinions live in the style files."""
import json
import os
import re
import subprocess

import cv2
import numpy as np

W, H, FPS = 54, 96, 8  # every video is shrunk to this grid and rate, so results compare


class VideoError(Exception):
    """The file could not be read as a video."""


def _run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True)
    except FileNotFoundError:
        raise VideoError(f"{cmd[0]} was not found. Install ffmpeg first: https://ffmpeg.org/download.html") from None


def _probe(path):
    if not os.path.isfile(path):
        raise VideoError(f"no such file: {path}")
    out = _run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]).stdout
    info = json.loads(out or b"{}")
    video = [s for s in info.get("streams", []) if s["codec_type"] == "video"]
    if not video or "duration" not in info.get("format", {}):
        raise VideoError(f"not a video: {path}")
    audio = any(s["codec_type"] == "audio" for s in info["streams"])
    return video[0]["width"], video[0]["height"], float(info["format"]["duration"]), audio


def _frames(path):
    raw = _run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={FPS},scale={W}:{H}:flags=bilinear",
                "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).astype(np.float32)


def _sound(path):
    log = _run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"]
               ).stderr.decode(errors="replace")
    loud = re.findall(r"I:\s+(-?[\d.]+) LUFS", log)
    pcm = np.frombuffer(_run(["ffmpeg", "-v", "error", "-i", path, "-t", "0.35", "-ac", "1", "-ar", "22050",
                              "-f", "s16le", "-"]).stdout, np.int16)
    start = float(np.abs(pcm.astype(np.int32)).max() / 32768) if len(pcm) else 0.0
    return (float(loud[-1]) if loud else None), start


def measure(path):
    """Return a dict of numbers for one video. See the README for what each one means."""
    width, height, seconds, has_audio = _probe(path)
    rgb = _frames(path)
    if len(rgb) < FPS * 2:
        raise VideoError(f"too short to measure (needs 2 seconds): {path}")
    grey = rgb @ np.float32([.3, .59, .11])
    step = np.abs(np.diff(grey, axis=0))
    move = step.mean((1, 2))

    still = longest = 0
    longest_at = 0.0
    for i, m in enumerate(move):
        still = still + 1 if m < .6 else 0
        if still > longest:
            longest, longest_at = still, (i + 1 - still) / FPS

    per_second = [float(move[i:i + FPS].mean()) for i in range(0, len(move) - FPS + 1, FPS)]
    colour = rgb.mean((1, 2))
    ref, shifts = colour[0], 0
    for c in colour[FPS::4]:
        if np.linalg.norm(c - ref) > 26:
            shifts, ref = shifts + 1, c

    loudness, sound_start = _sound(path) if has_audio else (None, 0.0)
    return {
        "file": os.path.basename(path),
        "width": width,
        "height": height,
        "length": round(seconds, 1),
        "first_second": round(float(move[:FPS].mean()), 1),
        "movement": round(float(move.mean()), 1),
        "active_seconds": round(100 * float(np.mean([s >= 2 for s in per_second]))),
        "slow_seconds": [i for i, s in enumerate(per_second) if s < 2],
        "cuts": int(((step > 28).mean((1, 2)) > .38).sum()),
        "longest_freeze": round(longest / FPS, 1),
        "freeze_at": round(longest_at, 1),
        "dead_screen": round(100 * float(((grey.max(0) - grey.min(0)) < 14).mean())),
        "colour_shifts": shifts,
        "loop_gap": round(float(np.abs(grey[0] - grey[-1]).mean()), 1),
        "loudness": loudness,
        "sound_start": round(sound_start, 2),
    }


def contact_sheet(path, out, cols=10, rows=4):
    """Save one picture with the whole video laid out in order, denser at the start."""
    seconds = _probe(path)[2]
    times = [.03, .4, .8, 1.3, 1.9]
    rest = cols * rows - len(times)
    times += [2.6 + (seconds - .15 - 2.6) * i / (rest - 1) for i in range(rest)] if seconds > 4 else []
    if len(times) < cols * rows:
        times = [(seconds - .15) * i / (cols * rows - 1) for i in range(cols * rows)]
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    tiles, at, frame = [], -1, None
    for t in times:
        while at < int(t * fps):
            ok, got = cap.read()
            if not ok:
                break
            frame, at = got, at + 1
        if frame is None:
            raise VideoError(f"could not decode: {path}")
        h, w = frame.shape[:2]
        s = min(160 / w, 284 / h)
        tile = np.zeros((284, 160, 3), np.uint8)
        small = cv2.resize(frame, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA)
        y, x = (284 - small.shape[0]) // 2, (160 - small.shape[1]) // 2
        tile[y:y + small.shape[0], x:x + small.shape[1]] = small
        cv2.rectangle(tile, (0, 0), (46, 15), (0, 0, 0), -1)
        cv2.putText(tile, f"{t:.1f}s", (2, 12), 0, .42, (0, 255, 255), 1, cv2.LINE_AA)
        tiles.append(tile)
    cap.release()
    cv2.imwrite(out, np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]),
                [cv2.IMWRITE_JPEG_QUALITY, 88])
