# Changelog

## Unreleased

### Apple Music

- Settings can read the Apple Music sign-in straight from Firefox, Chrome,
  Brave, Edge or Safari instead of an exported `cookies.txt`. A fresh copy is
  read at each download into a private temporary folder, so there is nothing
  to export or renew while the browser stays signed in. A Test button checks
  the sign-in on the spot.
- Firefox is read directly, including its write-ahead log: a running Firefox
  keeps recent sign-ins there, and readers that copy only `cookies.sqlite` miss
  them. Every profile is checked and the signed-in one wins, rather than
  whichever profile happens to be listed first.
- Downloads work with gamdl 4. Its
  commands moved under `rip`, `--output-path` became `--output-dir`, and
  decryption became the `gamdl[widevine]` extra; without these every Apple
  Music download failed. The app now installs `gamdl[widevine]>=4,<5`, runs it
  with `--no-config` and no stdin so it can never stop to ask a question, and
  drops a saved copy of the old default command.

- gamdl is held at version 4. Version 5 removed cookie sign-in and the options
  this app uses, so every download failed with it. An installed gamdl 5 is
  detected, and the app offers to replace it at launch.

### Errors

- A failed download now says why, such as a missing sign-in or the message from
  the download tool, instead of only "Download failed".
- The error panel shows its messages again. They were drawn below its edge, so
  it came up blank. It also no longer covers the status line and Process button.

- On macOS 27, which blocks apps from Firefox's and Chrome's folders, the Test
  button says so instead of "No Firefox profile was found".

### Installer

- Picks a Python the dependencies support (3.11 to 3.14, 3.13 first) instead of
  the newest one installed. Python 3.15 has no ready-made `sphn`, which the stem
  separator needs, so installing with it failed. On macOS it offers to add 3.13
  through Homebrew when nothing suitable is found.
- An environment left behind by an unsupported Python is rebuilt.
- On macOS, reinstalling keeps your settings, and a failed install puts the
  previous one back. It used to delete it first and then say nothing changed.
- On Windows, the closing steps no longer run twice.

## 0.03

### Browser

- Streaming results and Songsterr tabs are one list instead of two. Each song
  carries up to three matching tabs nested beneath it, and picking a tab
  selects the track it sits under.
- Matching normalises remaster tags, feature credits and version suffixes,
  compares whole words rather than substrings, and requires the artist to
  agree. Live APIs: Korn 19/20, Architects 17/20, Meshuggah 19/20.
- The score panel's title names what it will produce: "Guitar Pro", "MIDI" or
  "Guitar Pro & MIDI".

### Scores

- Songsterr ornaments become real Guitar Pro grace notes. A flam arrives as a
  beat of near-zero length before the note it decorates; these are now written
  as a 32nd with `<GraceNotes>BeforeBeat</GraceNotes>`, exempt from the bar
  duration, which is how Guitar Pro itself stores them.
- Notes finer than a 64th no longer abort the conversion. Korn's "Freak On A
  Leash" has 34 genuine 128th notes, and a single unrepresentable beat was
  costing the entire 11-track score.

### Audio

- Alignment uses every available stem. Drums, bass, guitars/keys and vocals are
  each correlated against the notes their own instrument plays, and the
  normalised curves are summed before a peak is chosen. Repetitive music
  produces many near-equal peaks a phrase apart, so a single stem's answer is
  close to arbitrary: single-stem recovered 2 of 6 known shifts, summing
  recovers 6 of 6 within 10 ms.
- Confidence now reflects whether stems agree rather than how sharp one peak
  was — 15x where two stems land within 47 ms, 2.2x where they differ by 233 ms.
- The drum stem is kept for alignment even when excluded from the backing mix,
  which is the normal setting for playing along.

### Fixes

- **`scipy` was imported but never installed**, so embedding audio failed every
  time with a message that said only "audio embed failed". Replaced with numpy
  equivalents rather than adding a heavy dependency for two one-line filters.
- **Errors were counted but never shown.** The finish handler only received a
  boolean, so "Done with 2 errors" was all it could display. It now lists them.

### Setup

- The downloader is installed from inside the app, on consent, once a service
  has been chosen — the installer no longer asks about gamdl before you have
  picked a provider. Asked once per tool per session.

## 0.02

Fixes to make a fresh install actually work, plus double-click installers.

### Installers

- `install.command` (macOS) and `install.bat` (Windows). Both find a suitable
  Python, fetch the app if run on their own, build an isolated environment,
  and install a real app with an icon — Applications on macOS, Desktop and
  Start Menu on Windows.
- Bootstrap installers rather than frozen bundles: PyTorch is several
  gigabytes and unreliable to freeze, so the environment is built locally.

### Fixes

- **The install instructions were wrong and unrunnable.** The website showed a
  single copyable block that used `python -m venv` (there is no `python` on
  macOS, only `python3`) and put the macOS and Windows activation lines in the
  same block, so pasting it ran both. The venv was never created and pip then
  failed with `externally-managed-environment`. Split per platform, corrected,
  and the styled `$` prompts and `#` comments are gone.
- **CustomTkinter 6.0 compatibility.** A fresh install gets 6.0, which renamed
  the private hit-test the trackpad-scrolling fix depended on, silently
  disabling it. The fix now works on 5.x and 6.x, and falls back to walking the
  widget tree itself rather than depending on a private name at all.

### Changed

- The Songsterr panel header names what it will actually produce:
  "Guitar Pro", "MIDI", or "Guitar Pro & MIDI".

## 0.01 — first release

First tagged release. Everything below is either new in this version or was
reworked for it.

### Streaming services

- Pluggable providers instead of a single hard-wired service: **Apple Music**,
  **Spotify**, **TIDAL**, **Deezer**, and **Local Files**.
- The panel takes the selected service's brand colour — Apple red, Spotify
  green, TIDAL cyan, Deezer purple — across the header, options column,
  Search and Process buttons.
- Search and audio acquisition are separate concerns. Every provider can
  search; acquisition is a command you configure, because no single tool
  covers every service. Providers that cannot download say so plainly.
- First-run setup: no credentials ship with the app, and a welcome dialog
  points at Settings. Songsterr and Guitar Pro export need no account at all.

### Scores

- Songsterr tabs convert straight to Guitar Pro 8 rather than going through
  MIDI, which was quantising everything to a 16th grid and losing notes.
- Articulations carried through: palm mutes, ties, hammer-ons/pull-offs,
  slides, harmonics, bends, tremolo, ghost notes, and accents.
- Correct instrument tuning read from the Songsterr revision.
- Drum articulations mapped through the Guitar Pro kit, including a three-tom
  ladder and separate left/right kick notes where the source distinguishes
  them.

### Audio

- Optional backing track embedded into the `.gp`, aligned to the score by
  cross-correlating drum onsets against the drum stem.
- Stem selection per source, plus a combined mixdown.
- Choice of 4-source or 6-source demucs model.

### Fixes

- Library lookup ignored punctuation on one side only, so a title containing
  an apostrophe was never found and stems silently never extracted.
- The same lookup matched substrings, so "Bleed" could resolve to
  "Bleeding Mascara" and embed the wrong song's audio.
- Stem output folder was hardcoded to one model name, so the 6-source model
  produced nothing.
- Trackpad scrolling did nothing on Tk 9, which routes precision scrolling to
  `<TouchpadScroll>` rather than `<MouseWheel>`.

### Cross-platform

- No hardcoded paths. Helper tools are discovered on `PATH`, in the running
  venv, or in a folder you set.
- Config lives beside the app when that is writable, and in the per-user
  config directory otherwise.
- Runs on macOS and Windows.
