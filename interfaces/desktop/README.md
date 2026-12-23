# Label Generator desktop app

[Choose your download and open the app](docs/user-guide.md#open-the-app). If you have an older copy, install 2.1.0 manually once. For later desktop releases, use [Check for updates](docs/user-guide.md#install-an-update).

1. Open Label Generator. Drop an EAD2002 or EAD3 finding aid, or an ArchivesSpace-native or Yale-custom bulk import CSV, into the window.
2. Check the collection name and call number. Choose folder labels, box labels, or both. Use the whole collection or select the boxes or series you need. A selection keeps the folder numbers from the full collection.
3. Review the label preview and choose **Make labels**. Read any notes before printing.
4. Choose **Download all** and extract the ZIP. The default download includes Word label sheets for printing and CSV rows for checking the label data.

See the [desktop user guide](docs/user-guide.md) for label stock, print settings and a worked example.

## Run from source

From this directory, with Python 3.12 and uv available, run the following command to open the app.

```sh
uv run --extra window label-generator-desktop
```

The window displays a service on this computer. To use the local browser view, run `uv run label-generator-desktop --browser`. To run the desktop tests, use `uv run --extra dev pytest -q tests`.

The `label_generator` package contains the label engine, file writers, and window content. The `label_generator_desktop` package starts the service and window, checks for updates, and reopens the last working version after a failed update.

## Package the app

From this directory, run `python3 packaging/assemble.py --target macos-arm64 --zip` for an Apple silicon build. Other targets are `macos-x64`, `windows-x64`, `linux-x64`, and `linux-arm64`. The assembler uses uv to bundle Python and the app dependencies. For example, check the Apple silicon package on an Apple silicon Mac with `python3 packaging/verify.py --payload dist/staging-macos-arm64 --target macos-arm64 --live`.

For GitHub Releases, follow the [desktop release guide](packaging/RELEASING.md). GitHub Actions rehearses updates with a disposable key. For production, build fresh ZIPs for all five targets with the public verification key, [sign the manifest locally](packaging/RELEASING.md#sign-and-verify-locally) and manually upload the tested files to a draft. An ordinary development ZIP has no public update channel.

Use the final Windows ZIP to [build and check the Windows launcher](packaging/RELEASING.md#build-the-release-files) with PyInstaller.

Distribute `dist/label-generator-desktop.exe` for first installation on Windows. The executable unpacks its embedded runtime into local app data and uses the update settings from that package. The signed manifest names the Windows runtime ZIP for subsequent updates.
