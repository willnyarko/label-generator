"""Public release contract, from the signing command to the desktop service."""

import hashlib
import io
import json
from pathlib import Path
import runpy
import threading
import time

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient
import pytest

from label_generator.service.app import create_app
from label_generator_desktop import __version__, recovery, release, updates
from test_updater import make_zip

TARGETS = ("windows-x64", "macos-arm64", "macos-x64", "linux-x64", "linux-arm64")


def public(key):
    return key.public_key().public_bytes_raw().hex()


def signed(key, *, version="9.0.0", target="linux-x64", **changes):
    doc = {
        "application": "Label Generator", "version": version, "notes": "Sample notes",
        "url": f"{release.RELEASES}/tag/v{version}",
        "files": {target: {"name": f"label-generator-{target}.zip", "sha256": "a" * 64}},
    }
    doc.update(changes)
    doc["signature"] = key.sign(release.signed_bytes(doc)).hex()
    return doc


def channel(tmp_path, key):
    install = recovery.Install(tmp_path / "Original", "linux-x64", "Label Generator")
    return updates.UpdateChannel("2.0.0", release.FEED, install, tmp_path / "stage", None, key=key)


def settled(checker):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        status = checker.status()
        if status["state"] not in ("checking", "working"):
            return status
        time.sleep(.01)
    pytest.fail("update operation did not finish")


def test_slow_feed_does_not_block_work_or_install_on_its_own(tmp_path, monkeypatch):
    key = Ed25519PrivateKey.generate()
    gate = threading.Event()
    calls = []

    def fetch(url, *, timeout):
        calls.append(url)
        assert gate.wait(5)
        return io.BytesIO(json.dumps(signed(key)).encode())

    monkeypatch.setattr(release, "fetch", fetch)
    checker = channel(tmp_path, public(key))
    with TestClient(create_app(updater=checker)) as client:
        try:
            assert checker.check()["state"] == "checking"
            assert client.get("/api/config").json()["update"]
            assert client.post("/api/update/check").json()["state"] == "checking"
        finally:
            gate.set()
        assert settled(checker)["notes"] == "Sample notes"
        assert client.post("/api/update/defer").json()["state"] == "deferred"
        assert client.post("/api/update").json()["state"] == "deferred"
        client.post("/api/update/check")
        assert settled(checker)["state"] == "available"
        for path in ("", "/opened", "/check", "/defer"):
            response = client.post("/api/update" + path, headers={"Origin": "https://example.invalid"})
            assert response.status_code == 403
    assert calls == [release.FEED, release.FEED]
    assert not checker.stage.exists()


@pytest.mark.parametrize("changes,expected", [
    ({"version": "2.0.0"}, "current"), ({"version": "1.9.9"}, "current"),
    ({"version": "2.0.1-beta"}, "unavailable"), ({"target": "linux-arm64"}, "unavailable"),
    ({"application": "Other"}, "unavailable"), ({"url": "https://example.invalid"}, "unavailable"),
    ({"files": {"linux-x64": {"name": "label-generator-linux-x64.zip", "sha256": "ab"}}}, "unavailable"),
    ({"files": {"linux-x64": {"name": "label-generator-windows-x64.zip", "sha256": "a"*64}}}, "unavailable"),
    ({"files": {"linux-x64": {"name": "../payload.zip", "sha256": "a"*64}}}, "unavailable"),
])
def test_only_offer_newer_stable_exact_target(tmp_path, monkeypatch, changes, expected):
    key = Ed25519PrivateKey.generate()
    data = json.dumps(signed(key, **changes)).encode()
    monkeypatch.setattr(release, "fetch", lambda *a, **kw: io.BytesIO(data))
    checker = channel(tmp_path, public(key))
    checker.check()
    assert settled(checker)["state"] == expected
    assert checker.start()["state"] == expected


@pytest.mark.parametrize("case", ["offline", "too-large", "malformed", "unsigned", "tampered", "other-key"])
def test_unavailable_or_untrusted_feed_cannot_install(tmp_path, monkeypatch, case):
    key = Ed25519PrivateKey.generate()
    doc = signed(key)
    if case == "unsigned":
        del doc["signature"]
    elif case == "tampered":
        doc["notes"] += " modified"
    elif case == "other-key":
        key = Ed25519PrivateKey.generate()

    def fetch(url, *, timeout):
        if case == "offline":
            raise TimeoutError
        data = b"{" if case == "malformed" else json.dumps(doc).encode()
        return io.BytesIO(data + (b" " * release.MAX_MANIFEST if case == "too-large" else b""))

    monkeypatch.setattr(release, "fetch", fetch)
    checker = channel(tmp_path, public(key))
    checker.check()
    assert settled(checker)["state"] == "unavailable"
    assert checker.start()["state"] == "unavailable"
    assert not checker.stage.exists()


def test_feed_and_redirects_are_restricted():
    def unexpected(*a, **kw):
        pytest.fail("an untrusted feed was contacted")

    assert updates.read_release("1.0.0", release.FEED, "linux-x64", opener=unexpected) is None
    for url in ("http://github.com/a", "https://github.com.example.invalid/a"):
        assert updates.read_release("1.0.0", url, "linux-x64", key="a"*64, opener=unexpected) is None
        with pytest.raises(ValueError):
            release._Redirects().redirect_request(None, None, 302, "", {}, url)


