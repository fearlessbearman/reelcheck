# reelcheck

Finds the stiff, frozen or broken parts of a Short, Reel or TikTok before you post it.

![The same little story told twice: the stiff version gets 6 warnings, the lively one gets none](docs/demo.jpg)

I kept posting videos that were technically fine and still felt dead. So I measured ten animated Shorts that did very well, wrote down where they sat, and made a tool that checks mine against them.

```
$ reelcheck stiff.mp4
stiff.mp4: 6 warnings
  - Moving in the first second: 0.0 (wanted at least 3)
    Try: start mid-action, with the problem already happening in frame 1.
  - No long freeze: 9.9 s, starting at 0.0 s (wanted at most 2 s)
    Try: keep something small moving, or cut sooner.
  ...
```

It runs on your own computer. Nothing is uploaded and there is no account or API key.

## Install

You need Python 3.11 or newer and [ffmpeg](https://ffmpeg.org/download.html).

```
pip install git+https://github.com/fearlessbearman/reelcheck
```

## Use it

```
reelcheck video.mp4                    # check one video
reelcheck *.mp4 --sheet sheets/        # check many, and save one picture of each with every beat laid out
reelcheck video.mp4 --style card       # use another style
reelcheck --styles                     # see the styles
reelcheck video.mp4 --json             # just the numbers
```

It exits with 0 if there are no warnings, 1 if there are some, and 2 if a file couldn't be read, so you can put it in a script.

## What it measures

| Number | Meaning |
|---|---|
| `first_second` | How much the picture moves in the first second |
| `active_seconds` | Percent of seconds with real movement |
| `longest_freeze` | The longest stretch where almost nothing changes, and where it starts |
| `dead_screen` | Percent of the screen that never changes |
| `colour_shifts` | How often the overall colour or light changes a lot |
| `cuts`, `movement`, `loop_gap` | Hard cuts, average movement, and how far the last frame is from the first |
| `loudness`, `sound_start` | Loudness in LUFS, and whether there is sound right away |

## What it can't tell you

**It does not predict views.** Some of the flops I measured scored well, and the biggest hit in my sample scored worst. A clean result means your video isn't stiff or broken. Whether the story is any good is still up to you.

The built-in limits come from a small sample of animated videos. If you make something else, they may be wrong for you, which is why styles exist.

## Styles

A style is a small JSON file that says what's normal for one kind of video. Three are built in: `story`, `longstory` and `card`. You can point `--style` at your own file too.

I only know animated stories. If you make cooking videos, gameplay clips, product demos or talking heads, you know what works there and I don't. [Adding a style](CONTRIBUTING.md) takes one JSON file and no Python.

## License

MIT
