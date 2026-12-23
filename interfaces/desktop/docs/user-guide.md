# Making labels with the desktop app

## Open the app

Extract the package for your computer into a folder you can keep. On Windows, open **label-generator-desktop.exe**. In a staff package it is inside **desktop**. If you downloaded the standalone Windows runtime ZIP, extract it and open **Label Generator.bat** instead. On an Intel or Apple silicon Mac, open **Label Generator.app**. On Linux x64 or ARM64, run **label-generator** from the extracted **Label Generator** folder. Use the same launcher or a shortcut to it each time.

Your collection files are processed on your computer. If the native window cannot open, the app opens the same controls in your default browser.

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

Releases check GitHub in the background when you open the app. You can also choose **Check for updates** in the footer. The notice shows your version, the available version and what changed. Choose **Remind me later** to keep working until your next launch or manual check.

Save any labels you want to keep before choosing **Install and restart**. The app downloads and checks the right package for your computer. Your session closes during restart. Check the version in the footer when the app reopens.

Keep using the same launcher. If the new version cannot open, the last working version returns. After an interruption, reopen your usual shortcut. You can still make labels offline. Older copies without this update channel need a one-time manual replacement. The command-line tool updates separately.
