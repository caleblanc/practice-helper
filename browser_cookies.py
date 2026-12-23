#!/usr/bin/env python3
"""Read a streaming service's sign-in cookies straight from a browser.

Downloaders such as gamdl want a Netscape ``cookies.txt``. Exporting one by
hand with a browser extension works, but the file goes stale every few months
and has to be redone. Reading the cookies from the browser at download time
keeps them current for as long as the browser stays signed in.

Firefox is read directly. A running Firefox keeps its newest cookies in the
SQLite write-ahead log (``cookies.sqlite-wal``) rather than the main database,
so both files are copied and read together -- tools that copy only the main
file miss a sign-in that happened since Firefox last checkpointed. Firefox
also leaves old profiles lying around, so every profile is checked and the
one that actually holds the sign-in wins.

Chromium browsers and Safari go through yt-dlp's cookie extractor, which
handles their encryption (Chrome asks for Keychain access the first time) and
Safari's binary format (which needs Full Disk Access for this app).

Only cookies for the requested domain are written out, and the file is created
readable by the current user alone.
"""

from __future__ import annotations

import os
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

# id -> label, in the order the Settings menu shows them.
BROWSERS = {
    "firefox": "Firefox",
    "chrome":  "Chrome",
    "brave":   "Brave",
    "edge":    "Edge",
    "safari":  "Safari",
}


class CookieError(Exception):
    """A user-facing explanation of why cookies could not be read."""


def _applies(host: str, domain: str) -> bool:
    """Would a cookie set for `host` be sent to `domain`?

    Includes parent-domain cookies (.apple.com for music.apple.com) as well as
    the domain's own and its subdomains'.
    """
    host = host.lstrip(".").lower()
    domain = domain.lower()
    return (domain == host or domain.endswith("." + host)
            or host.endswith("." + domain))


# ── macOS protection ──────────────────────────────────────────────────────────
# macOS 27 stops other apps reading some browsers' folders, Firefox's and
# Chrome's among them, and does it without asking. glob() and is_dir() hide the
# refusal, so an installed, signed-in browser looks as if it were not there.

_MAC_FOLDERS = {
    "firefox": "Firefox",
    "chrome":  "Google/Chrome",
    "brave":   "BraveSoftware/Brave-Browser",
    "edge":    "Microsoft Edge",
}


def _mac_blocked(browser: str) -> bool:
    """Is `browser`'s data folder there, but refused to us?"""
    if sys.platform != "darwin" or browser not in _MAC_FOLDERS:
        return False
    base = Path.home() / "Library" / "Application Support" / _MAC_FOLDERS[browser]
    for folder in (base, base / "Profiles"):
        try:
            with os.scandir(folder) as it:
                next(it, None)
        except PermissionError:
            return True
        except OSError:
            continue
    return False


def _blocked_message(browser: str) -> str:
    # No permission is suggested: macOS attributes the app to the Python that
    # runs it, so allowing "Practice Helper" does nothing, and allowing Python
    # would open the same data to anything else that Python runs.
    label = BROWSERS.get(browser, browser)
    return (f"macOS is blocking access to {label}'s data. Use a cookies file "
            f"instead: in Settings, set the browser menu to “Don’t read from a "
            f"browser” and choose the file under it.")


# ── Firefox ───────────────────────────────────────────────────────────────────

def _firefox_roots() -> list[Path]:
    home = Path.home()
    if sys.platform == "darwin":
        return [home / "Library" / "Application Support" / "Firefox" / "Profiles"]
    if sys.platform == "win32":
        appdata = Path(os.environ.get("APPDATA", home / "AppData" / "Roaming"))
        return [appdata / "Mozilla" / "Firefox" / "Profiles"]
    return [home / ".mozilla" / "firefox",
            home / "snap" / "firefox" / "common" / ".mozilla" / "firefox",
            home / ".var" / "app" / "org.mozilla.firefox" / ".mozilla" / "firefox"]


def _firefox_profiles() -> list[Path]:
    """Profiles with a cookie store, most recently used first."""
    found = []
    for root in _firefox_roots():
        if root.is_dir():
            found += [p.parent for p in root.glob("*/cookies.sqlite")]

    def last_used(p: Path) -> float:
        times = [f.stat().st_mtime for f in (p / "cookies.sqlite",
                                             p / "cookies.sqlite-wal") if f.exists()]
        return max(times, default=0)
    return sorted(found, key=last_used, reverse=True)


