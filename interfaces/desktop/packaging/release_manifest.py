"""Sign a complete set of verified desktop ZIPs for GitHub Releases."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from zipfile import ZipFile

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from assemble import APP_NAME, TARGETS
from label_generator_desktop import __version__, recovery, release


def write_release(folder: Path, notes: str, key: Ed25519PrivateKey, tag: str) -> Path:
    """Only sign the intended application, version, channel and five distinct targets."""
    if tag != f"v{__version__}" or not release.VERSION.fullmatch(__version__):
        raise ValueError("Release tag must match the desktop version")
    if not notes.strip():
        raise ValueError("Include a short summary for the update notice")
    public = key.public_key().public_bytes_raw().hex()
    files = {}
    for target in sorted(TARGETS):
        path = folder / f"label-generator-{target}.zip"
        if not 0 < path.stat().st_size <= release.MAX_PACKAGE:
            raise ValueError(f"Invalid package size for {target}")
        runtime = recovery.Install(Path(), target, APP_NAME).package(Path()).runtime.as_posix()
        with path.open("rb") as stream:
            with ZipFile(stream) as archive:
                record = json.loads(archive.read(runtime))
                if archive.testzip() is not None:
                    raise ValueError(f"Corrupt archive for {target}")
            stream.seek(0)
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        settings = record["settings"]
        if (record["version"] != __version__ or record["application"] != APP_NAME
                or record["update_protocol"] != recovery.PROTOCOL or record["target"] != target
                or settings.get("LABEL_GENERATOR_UPDATE_URL") != release.FEED
                or settings.get(release.PUBLIC_KEY_ENV) != public):
            raise ValueError(f"Wrong desktop build or signing key for {target}")
        files[target] = {"name": path.name, "sha256": digest}

    manifest = {"application": APP_NAME, "version": __version__, "notes": notes.strip(),
                "url": f"{release.RELEASES}/tag/{tag}", "files": files}
    manifest["signature"] = key.sign(release.signed_bytes(manifest)).hex()
    release.verify(manifest, public)
    data = (json.dumps(manifest, indent=2) + "\n").encode()
    if len(data) > release.MAX_MANIFEST:
        raise ValueError("Release notes are too long")
    destination = folder / "latest.json"
    with destination.open("xb") as output:
        output.write(data)
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--notes", type=Path, default=HERE / "release-notes.txt")
    args = parser.parse_args()
    secret = os.environ.pop("LABEL_GENERATOR_SIGNING_KEY", "")
    if not secret:
        parser.error("Set LABEL_GENERATOR_SIGNING_KEY for the signing step only")
    key = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(secret))
    print(write_release(args.out, args.notes.read_text(encoding="utf-8"), key, args.tag))
