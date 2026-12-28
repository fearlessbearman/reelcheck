# Adding to reelcheck

## Add a style (no Python needed)

1. Pick one kind of video you know well.
2. Measure at least 5 that did well, and a few from the same channels that didn't:
   ```
   reelcheck good1.mp4 good2.mp4 --json
   ```
   Measure videos you made or are allowed to download. Please don't add any video files to this repo.
3. Copy `reelcheck/styles/story.json` to a new name, such as `cooking.json`, and change the limits to fit what you saw.
4. In `based_on`, say how many videos you measured, what kind, and when. Leave a rule out if the good videos didn't agree on it.
5. Check it, then open a pull request:
   ```
   pip install -e ".[dev]"
   pytest
   ```

Each rule looks like this. Use `min`, `max` or both.

```json
{
  "measure": "longest_freeze",
  "max": 2,
  "name": "No long freeze",
  "fix": "keep something small moving, or cut sooner"
}
```

The measures you can use are `length`, `first_second`, `movement`, `active_seconds`, `cuts`, `longest_freeze`, `dead_screen`, `colour_shifts`, `loop_gap`, `loudness` and `sound_start`.

## Fix or add something else

Open an issue first if it's bigger than a small fix, so you don't spend time on something that won't fit. Code changes need a test in `tests/`.

You can use AI to help. Read and run what you send, and be ready to explain it.
