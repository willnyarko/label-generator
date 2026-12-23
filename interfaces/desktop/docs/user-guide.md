# Making labels with the desktop app

## Open the app

Install **Label Generator 2.1.0** manually once to receive future updates in the app. If you have an older copy, save your labels, close the app and keep that copy in a separate folder until the new one works.

Use the download your unit provides or go to [Label Generator releases](https://github.com/willnyarko/label-generator/releases). For **v2.1.0**, choose one file under **Assets**. Skip `latest.json` and the source code archives.

| Computer | Download | How to open it |
| --- | --- | --- |
| Windows x64 | `label-generator-desktop.exe` | Save the EXE in a folder you can keep and double-click it. |
| Mac with Apple silicon | `label-generator-macos-arm64.zip` | Extract the ZIP and open `Label Generator.app`. |
| Mac with Intel processor | `label-generator-macos-x64.zip` | Extract the ZIP and open `Label Generator.app`. |
| Linux x64 (x86_64) | `label-generator-linux-x64.zip` | Extract the ZIP and run `./label-generator` inside the `Label Generator` folder. |
| Linux ARM64 (aarch64) | `label-generator-linux-arm64.zip` | Extract the ZIP and run `./label-generator` inside the `Label Generator` folder. |

On Windows, look for an x64 processor under **Settings > System > About > System type**. On a Mac, open the Apple menu and choose [About This Mac](https://support.apple.com/en-us/116943). Look for **Chip** (Apple silicon) or **Processor** (Intel).

The Mac app requires macOS 11 or later. On Linux, run `uname -m` to match your processor to the table.

**Windows ZIPs.** The desktop EXE works on its own. If it came inside a staff ZIP, choose **Extract All** before opening the EXE. The updater uses `label-generator-windows-x64.zip`. If you received that ZIP on its own, extract it in full, keep the folder together and open `Label Generator.bat`.

**If a security warning appears or the app is blocked**, stop and contact IT. Windows may flag an unknown publisher. The Mac app is unnotarized. Report the file name, operating system and warning text without collection details. Leave security settings in place.

At the bottom of the window, look for **Label Generator 2.1.0** and **Check for updates**. Keep the app in place and use the same launcher or a shortcut to it. If the app opens in your browser, you can use the same controls there. Your collection files stay on your computer.

## Choose a file and check its contents

Drop an ArchivesSpace EAD2002 or EAD3 XML export into **Choose your file**, or click to select it. For a spreadsheet, save it as CSV in the ArchivesSpace-native or Yale-custom bulk import layout. One recognized header row is enough. If the first component of a reduced sheet is being treated as a heading, open **CSV reading options** and set the number of header rows.

Check the folder and box counts and the sample folder titles. Under **Collection and repository**, confirm the collection name, call number, and repository, then edit any value you want to change for this run. Click outside the field to apply an edit.

## Make a whole or partial run

1. Under **Which labels do you need?**, choose folder labels, box labels or both. **Folder text on box labels** defaults to **Leave it off**. Choose **Show folder numbers or ranges** for “Folders 1–8” or **Show the folder count** for “8 folders”. Either works with both numbering schemes. For boxes without folders, choose **Box labels only** and keep the default.
2. Under **What are the labels for?**, keep the whole collection or choose boxes or top-level groups. Partial selections preserve the full collection’s folder numbering.
3. Under **More options**, choose layout, box size, and file types as needed. The defaults make Word sheets and matching CSV rows. HTML proofs and Excel workbooks are also available.
4. Check **Preview**, then choose **Make labels**. Read any notes above the downloads. **Note 302 — Placeholder box number** means at least one selected label uses 10001 as a placeholder. Check the source before editing or skipping a label, since a real box can also be numbered 10001.
5. Choose **Download all** to save a ZIP, or save individual files. Extract the ZIP before opening the Word sheets. Save each run you want to keep before changing settings or closing the app.

**Note 305 — Check folders listed on parent descriptions** means the source gives a box and folder number on a description with material listed beneath it, but no folder row matches that location. Check the physical folders before printing. You decide whether a separate label is needed. The generator continues without adding labels or changing their numbers.

Folder labels use Avery 5161. Standard boxes use Avery 5164. Half Hollinger and tall flat boxes use Avery 5163, with different text orientations. Print a test page on plain US Letter paper at **Actual size (100%)** with **Fit to page** off. Hold it against the matching Avery sheet and compare both columns at the top and bottom. Check that long titles and their dates fit before you load label stock.

## Try a sample

Open the [example spreadsheet](../examples/example-yale.csv). The summary should show **Example papers**, call number **MS 12**, three folders, and two boxes. With the defaults, **Download all** gives two Word documents and two CSVs. To check a partial run, select **Chosen boxes** and enter **8**. The folder CSV should contain just **Sketches**, folder **12**.

The [EAD2002](../examples/example-ead2002.xml), [EAD3](../examples/example-ead3.xml), and [ArchivesSpace-native CSV](../examples/example-native.csv) examples describe the same three folders. The native CSV supplies the call number. You can enter the collection name and choose the repository in the window.

## Install an update

The desktop app checks GitHub when you open it. You can also choose **Check for updates** at the bottom of the window. The notice shows the current version, the new version and what changed.

1. To keep working, choose **Remind me later**.
2. Save your labels before choosing **Install and restart**. The app checks the download against the signed update information and restarts with an empty session.
3. Check the version at the bottom when the window reopens. If the update fails to start, the previous working version reopens. After an interruption, open your usual launcher or shortcut.

You can make labels offline. Desktop updates leave the guided command-line tool unchanged.
