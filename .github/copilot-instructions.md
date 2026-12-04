# pygas instructions

- GTK3 app (PyGObject). `gi` comes from distro packages, so run and test with the system `python3` (`#! /usr/bin/env python3`), not pyenv's `python`.
- Target is AntiX with Python 3.11; dev machine has 3.10. Keep code compatible with 3.10 and 3.11; no 3.12-only syntax.
- All styling goes in `style.css` in the repo root (loaded in `pygas/panel.py`). Don't add inline CSS; use style classes.

## Architecture

- Music player: browse artists -> albums -> tracks (directories under `$HOME`), play with GStreamer `playbin`, volume via ALSA mixer. No test suite.
- `run.py` starts `pygas.App` (`app.py`, a `Gtk.Application`): key bindings in `key_map`, 1s `GLib` timer calls `Player.update_position`.
- `container.py`: `dependency_injector` singletons (`Tracks`, `Albums`, `Player`, `Artists`); `Artists`/`Tracks`/`Albums` call each other via injected callbacks.
- `view.py`: static `View` holds window, header and the single `Panel`; the other modules reach the UI through `View.panel`.
- `panel.py`: builds all widgets (tabs `arts` / `player`), the info grid (slider, bitrate, volume) and the list buttons; `write_label` sets the text and the `lbl-<kind>` style class.
- `__init__.py`: window size and font-size constants (`View`, `Panel` class attributes). Colours live in `style.css` as `lbl-<kind>` classes; the active row gets the `active` class.
- `player.py`: GStreamer bus handling, bitrate from tags or file size (`~` prefix when estimated).
