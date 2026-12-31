#!/usr/bin/env python3
"""Copy Merlin recordings from an Android phone (USB, adb), then free the space on the phone.

Usage:
  python3 import_phone.py copy DEST            copy the recordings DEST does not hold yet
  python3 import_phone.py delete DEST          list the recordings that can be deleted from the phone
  python3 import_phone.py delete DEST --yes    delete them from the phone (permanent)

Files are compared by SHA-256, computed on the phone and on the computer, so renaming a file on
either side does not matter. Only recordings with an identical copy in DEST (or its subfolders)
are ever deleted. A name already used in DEST by a different recording is reported, not copied.
Needs adb and USB debugging allowed on the phone. Standard library only.
"""
import hashlib
import shlex
import subprocess
import sys
from pathlib import Path

PHONE = "/sdcard/Music/Merlin"


def adb(*args):
    r = subprocess.run(["adb", *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"adb {args[0]} failed: {(r.stderr or r.stdout).strip()}")
    return r.stdout


def phone_files():
    """{file name on the phone: sha256}, hidden files (pending or in the trash) left out."""
    out = adb("shell", f"cd {PHONE} && find . -type f ! -name '.*' -exec sha256sum {{}} +")
    return {line[66:].removeprefix("./"): line[:64] for line in sorted(out.splitlines(), key=lambda s: s[66:])}


def local_files(dest):
    """{sha256: path} of the files in dest and its subfolders, unfinished copies left out."""
    return {hashlib.sha256(p.read_bytes()).hexdigest(): p
            for p in dest.rglob("*") if p.is_file() and p.suffix != ".part"}


def copy(dest):
    dest.mkdir(parents=True, exist_ok=True)
    have = set(local_files(dest))
    phone = phone_files()
    copied = failed = 0
    for name, h in phone.items():
        if h in have:
            continue
        to = dest / name
        if to.exists():
            print(f"NOT COPIED, name used by a different recording: {name}")
            failed += 1
            continue
        to.parent.mkdir(parents=True, exist_ok=True)
        part = to.with_name(to.name + ".part")
        adb("pull", "-a", f"{PHONE}/{name}", str(part))
        if hashlib.sha256(part.read_bytes()).hexdigest() != h:
            part.unlink()
            print(f"NOT COPIED, checksum differs: {name}")
            failed += 1
            continue
        part.rename(to)
        have.add(h)
        copied += 1
        print(f"copied {name}")
    print(f"{copied} copied, {len(phone) - copied - failed} already in {dest}, {failed} not copied")
    return failed


def delete(dest, yes):
    local = local_files(dest)
    phone = phone_files()
    safe = [(name, local[h]) for name, h in phone.items() if h in local]
    for name, p in safe:
        if yes:
            adb("shell", f"rm {shlex.quote(f'{PHONE}/{name}')}")
        print(f"{'deleted' if yes else 'can delete'} {name}  (copy: {p.relative_to(dest)})")
    mb = sum(p.stat().st_size for _, p in safe) / 1e6
    print(f"{len(safe)} recordings, {mb:.0f} MB {'deleted' if yes else 'can be deleted'}; "
          f"{len(phone) - len(safe)} without a copy in {dest} stay on the phone")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--yes"]
    if len(args) != 2 or args[0] not in ("copy", "delete"):
        sys.exit(__doc__)
    folder = Path(args[1]).expanduser()
    sys.exit(bool(copy(folder)) if args[0] == "copy" else delete(folder, "--yes" in sys.argv))
