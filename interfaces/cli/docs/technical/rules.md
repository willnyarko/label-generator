# Rules

- **Owner:** Will Nyarko
- **Date(s):**
  - Updated: 2026-12-22
- **Description:** The rules the label generator applies between reading an input and writing labels: identity, hierarchies, choices, containerization, what gets labelled, output files, guarantees and notices.

These are the rules the label generator applies between reading an input and writing labels. The files that implement them:

- `readers/detect.py` (notices)
- `readers/ead.py` (identity, hierarchies, notices)
- `readers/sheet.py` (identity, hierarchies)
- `repositories.py` (identity)
- `lrr/derive.py` (hierarchies, containerization, what gets labelled)
- `lrr/numbering.py` (containerization)
- `lrr/selection.py` (user choices)
- `lrr/box_kinds.py` (containerization)
- `pipeline.py` (user choices, what gets labelled, output files, notices)
- `projections/word.py` (output files)
- `projections/rows.py` (output files)
- `notices.py` (notices)
- `main.py` (identity, user choices)

## A. Identity

These EAD elements and spreadsheet fields identify the collection.

| Label field | From an EAD | From a bulk import spreadsheet |
| --- | --- | --- |
| Collection name | `<unittitle>` in the top-level `<did>` | Yale `collection_name` or a typed entry |
| Call number | `<unitid>` in the top-level `<did>` | Yale `call_number`, native `collection_id`, or a typed entry |
| Repository | `<repository>` in the top-level `<did>` | the supplied repository name or code, or the repository number in the resource URI (`/repositories/11/resources/12345`), matched against `config/repositories.json` |

The guided CLI asks only for absent fields. Command arguments can supply or correct values for a run. Note 303 identifies each unavailable collection identity field that prints. Note 304 applies when a generated box label uses the repository placeholder. One recognizable CSV header row is enough. Permanent field codes, current display labels, and legacy Yale headers are accepted for the columns used by labeling.

```mermaid
flowchart LR
    EAD([EAD]) -->|unittitle, unitid, repository| ID[Collection name<br/>Call number<br/>Repository]
    CSV([Spreadsheet]) -->|collection fields| ID
    CSV -->|repository code or resource URI| REPO[(repositories.json)] --> ID
    USER([User]) -->|types name and call number,<br/>picks a missing repository| ID
    ID --> LABELS[Every label]
```

### Spreadsheet titles

For label output, `Notes for <title>Workshop</title>` becomes “Notes for Workshop”. Yale Custom accepts either case for the tags and keeps literal ampersands. ArchivesSpace native expects lowercase tags and decodes XML escapes in marked fields. If any marked title is blank after decoding, or if the markup is malformed, nested or unsupported, the entire field stays visible as supplied. The spreadsheet stays unchanged.

## B. Hierarchies

Every folder has a place in the hierarchy of its collection. The program keeps the full chain of ancestors above each terminal component, outermost first, and each link holds the ancestor's title. EAD and ArchivesSpace allow nesting up to twelve levels, and the EAD reader follows components to that depth.

An ancestor at `@level="series"` in an EAD, or level type "series" in a spreadsheet, appears as `Series {N}. Title` when it has a `unitid`:

- A whole-number `unitid` becomes a Roman numeral: `Series III. Artwork`.
- Any other `unitid` prints as written, and a `unitid` that already begins with "Series" keeps a single "Series".
- A title that already opens with "Series" and a number, such as `Series 1: Correspondence`, appears as exported.

Every other ancestor, such as a subseries, shows its title only. A folder label prints the outermost ancestor as its series line, followed by the ancestors below it joined with " / ". A box label prints the first top-level ancestor among the folders it holds.

```mermaid
flowchart LR
    C[Collection] --> S[Series<br/>unitid 3] --> SS[Subseries] --> T[Terminal component]
    S -. prints as .-> L["Series III. Title"]
    L --> FL[Folder and box labels]
```

## C. User Choices

After collection identity is resolved, the review screen shows the choices for this file. Enter makes the displayed labels. The default is the whole collection with both label types, no folder details on boxes, regular folder layout, and automatic box stock. Source numbering takes precedence, with per-box numbering as the fallback.

The label settings cover label types, folder details on boxes, folder layout, and box stock. The scope settings cover the whole collection, box indicators, or numbered groups, and folder numbering when open. Aggregate choices are direct children with descendants, in source order. Direct terminal components in a mixed file have their own choice. Flat files omit aggregate selection. A selected folder brings its full box label.

