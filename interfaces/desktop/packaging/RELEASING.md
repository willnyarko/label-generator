# Releasing Label Generator desktop

The desktop app uses [GitHub Releases](https://github.com/willnyarko/label-generator/releases). The CLI is distributed independently. Users of builds without a GitHub update channel need one manual installation of a release build. Keep the installed launcher in place for subsequent updates.

## Release identity

Sign production updates on the maintainer’s local machine. Use one persistent [Ed25519 key pair](https://cryptography.io/en/latest/hazmat/primitives/asymmetric/ed25519/) for all Label Generator desktop targets and versions.

- Keep the private key encrypted outside the project and release folders. Before first distribution, check that an encrypted recovery copy yields the same public key. The feed cannot replace a lost key. A change requires a coordinated migration or a new trusted manual installation.
- Give the builder only `LABEL_GENERATOR_UPDATE_PUBLIC_KEY`, the 32-byte public key as 64 lowercase hex characters. Each build embeds it to verify updates.
- Unlock the private key only for the local signing command below. Keep it out of GitHub, source files, arguments, shell history, logs and release assets. Never set a production signing secret in Actions.

The signature covers update metadata and the five ZIP hashes. The Windows first-install EXE is outside the manifest. Review the first download path, Windows code signing, macOS signing and notarization separately.

## Check a candidate

1. Keep the three-part version in `pyproject.toml`, `label_generator/__init__.py` and `label_generator_desktop/__init__.py` identical. Increase it for each stable release and review the public [release notes](release-notes.txt).
2. Manually run [Desktop release checks](https://github.com/willnyarko/label-generator/actions/workflows/release-desktop.yml) on GitHub.com for the reviewed revision. The workflow takes no release inputs. It generates a disposable key in memory, builds five test ZIPs and signs a test manifest. It has read-only repository access and cannot create a draft or publish.
3. Check that all five [platform jobs](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) pass, including the Windows launcher check. The `desktop-test-packages` artifact is for these jobs only. Never reuse it for distribution.

## Build the release files

Use the same reviewed source in `interfaces/desktop` with Python 3.12 and `uv` on PATH. Set `LABEL_GENERATOR_UPDATE_PUBLIC_KEY` to the production public key. Run the tests and [assemble](assemble.py) all five targets into a fresh output directory.

```sh
python -m pip install '.[dev]'
python -m pytest
python packaging/assemble.py --zip --out dist --update-public-key "$LABEL_GENERATOR_UPDATE_PUBLIC_KEY" \
  --target windows-x64 --target macos-arm64 --target macos-x64 \
  --target linux-x64 --target linux-arm64
```

Inspect each payload with `python packaging/verify.py --payload dist/staging-TARGET --target TARGET`, substituting the target name in both places. Add `--live` only on a matching host. Finish any platform signing that affects the bundles before finalizing the ZIPs.

On Windows, use the same source revision and place the exact final Windows ZIP in `interfaces/desktop/dist/`. From `interfaces/desktop`, build the first-install EXE and check its exit code.

```powershell
python -m pip install pyinstaller
python -m PyInstaller --onefile --windowed --name label-generator-desktop --add-data "dist/label-generator-windows-x64.zip;." packaging/windows_launcher.py
if ($LASTEXITCODE) { throw "Launcher build failed" }
$p = Start-Process -FilePath dist/label-generator-desktop.exe -ArgumentList '--version' -Wait -PassThru
if ($p.ExitCode) { throw "Launcher version check failed" }
```

## Sign and verify locally

On the local signing machine, put all five final ZIPs in the desktop project’s fresh `dist/` directory. Supply `LABEL_GENERATOR_SIGNING_KEY` only in the environment of the following process. The [signer](release_manifest.py) expects the decrypted 32-byte private seed as 64 hex characters. Use the intended version tag in place of the example below. This command creates no Git tag or release.

```sh
python packaging/release_manifest.py --out dist --tag v2.1.0
```

The signer checks each package’s version, target, channel and embedded key, signs the manifest, verifies the signature and writes `latest.json`. Keep the ZIPs unchanged. If a build changes, repeat signing and verification with a fresh candidate.

On each matching system, put the signed manifest and its corresponding final ZIP together. From `interfaces/desktop`, repeat this [installation test](verify_update.py) for each target, substituting its name.

```sh
python packaging/verify_update.py --out /path/to/candidate --target macos-arm64
```

Allow several minutes for the intentionally failed startup, rollback, retry and offline relaunch. The test runs in browser mode. Check the actual installed window, first-launch permissions, file saving and restart separately on each platform.

## Prepare and publish a release

After approval for the tag and draft, tag the exact tested revision with the matching `vX.Y.Z`. Create a draft manually in [GitHub Releases](https://github.com/willnyarko/label-generator/releases) for that tag. Use the reviewed notes and upload only the seven files below. Download them again and compare each file with the tested local original, including the EXE. Publish the verified stable release as **Latest** only after approval.

| Asset | Purpose |
| --- | --- |
| `latest.json` | Signed manifest used for discovery |
| `label-generator-windows-x64.zip` | Windows x64 desktop runtime |
| `label-generator-macos-arm64.zip` | Apple silicon Mac |
| `label-generator-macos-x64.zip` | Intel Mac |
| `label-generator-linux-x64.zip` | Linux x64 |
| `label-generator-linux-arm64.zip` | Linux ARM64 |
| `label-generator-desktop.exe` | Windows first installation, built from the Windows ZIP |

The app checks [the latest release asset](https://docs.github.com/en/repositories/releasing-projects-on-github/linking-to-releases) at `https://github.com/willnyarko/label-generator/releases/latest/download/latest.json`. Keep other releases without a desktop manifest out of **Latest**. Check that an anonymous client can read the published manifest. A client fetches just its matching ZIP from `releases/download/vX.Y.Z/` after the user asks to install. Retain published assets unchanged and issue corrections under a higher version.

Automatic checks run in the background. `--no-update-check` disables them for one launch. A local `--update-url` path is useful for testing. A release build still requires a valid signature for a local manifest. No collection material is part of a release or an update request.
