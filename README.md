# SRO Trailless

Fixes corrupted or invisible in-game cursors on AMD GPUs, without the mouse-trail ghosting, and without installing anything.

## The problem

Silkroad Online sets a **hardware color cursor** that the GPU driver draws directly. AMD drivers have a long-standing bug that corrupts these cursors — you get a white box, garbled pixels, or no cursor at all.

The classic workaround is enabling **mouse pointer trails**, because trails force Windows to use a software-rendered cursor, bypassing the GPU's cursor plane. It works, but even the lowest trail setting draws an ugly ghost cursor behind your pointer.

## The fix

The trails value is stored as a **signed** number. Any non-zero value enables the software cursor, but the value itself controls how many ghosts get drawn. Set it to **-1** and you get:

- software cursor → AMD bug bypassed → cursor renders correctly
- negative ghost count → **no visible trail at all**

The Windows Control Panel won't let you go below 2, but the API and registry accept -1 just fine.

`SROTrailless.py` watches for your game's process, applies `MouseTrails = -1` while it runs, and restores your normal cursor settings the moment the game closes. It can optionally force the game window into borderless fullscreen too.

## Usage

1. Edit the config at the top of `SROTrailless.py`:
   - `PROCESS_NAMES` — your game's exe name(s)
   - `BORDERLESS` — set `True` to also strip the window border and stretch it over the monitor (game may need to be in windowed mode for this, but it worked on me on fullscreen)
2. Run it:

```
python SROTrailless.py
```

Leave it running while you play. Ctrl+C to quit; settings are restored automatically.

To run it invisibly at startup: create a shortcut to the script using `pythonw.exe` instead of `python.exe` and drop it in your `shell:startup` folder.

## Manual one-off version (May or may not work, it did not for me)

Don't want a background script? Set it yourself:

```
reg add "HKCU\Control Panel\Mouse" /v MouseTrails /t REG_SZ /d -1 /f
```

Sign out and back in (or reboot) to apply. Set it back to `0` to undo. The script just automates toggling this per-game.

## Requirements

- Windows
- Python 3.10+ (standard library only — no pip installs)

## License

MIT
