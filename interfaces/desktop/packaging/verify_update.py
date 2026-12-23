"""Exercise a signed release on its target OS using a throwaway installation.

Run with Python 3.12 on the target machine. No credentials, signing key, GUI
automation or contact with GitHub is required. The candidate ZIP stays intact.
"""

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time
from urllib.request import Request, urlopen
from zipfile import ZipFile


def previous_copy(archive, dest):
    # Simulate a launcher from the same protocol family with a lower version.
    with ZipFile(archive) as bundle:
        for entry in bundle.infolist():
            path = Path(bundle.extract(entry, dest))
            if os.name != "nt":
                path.chmod(entry.external_attr >> 16 & 0o777)
    runtime, = dest.rglob("RUNTIME.json")
    record = json.loads(runtime.read_bytes())
    version = record["version"]
    record["version"] = "0.0.1"
    runtime.write_text(json.dumps(record), encoding="utf-8")
    init, = dest.rglob("label_generator_desktop/__init__.py")
    init.write_text(init.read_text(encoding="utf-8").replace(f'"{version}"', '"0.0.1"'), encoding="utf-8")
    target = record["target"]
    if target.startswith("windows"):
        # Same supervisor as the GUI launcher, with console output for CI.
        command = [str(runtime.parent / record["interpreter"]), "-I", "-m", "label_generator_desktop"]
    elif target.startswith("macos"):
        command = [str(runtime.parent.parent / "MacOS/Label Generator")]
    else:
        command = [str(runtime.parent / "label-generator")]
    return command, version


@contextmanager
def application(command, home, source):
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    env = {**os.environ, "HOME": str(home), "XDG_DATA_HOME": str(home), "LOCALAPPDATA": str(home),
           "BROWSER": "cmd.exe /c echo %s" if os.name == "nt" else "true %s", "NO_PROXY": "127.0.0.1"}
    process = subprocess.Popen([*command, "--port", str(port), "--browser", "--update-url", str(source)],
                               env=env)
    base = f"http://127.0.0.1:{port}"

    def api(path, data=None, headers=None):
        request = Request(base + path, data=data, headers=headers or {})
        with urlopen(request, timeout=10) as response:
            return json.load(response)

    def wait(path, predicate, timeout=100):
        deadline = time.monotonic() + timeout
        last = None
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(f"Launcher stopped with {process.returncode}")
            try:
                last = api(path)
                if predicate(last):
                    return last
            except (OSError, ValueError):
                pass
            time.sleep(.25)
        raise TimeoutError((path, last))

    try:
        yield api, wait
    finally:
        if process.poll() is None:
            process.terminate()
        process.wait(timeout=15)
        time.sleep(1)  # The worker exits when its supervisor closes its pipe.


def check_labels(api):
    body = (b'--lg\r\nContent-Disposition: form-data; name="file"; filename="test.csv"\r\n'
            b'Content-Type: text/csv\r\n\r\ncollection_name,call_number,repo_code,title,top_ind,child_ind\n'
            b'Papers,MS 12,BRBL,Letters,7,1-8\n\r\n--lg--\r\n')
    record = api("/api/analyze", body, {"Content-Type": "multipart/form-data; boundary=lg"})
    result = api("/api/generate", json.dumps({"token": record["token"]}).encode(),
                 {"Content-Type": "application/json"})
    assert len(result["files"]) == 4


def test_install(folder, target, home):
    command, version = previous_copy(folder / f"label-generator-{target}.zip", home / "Original")
    with application(command, home, folder / "latest.json") as (api, wait):
        status = wait("/api/update", lambda s: s["state"] != "checking")
        assert status["state"] == "available" and status["version"] == version, status
        assert status["current"] == "0.0.1"
        assert api("/api/update/defer", b"")["state"] == "deferred"
        check_labels(api)
        api("/api/update/check", b"")
        wait("/api/update", lambda s: s["state"] == "available")
        def begin_trial():
            assert api("/api/update", b"")["state"] == "working"
            state = wait("/api/update", lambda s: s["state"] in ("error", "restarting"))
            assert state["state"] == "restarting", state
            wait("/api/config", lambda cfg: cfg["confirm_open"] and cfg["version"] == version)
            assert not list(home.rglob("active"))

        # Withhold the UI's acknowledgement for one real startup window.
        # The launcher must return to the previous copy, then allow a retry.
        begin_trial()
        wait("/api/config", lambda cfg: cfg["version"] == "0.0.1" and cfg["notice"], timeout=155)
        assert not list(home.rglob("active"))
        check_labels(api)
        api("/api/update/check", b"")
        wait("/api/update", lambda s: s["state"] == "available")
        begin_trial()
        api("/api/update/opened", b"")
        check_labels(api)
        deadline = time.monotonic() + 10
        while not (active := next(home.rglob("active"), None)) and time.monotonic() < deadline:
            time.sleep(.1)
        assert active and (active.parent / active.read_text() / "version").read_text() == version
    with application(command, home, folder / "missing.json") as (api, wait):
        wait("/api/config", lambda cfg: cfg["version"] == version and not cfg["confirm_open"])
        wait("/api/update", lambda s: s["state"] == "unavailable")
        check_labels(api)
    print(f"PASS {target} rollback, signed installation, confirmation, original launcher and offline generation")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--target", required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="lg-smoke-") as work:
        test_install(args.out.resolve(), args.target, Path(work))
