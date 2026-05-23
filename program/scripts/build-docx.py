#!/usr/bin/env python3
"""Paydos bölüm JSON'undan bölüm bölüm DOCX üretir."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor

ROOT = Path(__file__).resolve().parents[2]
MESLEKLER = ROOT / "program" / "meslekler"


def add_heading(doc: Document, text: str, level: int = 1) -> None:
    p = doc.add_heading(text, level=level)
    for run in p.runs:
        run.font.color.rgb = RGBColor(0x24, 0x1C, 0x12)


def add_meta_line(doc: Document, label: str, value: str) -> None:
    p = doc.add_paragraph()
    r_label = p.add_run(f"{label}: ")
    r_label.bold = True
    p.add_run(value)


def build_cekim_kagidi(data: dict, out: Path) -> None:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    add_heading(doc, "PAYDOS — Çekim Kâğıdı", 0)
    doc.add_paragraph()
    add_meta_line(doc, "Bölüm", f"#{data['bolumNo']} — {data['meslek']}")
    add_meta_line(doc, "Konuk", data.get("konuk", ""))
    add_meta_line(doc, "Format", data.get("format", ""))
    add_meta_line(doc, "Hedef süre", data.get("hedefSure", ""))
    doc.add_paragraph()

    add_heading(doc, "Video başlığı", 2)
    doc.add_paragraph(data.get("videoBaslik", ""))
    add_heading(doc, "Yedek başlıklar", 2)
    for t in data.get("yedekBasliklar", []):
        doc.add_paragraph(t, style="List Bullet")

    add_heading(doc, "Bölüm akışı", 2)
    doc.add_paragraph(data.get("akis", ""))
    doc.add_paragraph()

    add_heading(doc, "Bölümler", 2)
    for b in data.get("bolumler", []):
        p = doc.add_paragraph(style="List Number")
        p.add_run(f"{b['id']} · {b['baslik']} ").bold = True
        p.add_run(f"({b.get('sure', '')})")

    doc.add_paragraph()
    p = doc.add_paragraph("İyi çekimler — Paydos #" + str(data["bolumNo"]))
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.save(out)


def build_bolum_doc(bolum: dict, data: dict, out: Path) -> None:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    title = f"{bolum['id']} · {bolum['baslik']}"
    add_heading(doc, title, 1)
    sub = doc.add_paragraph()
    sub.add_run(f"Paydos #{data['bolumNo']}").italic = True
    sub.add_run(f"  ·  {data['meslek']}  ·  {bolum.get('sure', '')}")

    doc.add_paragraph()
    add_heading(doc, "Sorular", 2)

    if bolum.get("tip") == "rapid" and bolum.get("rapid"):
        for a, b, *rest in [(*pair, "") for pair in bolum["rapid"]]:
            third = rest[0] if rest else None
            line = f"{a} mı, ya da {b} mu?"
            if third:
                line = f"{a} mı, ya da {b} mu, ya da {third} mı?"
            doc.add_paragraph(line, style="List Bullet")
    else:
        for i, q in enumerate(bolum.get("sorular", []), 1):
            p = doc.add_paragraph(style="List Number")
            p.add_run(q)

    if bolum.get("ipucu"):
        doc.add_paragraph()
        add_heading(doc, "İpucu", 2)
        doc.add_paragraph(bolum["ipucu"])
    if bolum.get("ekIpucu"):
        p = doc.add_paragraph()
        r = p.add_run("Takip: ")
        r.bold = True
        p.add_run(bolum["ekIpucu"])

    doc.save(out)


def build_all(slug: str) -> None:
    base = MESLEKLER / slug
    json_path = base / "bolum.json"
    if not json_path.exists():
        print(f"Bulunamadı: {json_path}", file=sys.stderr)
        sys.exit(1)

    data = json.loads(json_path.read_text(encoding="utf-8"))
    docx_dir = base / "docx"
    docx_dir.mkdir(exist_ok=True)

    cekim = docx_dir / "00-cekim-kagidi.docx"
    build_cekim_kagidi(data, cekim)
    print(f"  ✓ {cekim.relative_to(ROOT)}")

    for bolum in data.get("bolumler", []):
        fname = bolum.get("dosya", bolum["id"]) + ".docx"
        out = docx_dir / fname
        build_bolum_doc(bolum, data, out)
        print(f"  ✓ {out.relative_to(ROOT)}")

    # Tek dosyada tüm bölümler
    full = docx_dir / "TUMU-cekim-ve-sorular.docx"
    doc = Document()
    build_cekim_kagidi(data, docx_dir / "_tmp.docx")
    # Reuse: merge by appending sections
    master = Document()
    master.styles["Normal"].font.name = "Calibri"
    master.styles["Normal"].font.size = Pt(11)
    add_heading(master, "PAYDOS — Tam Çekim Paketi", 0)
    add_meta_line(master, "Meslek", data["meslek"])
    add_meta_line(master, "Bölüm", f"#{data['bolumNo']}")
    master.add_page_break()

    for bolum in data.get("bolumler", []):
        add_heading(master, f"{bolum['id']} · {bolum['baslik']}", 1)
        master.add_paragraph(bolum.get("sure", ""))
        master.add_paragraph()
        if bolum.get("tip") == "rapid" and bolum.get("rapid"):
            for pair in bolum["rapid"]:
                if len(pair) == 2:
                    master.add_paragraph(f"{pair[0]} mı, ya da {pair[1]} mu?", style="List Bullet")
                else:
                    master.add_paragraph(
                        f"{pair[0]} mı, ya da {pair[1]} mu, ya da {pair[2]} mı?",
                        style="List Bullet",
                    )
        else:
            for i, q in enumerate(bolum.get("sorular", []), 1):
                master.add_paragraph(f"{i}. {q}")
        if bolum.get("ipucu"):
            p = master.add_paragraph()
            p.add_run("İpucu: ").bold = True
            p.add_run(bolum["ipucu"])
        master.add_paragraph()
        master.add_page_break()

    master.save(full)
    (docx_dir / "_tmp.docx").unlink(missing_ok=True)
    print(f"  ✓ {full.relative_to(ROOT)}")
    print(f"\nTamam: {docx_dir}")


if __name__ == "__main__":
    slug = sys.argv[1] if len(sys.argv) > 1 else "bilgisayar-muhendisligi"
    print(f"DOCX üretiliyor: {slug}\n")
    build_all(slug)