@pytest.fixture
def packages(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(tmp_path))
    tools = runpy.run_path(str(Path(__file__).resolve().parents[1] / "packaging/release_manifest.py"))
    key = Ed25519PrivateKey.generate()
    settings = {release.PUBLIC_KEY_ENV: public(key), updates.MANIFEST_URL_ENV: release.FEED}
    assert set(tools["TARGETS"]) == set(TARGETS)
    for target in TARGETS:
        make_zip(tmp_path / f"label-generator-{target}.zip", __version__, target=target,
                 overrides={"settings": settings})
    return tools["write_release"], key


def test_publisher_and_client_agree_on_every_versioned_download(tmp_path, packages):
    publish, key = packages
    path = publish(tmp_path, "Sample release", key, f"v{__version__}")
    data = path.read_bytes()
    for target in TARGETS:
        info = updates.read_release("0.0.1", release.FEED, target, key=public(key),
                                    opener=lambda *a, **kw: io.BytesIO(data))
        name = f"label-generator-{target}.zip"
        assert info.file_url == f"{release.RELEASES}/download/v{__version__}/{name}"
        assert info.sha256 == hashlib.sha256((tmp_path / name).read_bytes()).hexdigest()
        assert info.notes == "Sample release" and info.is_newer
    with pytest.raises(FileExistsError):
        publish(tmp_path, "Duplicate", key, f"v{__version__}")


@pytest.mark.parametrize("problem", ["tag", "key", "missing", "version", "platform"])
def test_never_sign_a_mixed_set(tmp_path, packages, problem):
    publish, key = packages
    archive = tmp_path / "label-generator-linux-x64.zip"
    tag = f"v{__version__}"
    if problem == "tag":
        tag += "-beta"
    elif problem == "key":
        key = Ed25519PrivateKey.generate()
    elif problem == "missing":
        archive.unlink()
    else:
        make_zip(archive, "0.1.0" if problem == "version" else __version__,
                 target="linux-arm64" if problem == "platform" else "linux-x64",
                 overrides={"settings": {release.PUBLIC_KEY_ENV: public(key),
                                         updates.MANIFEST_URL_ENV: release.FEED}})
    with pytest.raises((FileNotFoundError, ValueError)):
        publish(tmp_path, "Sample", key, tag)
    assert not (tmp_path / "latest.json").exists()


@pytest.mark.parametrize("failure", ["damaged", "changed-key", "wrong-channel"])
def test_reject_package_before_interpreter_probe(tmp_path, monkeypatch, failure):
    key = Ed25519PrivateKey.generate()
    checker = channel(tmp_path, public(key))
    settings = {release.PUBLIC_KEY_ENV: public(key), updates.MANIFEST_URL_ENV: release.FEED}
    if failure == "changed-key":
        settings[release.PUBLIC_KEY_ENV] = "a"*64
    if failure == "wrong-channel":
        settings[updates.MANIFEST_URL_ENV] = "https://example.invalid"
    archive = tmp_path / "sample.zip"
    digest = make_zip(archive, "9.0.0", overrides={"settings": settings})
    doc = signed(key, files={"linux-x64": {"name": "label-generator-linux-x64.zip", "sha256": digest}})

    def fetch(url, *, timeout):
        if url == release.FEED:
            return io.BytesIO(json.dumps(doc).encode())
        assert url == f"{release.RELEASES}/download/v9.0.0/label-generator-linux-x64.zip"
        return io.BytesIO(b"partial" if failure == "damaged" else archive.read_bytes())

    probed = []
    monkeypatch.setattr(release, "fetch", fetch)
    monkeypatch.setattr(updates, "verify_runtime", lambda *args: probed.append(args))
    checker.check()
    assert settled(checker)["state"] == "available"
    checker.start()
    assert settled(checker)["state"] == "error"
    assert not probed and not checker.stage.exists()


def test_release_version_matches_both_packages():
    import tomllib
    from label_generator import __version__ as engine_version

    metadata = Path(__file__).resolve().parents[1] / "pyproject.toml"
    assert tomllib.loads(metadata.read_text(encoding="utf-8"))["project"]["version"] == engine_version == __version__


@pytest.mark.parametrize("args", [
    ["--update-public-key", ""],
    ["--update-public-key", "abc"],
    ["--update-public-key", "a"*64, "--update-url", "https://example.invalid/releases"],
    ["--update-url", release.FEED],
])
def test_bad_release_configuration_stops_before_build(tmp_path, monkeypatch, args):
    import sys

    script = Path(__file__).resolve().parents[1] / "packaging/assemble.py"
    monkeypatch.syspath_prepend(str(script.parent))
    tools = runpy.run_path(str(script))
    monkeypatch.setattr(sys, "argv", [str(script), "--out", str(tmp_path), "--zip", *args])
    monkeypatch.setitem(tools["main"].__globals__, "assemble", lambda *a: pytest.fail("started building"))
    with pytest.raises(SystemExit) as exc:
        tools["main"]()
    assert exc.value.code == 2
    assert not list(tmp_path.iterdir())
