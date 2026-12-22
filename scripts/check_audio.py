#!/usr/bin/env python3
"""Fail if an mp3 is not named by sheet.js or the builtin list in app.js.

scripts/sync_sheet.py only adds clips. It never removes one whose French
spelling changed before commit, so stray audio/<hash>.mp3 files pile up.
Delete the file, or regenerate it with scripts/sync_sheet.py so the hash is
written into window.SHEET_AUDIO.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def die(msg):
    sys.exit('error: ' + msg)


def sheet_hashes(text):
    m = re.search(r'window\.SHEET_AUDIO=(\[.*?\]);', text, re.S)
    if not m:
        die('sheet.js is missing window.SHEET_AUDIO. scripts/sync_sheet.py writes that list. Do not add audio hashes by hand.')
    return set(json.loads(m.group(1)))


def builtin_hashes(text):
    m = re.search(r'window\.SHEET_AUDIO\|\|\[\]\),(.*?)\]\)', text, re.S)
    if not m:
        die('app.js must keep builtin clip ids in `new Set([...(window.SHEET_AUDIO||[]), "<id>", ...])`. Do not add a second audio list.')
    return set(re.findall(r'"([0-9a-f]{8})"', m.group(1)))


def main():
    sheet = open(os.path.join(ROOT, 'sheet.js')).read()
    app = open(os.path.join(ROOT, 'app.js')).read()
    listed = sheet_hashes(sheet) | builtin_hashes(app)
    audio = os.path.join(ROOT, 'audio')
    files = {name[:-4] for name in os.listdir(audio) if name.endswith('.mp3') and name != 'silence.mp3'}
    stray = sorted(files - listed)
    missing = sorted(listed - files)
    if stray:
        sample = ', '.join('audio/' + h + '.mp3' for h in stray[:8])
        more = f' (+{len(stray) - 8} more)' if len(stray) > 8 else ''
        die(f'{len(stray)} clip(s) are not in sheet.js SHEET_AUDIO or the builtin list in app.js: {sample}{more}. '
            'Delete them. scripts/sync_sheet.py records a clip only when it writes that hash into SHEET_AUDIO.')
    if missing:
        sample = ', '.join(missing[:8])
        die(f'{len(missing)} listed clip(s) have no file: {sample}. Run scripts/sync_sheet.py so audio/<hash>.mp3 exists.')
    print(f'{len(files)} clips, each listed')

if __name__ == '__main__':
    main()
