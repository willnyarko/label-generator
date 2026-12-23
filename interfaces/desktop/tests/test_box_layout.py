"""Word and HTML alignment within the folder and full-size box grids."""

from dataclasses import replace

from label_generator.engine.models.lrr import BoxLRR, FolderLRR, LrrBundle
from label_generator.projections.html import render_box_html, render_folder_html
from label_generator.projections.options import RenderOptions
from label_generator.projections.word import render_box_docx, render_folder_docx


def test_standard_box_layout_and_optional_range():
    row = BoxLRR("Example Archives", "Example papers", "MS 12", "2", "3 folders",
                 "1", "3", all_series=["Series II. Photographs"])
    document = render_box_docx([row])
    table = document.tables[0]
    assert [col.width.twips for col in table.columns] == [5760, 270, 5760]
    assert [r.height.twips for r in table.rows] == [4800] * 3
    section = document.sections[0]
    assert (section.top_margin.twips, section.left_margin.twips) == (720, 225)
    assert _top_margin(table.cell(0, 0)) == ["374"]
    lines = table.cell(0, 0).paragraphs
    assert [p.text for p in lines] == ["Example Archives", "Example papers", "MS 12",
                                      "Series II. Photographs", "Box 2"]
    assert all((p.runs[0].font.name, p.runs[0].font.size.pt) == ("Arial", 10) for p in lines)
    assert all(p.paragraph_format.line_spacing.pt == 11.5 for p in lines)
    assert [p.paragraph_format.space_after.pt for p in lines] == [34.5, 11.5, 11.5, 34.5, 0]
    shown = render_box_docx([row], box_folder_text="show").tables[0].cell(0, 0).paragraphs
    assert [p.text for p in shown[:-1]] == [p.text for p in lines]
    assert shown[-1].text == "Folders 1–3"
    bundle = LrrBundle(folders=[], boxes=[row])
    proof = render_box_html(bundle)
    assert 'class="repository" style="padding-top:18.7pt"' in proof
    assert "Folders 1–3" not in proof and "padding-top:34.5pt" in proof
    assert "Folders 1–3" in render_box_html(bundle, options=RenderOptions(box_folder_text="show"))


def test_no_series_keeps_the_box_distinct():
    row = BoxLRR("Example Archives", "Example papers", "MS 12", "1", None)
    lines = render_box_docx([row]).tables[0].cell(0, 0).paragraphs
    assert [p.text for p in lines[-2:]] == ["MS 12", "Box 1"]
    assert lines[-2].paragraph_format.space_after.pt == 46


def test_default_and_explicit_folder_text_match_cli_and_desktop(tmp_path):
    import csv
    from io import BytesIO, StringIO
    from pathlib import Path
    import subprocess
    import sys
    from zipfile import ZipFile

    from fastapi.testclient import TestClient
    from label_generator.service.app import create_app

    source = tmp_path / "example.csv"
    source.write_text("collection_name,call_number,repo_code,title,top_ind,child_ind\n"
                      "Papers,MS 12,BRBL,Letters,7,10\nPapers,MS 12,BRBL,Photos,7,11\n")
    cli = Path(__file__).resolve().parents[2] / "cli/code/main.py"
    with TestClient(create_app()) as client:
        page = client.get("/").text
        assert 'name="boxFolderText" value="omit" checked' in page
        token = client.post("/api/analyze", files={"file": (source.name, source.read_bytes())}).json()["token"]
        for setting in (None, "show", "omit", "range", "count"):
            out = tmp_path / (setting or "default")
            flags = ["--box-folders", setting] if setting else []
            subprocess.run([sys.executable, str(cli), "run", str(source), "--output-dir", str(out), *flags],
                           check=True)
            args = {"box_folder_text": setting} if setting else {}
            result = client.post("/api/generate", json={"token": token, **args})
            result.raise_for_status()
            files = {f["name"]: client.get(f["url"]).content for f in result.json()["files"]}
            assert len(files) == 4
            for name, data in files.items():
                if name.endswith(".csv"):
                    assert (out / name).read_bytes() == data
                elif name.endswith(".docx"):
                    with ZipFile(BytesIO(data)) as desktop, ZipFile(out / name) as command:
                        assert desktop.read("word/document.xml") == command.read("word/document.xml")
            rows = list(csv.DictReader(StringIO(next(b for n, b in files.items()
                                                   if n.endswith("_box_rows.csv")).decode("utf-8-sig"))))
            assert len(rows) == 1
            assert rows[0]["FOLDER_COUNT"] == ("2 folders" if setting in ("show", "count") else "")
            assert rows[0]["FIRST_FOLDER"] == ("10" if setting == "range" else "")
            assert rows[0]["LAST_FOLDER"] == ("11" if setting == "range" else "")
            with ZipFile(next(out.glob("*_box_labels.docx"))) as doc:
                xml = doc.read("word/document.xml").decode()
                assert ("2 folders" in xml) == (setting in ("show", "count"))
                assert ("Folders 10–11" in xml) == (setting == "range")


