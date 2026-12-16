"""Full-size box labels keep their spacing with and without folder details."""

from label_generator.engine.models.lrr import BoxLRR, LrrBundle
from label_generator.projections.html import render_box_html
from label_generator.projections.options import RenderOptions
from label_generator.projections.word import render_box_docx


def test_standard_box_layout_and_optional_range():
    row = BoxLRR("Example Archives", "Example papers", "MS 12", "2", "3 folders",
                 "1", "3", all_series=["Series II. Photographs"])
    document = render_box_docx([row])
    table = document.tables[0]
    assert [col.width.twips for col in table.columns] == [5760, 270, 5760]
    assert [r.height.twips for r in table.rows] == [4800] * 3
    section = document.sections[0]
    assert (section.top_margin.twips, section.left_margin.twips) == (720, 225)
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
        for setting in (None, "show", "omit"):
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
            assert bool(rows[0]["FOLDER_COUNT"]) == (setting == "show")
            with ZipFile(next(out.glob("*_box_labels.docx"))) as doc:
                assert (b"2 folders" in doc.read("word/document.xml")) == (setting == "show")
