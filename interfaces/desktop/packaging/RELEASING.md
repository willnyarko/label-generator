# Releasing Label Generator desktop

The desktop app uses [GitHub Releases](https://github.com/willnyarko/label-generator/releases). The CLI is distributed independently. Users of builds without a GitHub update channel need one manual installation of a release build. Keep the installed launcher in place for subsequent updates.

## Release identity

Use a persistent Ed25519 key pair dedicated to this application. Generate it in a trusted key management environment using a standard [Ed25519 implementation](https://cryptography.io/en/latest/hazmat/primitives/asymmetric/ed25519/). Back up the key securely before distributing the first build. The feed cannot introduce a replacement key. Changing it requires a coordinated migration or a new manual installation.

In the GitHub.com repository, protect the `desktop-release` environment with review and release tag restrictions. Configure the following values for it. Leave the `desktop-test` environment free of production credentials.

| Setting | Value |
| --- | --- |
| Actions variable `LABEL_GENERATOR_UPDATE_PUBLIC_KEY` | Raw 32-byte public key as 64 lowercase hex characters. The assembler embeds it in each build. |
| Actions secret `LABEL_GENERATOR_SIGNING_KEY` | Matching 32-byte private seed as 64 hex characters. Only the manifest signing step reads this secret. |

Keep private keys out of the repository, build arguments, logs and release assets. Protect tags and review the workflow and build inputs before authorizing signing. The manifest signature authenticates subsequent updates. The first download still needs a trusted distribution path. Windows code signing and macOS signing and notarization are separate from this process.

## Check a candidate

1. Keep the three-part version in `pyproject.toml`, `label_generator/__init__.py` and `label_generator_desktop/__init__.py` identical. Increase it for each stable desktop release. Write brief, public release notes in [release-notes.txt](release-notes.txt).
2. In the public checkout, run **Desktop release checks** from `.github/workflows/release-desktop.yml` manually with **create_draft** off. The workflow generates a temporary test key. Discard those builds after testing.
3. The workflow tests the desktop code, assembles all five ZIPs and checks their contents and binary architectures. [release_manifest.py](release_manifest.py) checks each runtime record and signs the application name, version, notes, release URL, filenames and SHA-256 digests as one unit.
4. [verify_update.py](verify_update.py) runs against each target on its [GitHub-hosted runner](https://docs.github.com/en/actions/reference/runners/github-hosted-runners). It simulates an older installation in a temporary profile and uses a local signed manifest. It withholds confirmation on purpose, waits for rollback, then retries, confirms and reopens offline through the original launcher. Windows also builds the self-extracting launcher and runs its version command.
5. Check the actual installed window, first-launch permissions, file saving and restart on representative machines. The automated test exercises the local service in browser mode.

To repeat the installation test locally, put the signed `latest.json` and matching ZIP together in a temporary directory. From the desktop directory on the target computer, run the following command with Python 3.12. Allow several minutes for the intentional startup timeout.

```sh
python packaging/verify_update.py --out /path/to/candidate --target macos-arm64
```

For manual assembly, install `.[dev]` and have `uv` on PATH. Use [assemble.py](assemble.py) with `--zip --out dist --update-public-key "$LABEL_GENERATOR_UPDATE_PUBLIC_KEY"` and repeat `--target` for each target below. Use a fresh output directory. Inspect each payload with `python packaging/verify.py --payload dist/staging-TARGET --target TARGET`. Add `--live` only on a matching host. In a separate signing step with the private seed supplied through the environment, run `python packaging/release_manifest.py --out dist --tag v2.1.0` using the candidate's tag.

## Prepare and publish a release

For an approved version, run **Desktop release checks** on its existing `vX.Y.Z` tag with **create_draft** on. The tag must match the desktop version. Only a successful run on every target can create a draft. The workflow never publishes it.

Review the notes and exactly seven assets before publishing a stable desktop release as **Latest**.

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