def test_box_text_survives_preview_and_all_formats_without_renumbering():
    import csv
    from io import BytesIO, StringIO
    from zipfile import ZipFile

    from fastapi.testclient import TestClient
    from lxml import html
    from openpyxl import load_workbook
    from label_generator.service.app import create_app

    with TestClient(create_app()) as client:
        controls = html.fromstring(client.get("/").text).xpath('//input[@name="boxFolderText"]')
        assert [c.get("value") for c in controls] == ["omit", "range", "count"]
        assert [c.value for c in controls if c.checked] == ["omit"]
        for last, old_text in [("1", "8 folders"), ("9", "Folders 1–8")]:
            csv_data = ("collection_name,call_number,repo_code,title,top_ind,child_ind\n"
                        "Papers,MS 12,BRBL,Letters,7,1-8\n"
                        f"Papers,MS 12,BRBL,Photos,8,{last}\n")
            token = client.post("/api/analyze", files={"file": ("example.csv", csv_data)}).json()["token"]
            baseline = None
            for mode, line in [("range", "Folders 1–8"), ("count", "8 folders"), ("show", old_text), ("omit", "")]:
                settings = dict(token=token, box_folder_text=mode, scope="boxes", choices="7")
                preview = client.get("/api/preview", params={**settings, "side": "box"})
                preview.raise_for_status()
                response = client.post("/api/generate", json={**settings, "formats": ["csv", "word", "html", "excel"]})
                response.raise_for_status()
                files = {f["name"]: client.get(f["url"]).content for f in response.json()["files"]}

                def data(suffix):
                    return next(b for name, b in files.items() if name.endswith(suffix))

                with ZipFile(BytesIO(data("_box_labels.docx"))) as doc:
                    sheet = doc.read("word/document.xml").decode()
                for view in (preview.text, data("_box_labels.html").decode(), sheet):
                    assert ("Folders 1–8" in view) == (line == "Folders 1–8")
                    assert ("8 folders" in view) == (line == "8 folders")
                row, = csv.DictReader(StringIO(data("_box_rows.csv").decode("utf-8-sig")))
                book = load_workbook(BytesIO(data("_box.xlsx")), read_only=True)
                headers, values = list(book.active.values)
                book.close()
                assert {k: v or "" for k, v in zip(headers, values)} == row
                with ZipFile(BytesIO(data("_folder_labels.docx"))) as doc:
                    folders = (data("_folder_rows.csv"), doc.read("word/document.xml"), data("_folder_labels.html"))
                if baseline is None:
                    baseline = folders
                assert folders == baseline
            assert client.get("/api/preview", params=dict(token=token, box_folder_text="invalid")).status_code == 422
            assert client.post("/api/generate", json=dict(token=token, box_folder_text="invalid")).status_code == 422


def _top_margin(cell):
    return cell._tc.xpath("./w:tcPr/w:tcMar/w:top/@w:w")


def test_paired_folder_insets_follow_the_busier_side_without_moving_the_grid():
    short = FolderLRR("Papers", "MS 12", "1", "3", None, ["Series I", "Letters"], "Title", "1934")
    five = replace(short, collection="Papers\ncontinued")
    six = replace(short, folder_title="One\nTwo\nThree\nFour")
    wrapped = replace(short, folder_title="Preliminary plans for the annual exhibition " * 5)
    batch = LrrBundle(folders=[short, five, six, wrapped] + [short] * 7)
    doc = render_folder_docx(batch)
    assert len(doc.tables) == 2
    assert (doc.sections[0].top_margin.twips, doc.sections[0].left_margin.twips) == (720, 225)
    for table in doc.tables:
        assert [c.width.twips for c in table.columns] == [5760, 270, 5760]
        assert [r.height.twips for r in table.rows] == [1440] * 10
    for i, top in enumerate(("216", "144", "30", "30")):
        left, gutter, right = doc.tables[0].rows[i].cells
        assert _top_margin(left) == _top_margin(right) == [top]
        assert _top_margin(gutter) == []
    assert _top_margin(doc.tables[1].cell(0, 2)) == ["216"]
    assert doc.tables[0].cell(2, 2).paragraphs[-1].text == "1934"
    assert doc.tables[0].cell(2, 2).paragraphs[-1].runs[0].font.size.pt == 10
    proof = render_folder_html(batch)
    assert proof.count("--folder-top:10.8pt") == 8
    assert proof.count("--folder-top:7.2pt") == 1
    assert proof.count("--folder-top:1.5pt") == 2
    assert "padding-top: var(--folder-top)" in proof


def test_left_only_insets_follow_the_two_printed_cells_even_on_a_partial_sheet():
    short = FolderLRR("Papers", "MS 12", "1", "3", None, ["Series I"], "Unprinted\n" * 6)
    long = replace(short, collection="Papers\ncontinued\nagain")
    batch = LrrBundle(folders=[short, long] + [short] * 19)
    first, last = render_folder_docx(batch, layout="left").tables
    assert _top_margin(first.cell(0, 0)) == _top_margin(first.cell(0, 2)) == ["30"]
    assert _top_margin(first.cell(1, 2)) == _top_margin(last.cell(0, 0)) == ["216"]
    assert last.cell(0, 2).text == ""
    proof = render_folder_html(batch, options=RenderOptions(folder_layout="left"))
    assert proof.count("--folder-top:1.5pt") == 1
    assert 'class="folder-left-row" style="height:1.0in;--folder-top:10.8pt"' in proof
