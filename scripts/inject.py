#!/usr/bin/env python3
"""Prepare authorized user inputs, invoke cyan, and verify the output."""
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

ROOT = Path(os.environ.get("GITHUB_WORKSPACE", ".")).resolve()
OUTPUT = ROOT / "output" / "Tweaked.ipa"


def prepare(source, destination, extensions):
    source = source.strip()
    if not source:
        raise ValueError("Empty input file source")
    url = urlsplit(source)
    if url.scheme:
        if url.scheme != "https" or not url.hostname or url.username or url.password:
            raise ValueError("Only HTTPS direct download URLs without embedded credentials are supported")
        name = PurePosixPath(unquote(url.path)).name
        local = None
    else:
        local = (ROOT / source).resolve()
        if not local.is_relative_to(ROOT) or not local.is_file():
            raise ValueError("Repository input must be an existing file inside the repository")
        name = local.name
    if not name or Path(name).suffix.lower() not in extensions:
        raise ValueError("Input filename must end in " + ", ".join(extensions))
    target = destination / name
    if target.exists():
        raise ValueError("Duplicate input filename: " + name)
    if local is not None:
        shutil.copy2(local, target)
    else:
        try:
            subprocess.run(
                ["curl", "--fail", "--silent", "--show-error", "--location",
                 "--proto", "=https", "--proto-redir", "=https",
                 "--max-time", "900", "--retry", "2", "--output", str(target), "--", source],
                check=True,
            )
        except subprocess.CalledProcessError:
            raise ValueError("Download failed; verify the direct HTTPS file URL") from None
    if target.stat().st_size == 0:
        raise ValueError("Input file is empty")
    return target


def inspect_ipa(path):
    with zipfile.ZipFile(path) as archive:
        for item in archive.infolist():
            name = PurePosixPath(item.filename)
            if name.is_absolute() or ".." in name.parts:
                raise ValueError("Unsafe IPA archive path")
        plists = [
            n for n in archive.namelist()
            if len(PurePosixPath(n).parts) == 3
            and n.startswith("Payload/")
            and PurePosixPath(n).parts[1].endswith(".app")
            and n.endswith("/Info.plist")
        ]
        if len(plists) != 1:
            raise ValueError("IPA must contain exactly one top-level Payload/*.app/Info.plist")
        info = plistlib.loads(archive.read(plists[0]))
        bundle = info.get("CFBundleIdentifier")
        executable = info.get("CFBundleExecutable")
        if not isinstance(bundle, str) or not bundle:
            raise ValueError("Missing app Bundle ID")
        if not isinstance(executable, str) or Path(executable).name != executable:
            raise ValueError("Missing or invalid app executable")
        if str(PurePosixPath(plists[0]).parent / executable) not in archive.namelist():
            raise ValueError("Missing app executable in IPA")
        return bundle


def main():
    if os.environ.get("AUTHORIZED", "").lower() != "true":
        raise ValueError("Confirm that you have permission to modify and distribute the inputs")
    with tempfile.TemporaryDirectory(prefix="tweakedipa-") as tmp:
        work = Path(tmp)
        ipa_dir = work / "ipa"
        tweak_dir = work / "tweaks"
        ipa_dir.mkdir()
        tweak_dir.mkdir()
        ipa = prepare(os.environ["IPA_SOURCE"], ipa_dir, {".ipa"})
        sources = [s.strip() for s in os.environ["TWEAK_SOURCES"].replace("\n", ",").split(",") if s.strip()]
        if not sources:
            raise ValueError("Specify at least one DEB or DYLIB")
        tweaks = [prepare(s, tweak_dir, {".deb", ".dylib"}) for s in sources]
        bundle = inspect_ipa(ipa)
        expected = os.environ.get("EXPECTED_BUNDLE_ID", "").strip()
        if expected and bundle != expected:
            raise ValueError("IPA Bundle ID does not match the expected Bundle ID")
        print("IPA validated. Injecting " + str(len(tweaks)) + " tweak file(s).", flush=True)
        OUTPUT.parent.mkdir(exist_ok=True)
        if OUTPUT.exists():
            raise ValueError("Output already exists; refusing to overwrite")
        subprocess.run(["cyan", "-i", str(ipa), "-o", str(OUTPUT), "-f",
                        *map(str, tweaks)], check=True)
        if inspect_ipa(OUTPUT) != bundle:
            raise ValueError("Output Bundle ID changed unexpectedly")
        with zipfile.ZipFile(OUTPUT) as archive:
            if archive.testzip() is not None:
                raise ValueError("Output IPA failed ZIP integrity check")
        print("Created output/Tweaked.ipa. Apple signing is still required.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, plistlib.InvalidFileException,
            zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
        print("Injection failed: " + str(exc), file=sys.stderr)
        sys.exit(1)
