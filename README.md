# Practice Helper

**v0.03**

Find a song, pull down its audio, split it into stems, and get a Guitar Pro
score — from one window.

Built for learning parts by ear and by eye at the same time: the score comes
from Songsterr, the audio comes from your streaming service, and the two can be
combined into a single Guitar Pro file with the recording embedded and lined up
to the notation.

---

## What it does

| | |
|---|---|
| **Songsterr → Guitar Pro 8** | Full arrangement, written directly as `.gp` — no MIDI round-trip, so nothing is quantised away |
| **Songsterr → MIDI** | Standard MIDI file, filtered by instrument |
| **Streaming → stems** | Split a track into drums / bass / vocals / other (or a 6-source split adding guitar and piano) |
| **Audio in the score** | Embed the recording into the `.gp`, aligned to bar 1 by matching drum onsets |
| **Organised output** | Every song lands in its own `Artist - Title/` folder |

Songsterr and Guitar Pro export need **no account**. A streaming service is
only required for audio and stems.

## Supported services

| Service | Search | Download |
|---|---|---|
| Apple Music | ✅ | ✅ via [gamdl](https://github.com/glomatico/gamdl) and your own subscription cookies |
| Spotify | ✅ your own API app | ❌ no download API exists |
| TIDAL | ✅ your own API app | ❌ supply your own command |
| Deezer | ✅ no account needed | ❌ supply your own command |
| Local Files | ✅ folder search | n/a — already on disk |

Search and downloading are deliberately separate. Any service can be used to
*find* a track; getting the audio is a command you configure in Settings, so
the app never has to bundle a downloader for a service that has no legitimate
one. Providers that cannot download still work fine — pair them with a local
copy of the audio.

The interface takes on the brand colour of whichever service is selected.

## Requirements

- Python 3.11 to 3.14 (3.13 recommended)
- Guitar Pro 8 (to open the scores)
- **ffmpeg** on your `PATH` — required on Windows and Linux, optional on macOS
- Optional: `gamdl` 4 (not 5) for Apple Music downloads, and an Apple Music subscription

## Install

### Download the installer (recommended)

Grab the zip for your platform from the
[latest release](https://github.com/caleblanc/practice-helper/releases/latest),
unzip it, and run it. It builds an isolated Python environment and installs the
app — no terminal needed.

- **macOS** — unzip, then **right-click `install.command` and choose Open**.
  A plain double-click is refused the first time because the installer is not
  code-signed. It installs *Practice Helper.app* into your Applications folder.
- **Windows** — unzip and double-click `install.bat`, keeping the `scripts`
  folder beside it. It creates Desktop and Start Menu shortcuts.

They are zipped rather than offered as bare files because GitHub strips the
executable bit from release assets, which would leave `install.command`
opening in TextEdit instead of running.

The installer needs [Python 3.11 to 3.14](https://www.python.org/downloads/) already
present (on Windows, tick **Add python.exe to PATH** when installing it). It
will tell you if it is missing rather than failing halfway through.

It is a bootstrap installer, not a frozen bundle. Stem separation depends on
PyTorch, which is several gigabytes and unreliable to freeze; building the
environment on your machine is a smaller download and far more likely to work.

### From source

Pick **one** of these — not both.

macOS / Linux:

```bash
git clone https://github.com/caleblanc/practice-helper
cd practice-helper
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 app.py
```

Windows:

```bat
git clone https://github.com/caleblanc/practice-helper
cd practice-helper
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

On macOS the command is `python3`, not `python` — plain `python` does not exist
there, and using it leaves you without a virtual environment and then a
confusing `externally-managed-environment` error from pip.

On first launch the app has nothing configured and will offer to open Settings.
Everything is set up from there — no config file editing required.

## First-time setup per service

**Apple Music** — sign in at `music.apple.com` in your browser, then in
Settings pick that browser under **Read cookies from browser** and press
**Test**. The app reads a fresh sign-in each time it downloads, so nothing goes
stale. Firefox works as-is; Chrome, Brave and Edge ask once for Keychain
access; Safari needs Full Disk Access for the app. The app offers to install
`gamdl` when you choose Apple Music.

On macOS 27, the system stops other apps reading Firefox's and Chrome's data
without asking. If Test reports that, use a cookies file. Allowing Practice
Helper in Privacy & Security has no effect, because macOS sees the app as Python.

Prefer a file? Export your `music.apple.com` cookies to a `cookies.txt` with an
extension such as "Get cookies.txt LOCALLY" (Chrome) or "cookies.txt"
(Firefox) and point **Or use a cookies file** at it. Treat either like a
password.

**Spotify** — create a free app at
[developer.spotify.com/dashboard](https://developer.spotify.com/dashboard) and
paste the Client ID and Secret into Settings.

**TIDAL** — create an app at
[developer.tidal.com](https://developer.tidal.com), then enter the Client ID,
Secret, and your country code.

**Deezer** — nothing to set up.

**Local Files** — point Settings at your music folder.

Credentials are stored in your local `config.json`, which is git-ignored and
never leaves your machine.

## Where things go

```
<songs folder>/
└── Artist - Title/
    ├── Artist - Title.gp          score, optionally with audio embedded
    ├── Artist - Title.mid
    ├── Artist - Title (Full).m4a
    ├── Artist - Title (OD).wav    drums only
    └── Artist - Title (bass).wav  …and any other stems you ticked
```

## Notes

Stem separation is [demucs](https://github.com/adefossez/demucs). It is slow on
CPU and much faster on an Apple Silicon GPU or CUDA, both of which are used
automatically when available.

Audio alignment assumes a roughly constant tempo. It finds the offset by
cross-correlating the score's drum hits against the extracted drum stem, and
reports a confidence score — a low one usually means the recording drifts and
the single offset will not hold all the way through.

See [DISCLAIMER.md](DISCLAIMER.md) before use.

## Licence

MIT — see [LICENSE](LICENSE).
