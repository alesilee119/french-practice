#!/usr/bin/env python3
"""Reject a hand-bumped service-worker cache name.

The shell cache id is the hash of the precache files. Audio clips stay in
the stable cache fr-audio. Run `python3 scripts/check_cache.py --write`
after editing a precache file.
"""
import argparse, hashlib, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHELL_FILES = [
    'index.html', 'styles.css', 'app.js', 'sheet.js', 'manifest.json',
    'apple-touch-icon.png', 'icon-192.png', 'icon-512.png', 'audio/silence.mp3',
]
PRECACHE = ['./'] + SHELL_FILES
AUDIO = 'fr-audio'


def die(msg):
    sys.exit('error: ' + msg)


def shell_id():
    h = hashlib.sha256()
    for name in SHELL_FILES:
        path = os.path.join(ROOT, name)
        if not os.path.isfile(path):
            die(f'{name} is in scripts/check_cache.py SHELL_FILES but is missing. Put the file back, or remove it from SHELL_FILES and run --write.')
        h.update(name.encode())
        h.update(b'\0')
        with open(path, 'rb') as f:
            h.update(f.read())
    return 'shell-' + h.hexdigest()[:12]


def precache_src():
    return '[' + ','.join("'" + name + "'" for name in PRECACHE) + ']'


def apply_write(text, sid):
    if not re.search(r"const SHELL='[^']+'", text):
        die("sw.js has no const SHELL='shell-...'. Do not set const C='fr-vN'. "
            "Keep const SHELL (hash of the precache files) and const AUDIO='fr-audio', then run python3 scripts/check_cache.py --write.")
    text = re.sub(r"const SHELL='[^']+'", f"const SHELL='{sid}'", text, count=1)
    text, n = re.subn(r'const F=\[.*?\]', 'const F=' + precache_src(), text, count=1)
    if n != 1:
        die('sw.js is missing const F=[...]. The precache list is SHELL_FILES in scripts/check_cache.py. Run python3 scripts/check_cache.py --write.')
    return text


def check(text, sid):
    bumped = re.search(r'fr-v\d+', text)
    if bumped:
        die(f"sw.js cache name contains {bumped.group(0)!r}. Do not hand-bump fr-vN: a new cache name deletes cached audio. "
            "The shell cache id is the hash of the precache files and audio stays in 'fr-audio'. Run: python3 scripts/check_cache.py --write")
    m = re.search(r"const SHELL='([^']+)'", text)
    if not m:
        die("sw.js is missing const SHELL='shell-...'. Run: python3 scripts/check_cache.py --write")
    if m.group(1) != sid:
        die(f"sw.js shell cache is {m.group(1)!r} but the precache files hash to {sid!r}. "
            "Run: python3 scripts/check_cache.py --write")
    audio = re.search(r"const AUDIO='([^']*)'", text)
    if not audio or audio.group(1) != AUDIO:
        found = f" (found {audio.group(1)!r})" if audio else ' (const AUDIO is missing)'
        die("sw.js audio cache must be const AUDIO='fr-audio'" + found +
            ". Audio filenames are content hashes, so this cache must keep its name across syncs.")
    fm = re.search(r'const F=(\[.*?\])', text)
    if not fm or fm.group(1) != precache_src():
        die(f"sw.js precache list must be {precache_src()}. Edit SHELL_FILES in scripts/check_cache.py, then run python3 scripts/check_cache.py --write.")
    if 'caches.open(SHELL)' not in text:
        die('sw.js must precache and update app files with caches.open(SHELL). Do not open the audio cache for index.html, js, or css.')
    if 'caches.open(AUDIO)' not in text:
        die("sw.js must store clipped audio with caches.open(AUDIO), not the shell cache. A shell-id change would otherwise delete every mp3.")
    compact = re.sub(r'\s+', '', text)
    if 'x!==SHELL&&x!==AUDIO' not in compact:
        die("sw.js activate must delete only caches other than SHELL and AUDIO (k.filter(x=>x!==SHELL&&x!==AUDIO)). Deleting AUDIO re-downloads every clip.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--sw', help='check this file instead of sw.js')
    a = ap.parse_args()
    path = a.sw or os.path.join(ROOT, 'sw.js')
    text = open(path).read()
    sid = shell_id()
    if a.write:
        if a.sw:
            die('--write updates sw.js in the repo. Do not pass --sw with --write.')
        new = apply_write(text, sid)
        if new != text:
            open(path, 'w').write(new)
            text = new
    check(text, sid)
    print(f'shell cache {sid}; audio cache {AUDIO}')

if __name__ == '__main__':
    main()