def _firefox_rows(profile: Path, domain: str) -> list[tuple]:
    """(host, path, secure, expiry_s, name, value) for cookies under `domain`."""
    with tempfile.TemporaryDirectory(prefix="ph_ff_") as tmp:
        # Copy the database together with its WAL; a running Firefox holds the
        # newest cookies there and locks the original.
        for suffix in ("", "-wal", "-shm"):
            src = profile / f"cookies.sqlite{suffix}"
            if src.exists():
                shutil.copy2(src, Path(tmp) / f"cookies.sqlite{suffix}")
        con = sqlite3.connect(str(Path(tmp) / "cookies.sqlite"))
        try:
            rows = con.execute(
                "SELECT host, path, isSecure, expiry, name, value, originAttributes "
                "FROM moz_cookies").fetchall()
        except sqlite3.DatabaseError:
            return []
        finally:
            con.close()

    # Prefer the normal browsing context over containers and private-ish
    # partitions when the same cookie exists in both.
    best: dict[tuple, tuple] = {}
    for host, path, secure, expiry, name, value, origin in rows:
        if not _applies(host, domain):
            continue
        key = (host, path, name)
        if key not in best or (origin == "" and best[key][6] != ""):
            best[key] = (host, path, secure, expiry, name, value, origin)

    out = []
    for host, path, secure, expiry, name, value, _ in best.values():
        expiry = int(expiry or 0)
        if expiry > 10**11:        # newer Firefox stores milliseconds
            expiry //= 1000
        out.append((host, path, bool(secure), expiry, name, value))
    return out


def _from_firefox(domain: str, required: tuple) -> list[tuple]:
    # Checked first: depending on which folder is refused, the search below
    # either finds nothing or raises.
    if _mac_blocked("firefox"):
        raise CookieError(_blocked_message("firefox"))
    profiles = _firefox_profiles()
    if not profiles:
        raise CookieError("No Firefox profile was found on this computer.")
    fallback = []
    for prof in profiles:
        try:
            rows = _firefox_rows(prof, domain)
        except PermissionError:
            raise CookieError(_blocked_message("firefox")
                              if sys.platform == "darwin" else
                              "Firefox's cookies could not be read: permission denied.")
        names = {r[4] for r in rows}
        if rows and all(n in names for n in required):
            return rows
        if rows and not fallback:
            fallback = rows
    return fallback


# ── Everything else, via yt-dlp ───────────────────────────────────────────────

class _QuietLogger:
    def debug(self, msg): pass
    def info(self, msg): pass
    def warning(self, msg): pass
    def error(self, msg): pass


def _from_ytdlp(browser: str, domain: str) -> list[tuple]:
    try:
        from yt_dlp.cookies import extract_cookies_from_browser
    except ImportError:
        raise CookieError(f"Reading cookies from {BROWSERS.get(browser, browser)} "
                          f"needs yt-dlp. Install it with: pip install yt-dlp")
    try:
        jar = extract_cookies_from_browser(browser, logger=_QuietLogger())
    except Exception as e:
        if _mac_blocked(browser):
            raise CookieError(_blocked_message(browser))
        hint = ""
        if browser == "safari":
            hint = (" Safari's cookies need Full Disk Access: System Settings → "
                    "Privacy & Security → Full Disk Access.")
        raise CookieError(f"Could not read {BROWSERS.get(browser, browser)} "
                          f"cookies: {e}.{hint}")
    out = []
    for c in jar:
        if _applies(c.domain, domain):
            out.append((c.domain, c.path or "/", bool(c.secure),
                        int(c.expires or 0), c.name, c.value or ""))
    return out


# ── Public API ────────────────────────────────────────────────────────────────

def export_cookies(browser: str, domain: str, dest, required: tuple = ()) -> int:
    """Write `browser`'s cookies for `domain` to `dest` as a Netscape cookies.txt.

    `required` names cookies that prove the user is signed in; if any is
    absent a CookieError says so rather than handing the downloader a file it
    will reject with a less helpful message. Returns the number written.
    """
    browser = (browser or "").strip().lower()
    if browser not in BROWSERS:
        raise CookieError(f"Unknown browser “{browser}”.")
    label = BROWSERS[browser]

    rows = (_from_firefox(domain, required) if browser == "firefox"
            else _from_ytdlp(browser, domain))
    if not rows:
        raise CookieError(f"No {domain} cookies were found in {label}. "
                          f"Open {domain} in {label} and sign in, then try again.")
    names = {r[4] for r in rows}
    absent = [n for n in required if n not in names]
    if absent:
        raise CookieError(f"{label} has {domain} cookies but is not signed in "
                          f"(missing {', '.join(absent)}). Sign in at {domain} "
                          f"in {label}, then try again.")

    lines = ["# Netscape HTTP Cookie File",
             f"# Read from {label} by Practice Helper. Treat like a password.", ""]
    for host, path, secure, expiry, name, value in rows:
        lines.append("\t".join([
            host, "TRUE" if host.startswith(".") else "FALSE", path or "/",
            "TRUE" if secure else "FALSE", str(expiry), name, value]))

    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    os.replace(tmp, dest)
    try:
        os.chmod(dest, 0o600)
    except OSError:
        pass
    return len(rows)


if __name__ == "__main__":
    # python browser_cookies.py firefox music.apple.com out.txt [required...]
    if len(sys.argv) < 4:
        sys.exit("usage: browser_cookies.py BROWSER DOMAIN OUT [REQUIRED_COOKIE...]")
    try:
        n = export_cookies(sys.argv[1], sys.argv[2], sys.argv[3], tuple(sys.argv[4:]))
    except CookieError as e:
        sys.exit(str(e))
    print(f"Wrote {n} cookies to {sys.argv[3]}")