After success the guided CLI offers Finish, Change settings for this file, and Choose another file. The argument-driven command reports outputs and exits. See [Repeatable runs](../end-user/running-the-cli-tool.md#repeatable-runs) for the corresponding arguments.

## D. Containerization

Containers describe the physical side of a collection: the boxes on the shelf and the folders inside them. The program builds one row per physical folder and one per box, and each label comes from those rows.

### Folder rows

```mermaid
flowchart LR
    T[Terminal component] --> D{Folder container?}
    D -->|yes: a value or a range| CD[Container-declared rows]
    D -->|no| EI[Extent-inferred rows]
    CD --> N[Folder numbering]
    EI --> N
    N --> ONE[One label per folder]
```

A terminal component whose containers include a folder is **container-declared**. Any other is **extent-inferred**.

| Origin | Rows produced |
| --- | --- |
| Container-declared, single value | One row with the folder value as written. A non-numeric value such as `1A-1C` stays as written. |
| Container-declared, range (`1-3`, `Folder 1 - Folder 3`) | One row per folder, titled `[1 of 3]`, `[2 of 3]`, `[3 of 3]`. A range that runs backwards stays one row. |
| Extent-inferred, extent in folders (`3 folders`) | One row per folder, titled `[i of N]`, numbered later. |
| Extent-inferred, any other extent or none | One row, numbered later. |

Only an extent whose unit is folders counts folders. A terminal component whose containers give no box number goes into the sentinel box `10001`, and Note 302 appears when the selected output prints that placeholder.

Each physical folder takes one label: rows that name the same folder in the same box collapse to the first in shelf order. Shelf order runs box then folder, in natural order: `2` before `10`, and `2` before `2A`.

| Folder row field | Source |
| --- | --- |
| `box` | the box container's number; otherwise the number of another container that is not a folder; `10001` when there is none |
| `folder` | the folder number the file gives, or the one the program assigns |
| `container_type` | the first container's type (`altrender` in EAD2002, `encodinganalog` in EAD3, the container profile or type in a spreadsheet) |
| `folder_title` | the component title, with `[i of N]` when one component spans several folders |
| `folder_dates` | the component's first date; `Date unavailable` when it has none |
| `ancestors` | the ancestor titles above, outermost first |

### Parent folder review

A parent description can name a box and folder while the descriptions beneath it supply the label rows. Note 305 compares each explicit parent assignment with the whole collection after numbering and deduplication. A match anywhere in the collection counts, including a number assigned by the generator. A placeholder box cannot satisfy a physical assignment.

The check accepts a single folder number with an optional letter suffix, preserving leading zeros. It follows EAD container links, or uses the only explicit box on the same description if there is no link. It skips ambiguous links, ranges, unnumbered folders and spreadsheet indicators explicitly typed as other containers. A box or top-level selection filters the findings. Label type and box text never hide or create a finding. The check leaves terminal selection, rows and numbering unchanged.

### Folder numbering

The program settles the numbering scheme in this order:

- **The file's own scheme.** Where the file gives folder numbers in two or more boxes, those numbers show the scheme. A number that appears in more than one box means numbering starts again in each box. One count with no repeats means it runs through the collection. That scheme applies, and no question comes up.
- **The user's choice.** Otherwise the user chooses per box or one count through the collection, as in C. User Choices.
- **The first folder.** With one count through the collection and no folder numbers in the file, the count begins at the number the user supplies (1 by default), letting a new accession continue an older collection's count.

When it assigns numbers:

- **Scope.** Per-box numbering starts again in each box. Numbering through the collection runs in box order.
- **After the file's numbers.** An unnumbered folder takes the next number after the highest one the file gives in its scope. Each folder in a scope thus has its own number.
- **Display prefix.** A value written as "Folder 3" reads as `3`.

### Box rows

```mermaid
flowchart LR
    T[Terminal components] --> B[Distinct boxes] --> BR[Box rows]
    FR[Folder rows in the box] -->|count or range| BR
    BR --> K{Container type}
    K --> F[Avery 5164: full]
    K --> H[Avery 5163 vertical: half Hollinger]
    K --> L[Avery 5163 horizontal: flat]
```

Box rows come from the boxes of terminal components, one row per distinct box in natural order, and the folder rows in each box then fill them in. Because they start from the components' boxes, a box-only run works from the boxes alone.

| Box row field | Source |
| --- | --- |
| `box` | the distinct box value |
| `folder_count` | In `count` mode, one count per box after deduplication. Empty for boxes without rows. |
| `first_folder` / `last_folder` | In `range` mode, the first and last assigned identifiers in shelf order. A single folder uses only the first field. |
| `container_type` | the first container type found for the box |
| `all_series` | the distinct top-level ancestors of the components in the box, in the order found; the label prints the first |

In `range` mode, a box label lists consecutive numbers together and preserves gaps and lettered identifiers, for example “Folders 1–3, 5, 5A”. The CSV keeps the two endpoints. Use the folder rows to check individual identifiers.

With folders left off box labels, the box rows leave `FOLDER_COUNT`, `FIRST_FOLDER` and `LAST_FOLDER` empty, so that a later mail merge cannot bring back what the run left off.

### Box label stock

Each box goes to a label stock by its container type, unless the user chooses one kind of box for the whole run. The kinds, their sheets, the container types and the height threshold are set in `config/box_kinds.toml`.

| Stock | Chosen for |
| --- | --- |
| Avery 5164 (`full`) | full Hollinger and Paige boxes, and any container type not listed below |
| Avery 5163, vertical (`half-hollinger`) | `archive half legal` and `archive half letter` |
| Avery 5163, horizontal (`flat`) | a container type beginning "flat box" whose height is above 2 inches, such as `flat box (14d 3h 18w)` |

Every sheet holds two labels across.

### Text placement

The Avery 5161 grid starts ½ inch from the top of a US Letter page. The writer places the text inside each one-inch row. Both columns use the same top inset, including when two different folders share a left-only row. The longer side determines the inset. Up to four estimated lines get 10.8 points, five get 7.2 and six or more get 1.5. The estimate counts explicit line breaks and allows 42 characters per line. Check unusually long labels in the output.

On Avery 5164 the writer moves the full text block down by up to 7.2 points using the space left after reserving the internal gaps and optional folder line. It keeps 10-point Arial and the existing 11.5-point line spacing. Avery 5163 retains its centered layout.

## E. What gets labelled

A terminal component is a `<c>` or `<cNN>` component of an EAD's `<dsc>`, or a component row of a spreadsheet, with no component beneath it: the leaf of a descriptive branch. Every terminal component produces labels, whatever its containers say. One with no box number goes into the sentinel box `10001`, and its folders come from a folder container, an extent in folders, or a single folder.

An EAD whose `<dsc>` holds no c components, or a spreadsheet with no component rows, leaves nothing to label, and the run stops with error 301. A run for box labels alone stops the same way if the selected material has no source-supplied box indicator. A source-supplied `10001` is a valid box.

```mermaid
flowchart LR
    DSC["dsc or component rows"] --> C[Components] --> LEAF[Terminal components] --> ROWS[Folder and box rows]
    DSC -. none .-> E301[Error 301]
```

## F. Output files

By default the generator writes Word label sheets and CSV rows beside the input. The command accepts an output directory. When possible, the guided picker copies a file chosen from Downloads into the program’s folder and writes the labels there. The run reports the destination.

| File | Written when |
| --- | --- |
| `<stem>_folder_labels.docx`, or `<stem>_left_labels.docx` for left labels only | the run makes folder labels |
| `<stem>_box_labels.docx`, `<stem>_box_labels_half_hollinger.docx`, `<stem>_box_labels_flat.docx` | the run makes box labels on that stock |
| `<stem>_folder_rows.csv`, `<stem>_box_rows.csv` | the run makes folder or box labels |

The stem joins the collection name, cut to 40 characters, and the call number, cut to 20, with an underscore. Accented letters lose their accents, and any character other than a letter, digit, `.`, `_` or `-` becomes `_`. A run for part of a collection adds the choice to the stem, such as `_boxes_12-15`.

```mermaid
flowchart LR
    ROWS[Folder and box rows] --> W[Word writer] --> D([.docx label sheets])
    ROWS --> R[CSV writer] --> C([.csv rows])
```

## G. Guarantees

- A label reads the same in every run: the program derives and numbers the whole collection first, and a choice of boxes or aggregates then keeps part of it.
- Every terminal component produces labels.
- The guided review and the unattended command start with the same defaults.
- A box-only run stops with Error 301 when the selection has no source-supplied box indicator.
- `--box-folders` controls the box line and box CSV. The default is `omit`. Choose `range` for identifiers or `count` for the total, independently of numbering. The legacy `show` argument retains the count and, for through-collection numbering, the span of leading numeric values when available.

## H. Notices

Notices tell the user what they need to know about a file. An **error** stops the run and writes nothing; a **note** appears after the labels are made, before printing. The rule for any new notice: **stop the run only when no useful label could come out, and otherwise add a note and go on.**

```mermaid
flowchart LR
    IN[Input file<br/>EAD or CSV] --> OPEN
    subgraph OPEN[1xx Opening the file]
        O[101 to 104]
    end
    OPEN --> READ
    subgraph READ[2xx Reading the file]
        R[201 to 203]
    end
    READ --> LABEL
    subgraph LABEL[3xx Making the labels]
        L[301 to 305]
    end
    LABEL --> OUT[Label files]
```

For more details about notices, refer to [notices.md](notices.md).
