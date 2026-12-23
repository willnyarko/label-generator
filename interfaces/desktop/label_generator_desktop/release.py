"""The public desktop channel. Only build-time settings establish trust."""

from __future__ import annotations

import json
import re
import ssl
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener

RELEASES = "https://github.com/willnyarko/label-generator/releases"
FEED = RELEASES + "/latest/download/latest.json"
PUBLIC_KEY_ENV = "LABEL_GENERATOR_UPDATE_PUBLIC_KEY"
VERSION = re.compile(r"(?:0|[1-9][0-9]{0,8})(?:\.(?:0|[1-9][0-9]{0,8})){2}")
MAX_MANIFEST = 65536
MAX_PACKAGE = 512 * 1024 * 1024


def signed_bytes(manifest: dict) -> bytes:
    fields = {k: v for k, v in manifest.items() if k != "signature"}
    return json.dumps(fields, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def verify(manifest: dict, key: str) -> None:
    """Authenticate the version, notes and all platform digests together."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    signer = Ed25519PublicKey.from_public_bytes(bytes.fromhex(key))
    signer.verify(bytes.fromhex(manifest["signature"]), signed_bytes(manifest))
    version = manifest["version"]
    if (not VERSION.fullmatch(version) or manifest.get("application") != "Label Generator"
            or manifest.get("url") != f"{RELEASES}/tag/v{version}"
            or not isinstance(manifest.get("notes"), str) or not isinstance(manifest.get("files"), dict)):
        raise ValueError("Invalid desktop release metadata")


class _Redirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        dest = urlsplit(newurl)
        if dest.scheme != "https" or dest.netloc.lower() not in {
            "github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com",
        }:
            raise ValueError("Unexpected release download location")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url: str, *, timeout: float):
    """Include public roots when the bundled Python has no system CA directory."""
    import certifi

    context = ssl.create_default_context()
    context.load_verify_locations(cafile=certifi.where())
    client = build_opener(HTTPSHandler(context=context), _Redirects())
    return client.open(Request(url, headers={"User-Agent": "Label-Generator-Desktop"}), timeout=timeout)
