#!/usr/bin/env python3
"""bolum.json → ön/arka yüzlü Paydos soru kartları HTML (bölüm çok sayfaya bölünebilir)."""

from __future__ import annotations

import html
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MESLEKLER = ROOT / "program" / "meslekler"

# Kart başına üst sınır — taşarsa otomatik yeni sayfa
MAX_QUESTIONS_PER_CARD = 3
MAX_CHARS_PER_CARD = 340
LONG_QUESTION_CHARS = 100
MAX_RAPID_PER_CARD = 3

SUN_SVG = """<svg width="{size}" height="{size}" viewBox="0 0 100 100" aria-hidden="true">
  <defs><clipPath id="{cid}"><rect width="100" height="68"/></clipPath></defs>
  <g clip-path="url(#{cid})">
    <circle cx="50" cy="58" r="27" fill="{fill}"/>
    <g stroke="{fill}" stroke-width="{sw}" stroke-linecap="round">
      <line x1="50" y1="2" x2="50" y2="16"/>
      <line x1="14" y1="14" x2="23" y2="23"/>
      <line x1="86" y1="14" x2="77" y2="23"/>
      <line x1="2" y1="50" x2="14" y2="50"/>
      <line x1="98" y1="50" x2="86" y2="50"/>
    </g>
  </g>
  <line x1="6" y1="68" x2="94" y2="68" stroke="{fill}" stroke-width="{sw}" stroke-linecap="round"/>
</svg>"""


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def sun(cid: str, size: int, fill: str, sw: int = 7) -> str:
    return SUN_SVG.format(size=size, cid=cid, fill=fill, sw=sw)


def chunk_list(items: list, size: int) -> list[list]:
    return [items[i : i + size] for i in range(0, len(items), size)]


def split_questions(questions: list[str]) -> list[list[str]]:
    if not questions:
        return []

    chunks: list[list[str]] = []
    current: list[str] = []
    current_chars = 0

    for q in questions:
        q_len = len(q)
        long_q = q_len > LONG_QUESTION_CHARS

        overflow = False
        if current:
            if len(current) >= MAX_QUESTIONS_PER_CARD:
                overflow = True
            elif current_chars + q_len > MAX_CHARS_PER_CARD:
                overflow = True
            elif long_q and len(current) >= 2:
                overflow = True
            elif long_q and current_chars > 180:
                overflow = True

        if overflow:
            chunks.append(current)
            current = [q]
            current_chars = q_len
        else:
            current.append(q)
            current_chars += q_len

    if current:
        chunks.append(current)
    return chunks


def expand_bolumler(bolumler: list[dict]) -> list[dict]:
    """Her bölümü taşmayacak fiziksel kart sayfalarına böler."""
    pages: list[dict] = []
    card_index = 0

    for bolum in bolumler:
        base = {
            "section_id": bolum["id"],
            "baslik": bolum["baslik"],
            "sure": bolum.get("sure", ""),
            "ipucu": bolum.get("ipucu", ""),
            "ekIpucu": bolum.get("ekIpucu", ""),
            "tip": bolum.get("tip"),
        }

        if bolum.get("tip") == "rapid" and bolum.get("rapid"):
            chunks = chunk_list(bolum["rapid"], MAX_RAPID_PER_CARD)
        elif bolum.get("sorular"):
            chunks = split_questions(bolum["sorular"])
        else:
            chunks = [[]]

        total = len(chunks)
        q_offset = 0

        for part_idx, chunk in enumerate(chunks):
            card_index += 1
            part = part_idx + 1
            page = {
                **base,
                "card_index": card_index,
                "part": part,
                "parts": total,
                "is_continued": part > 1,
                "is_last_part": part == total,
                "show_tip": part == total,
                "show_sure": part == 1,
            }

            if bolum.get("tip") == "rapid":
                page["rapid"] = chunk
                page["q_start"] = 0
            else:
                page["sorular"] = chunk
                page["q_start"] = q_offset
                q_offset += len(chunk)

            pages.append(page)

    return pages


def title_for_page(page: dict) -> str:
    title = page["baslik"]
    if page["parts"] > 1:
        title += f" ({page['part']}/{page['parts']})"
    elif page["is_continued"]:
        title += " (devam)"
    return title


def rapid_lines(rapid: list[list[str]]) -> str:
    parts = []
    for pair in rapid:
        if len(pair) == 2:
            parts.append(
                f"{esc(pair[0])} mı,<span class=\"vs\">ya da</span>{esc(pair[1])} mu?"
            )
        else:
            parts.append(
                f"{esc(pair[0])} mı,<span class=\"vs\">ya da</span>{esc(pair[1])} mu,"
                f"<span class=\"vs\">ya da</span>{esc(pair[2])} mı?"
            )
    return "<br>\n      ".join(parts)


def card_classes(page: dict) -> str:
    classes = ["card"]
    n_q = len(page.get("sorular") or [])
    n_r = len(page.get("rapid") or [])
    if n_q >= 4 or n_r >= 4:
        classes.append("card-dense")
    elif n_q >= 3 or n_r >= 3:
        classes.append("card-medium")
    if page["is_continued"]:
        classes.append("card-continued")
    return " ".join(classes)


def render_front(page: dict, data: dict, uid: str) -> str:
    sid = page["section_id"]
    tag = f"Bölüm {data['bolumNo']}"
    title = title_for_page(page)
    num_label = f"{sid}" if page["parts"] == 1 else f"{sid}·{page['part']}"

    tip_html = ""
    if page["show_tip"]:
        tip = page.get("ipucu", "")
        if page.get("ekIpucu"):
            tip += f" Araya gir: “{page['ekIpucu']}”"
        if tip:
            tip_html = f'    <div class="tip"><b>İpucu —</b> {esc(tip)}</div>'

    sure_html = ""
    if page["show_sure"] and page.get("sure"):
        sure_html = f'        <div class="time-pill">{esc(page["sure"])}</div>\n'
    else:
        sure_html = '        <div class="time-pill time-pill-ghost">devam</div>\n'

    body = ""
    if page.get("tip") == "rapid" and page.get("rapid"):
        body = f'    <div class="rapid">\n      {rapid_lines(page["rapid"])}\n    </div>'
    else:
        qs = "".join(
            f'      <div class="q"><span class="qn">{page["q_start"] + i}</span>'
            f'<span class="qt">{esc(q)}</span></div>\n'
            for i, q in enumerate(page.get("sorular", []), 1)
        )
        body = f'    <div class="q-list">\n{qs}    </div>'

    return f"""  <div class="sheet-row">
    <div class="{card_classes(page)} card-front" data-card="{esc(num_label)}">
      <div class="card-num">{esc(num_label)}</div>
      <div class="card-top">
        <div class="lockup">PAYD<span class="sun">{sun(uid+'f', 20, '#b14a26', 8)}</span>S<span class="tagm">{esc(tag)}</span></div>
{sure_html}      </div>
      <div class="seg-name"><span class="seg-i">{esc(sid)}</span>{esc(title)}</div>
{body}
{tip_html}
    </div>
  </div>"""


def render_back(page: dict, data: dict, uid: str) -> str:
    sid = page["section_id"]
    num_label = f"{sid}" if page["parts"] == 1 else f"{sid}·{page['part']}"
    seg = title_for_page(page)

    return f"""  <div class="sheet-row">
    <div class="card card-back" data-card="{esc(num_label)}">
      <div class="card-num back-num">{esc(num_label)}</div>
      <div class="back-inner">
        <div class="back-wordmark">
          <span class="lt">PAYD</span>
          <span class="sun">{sun(uid+'b', 72, '#e08a2c')}</span>
          <span class="lt">S</span>
        </div>
        <div class="back-tag">Meslekler · Sohbet · Podcast</div>
        <div class="back-meta">
          <span class="back-bolum">Bölüm {data['bolumNo']} · Kart {page['card_index']}</span>
          <span class="back-meslek">{esc(data['meslek'])}</span>
          <span class="back-seg">{esc(seg)}</span>
        </div>
      </div>
    </div>
  </div>"""


def render_preview_pair(page: dict, data: dict, uid: str) -> str:
    label = page["section_id"]
    if page["parts"] > 1:
        label += f" ({page['part']}/{page['parts']})"

    front = render_front(page, data, uid).strip()
    front_card = front.replace("<div class=\"sheet-row\">\n    ", "", 1)
    if front_card.endswith("\n  </div>"):
        front_card = front_card[: -len("\n  </div>")]

    back = render_back(page, data, uid).strip()
    back_card = back.replace("<div class=\"sheet-row\">\n    ", "", 1)
    if back_card.endswith("\n  </div>"):
        back_card = back_card[: -len("\n  </div>")]

    return f"""  <div class="preview-pair no-print">
    <div class="pair-label">Kart {esc(label)} — arka / ön <span class="size-hint">(A5 · 210×148 mm)</span></div>
    <div class="pair-cards">
      <div class="card-wrap">{back_card}</div>
      <div class="card-wrap">{front_card}</div>
    </div>
  </div>"""


def build_html(data: dict, out: Path) -> None:
    title = f"Paydos — {data['meslek']} — Soru Kartları"
    bolumler = data.get("bolumler", [])
    pages = expand_bolumler(bolumler)
    n = len(pages)
    n_sections = len(bolumler)

    previews = "\n".join(render_preview_pair(p, data, f"c{p['card_index']:02d}") for p in pages)

    print_sheets: list[str] = []
    sheet_count = 0
    for i in range(0, n, 2):
        chunk = pages[i : i + 2]
        row_b = '<div class="sheet a4-sheet backs-sheet">\n'
        row_f = '<div class="sheet a4-sheet fronts-sheet">\n'
        for p in chunk:
            uid = f"p{p['card_index']:02d}"
            row_b += render_back(p, data, uid) + "\n"
            row_f += render_front(p, data, uid) + "\n"
        row_b += "</div>\n"
        row_f += "</div>\n"
        print_sheets.append(row_b)
        print_sheets.append(row_f)
        sheet_count += 2

    print_deck = "\n".join(print_sheets)
    sheet_pairs = math.ceil(n / 2)

    content = f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,600;9..144,900&family=Schibsted+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
  :root{{
    --ink:#241c12;
    --paper:#f4e8d2;
    --amber:#e08a2c;
    --terra:#b14a26;
    --sage:#5c6b4b;
    --line:#cbb98f;
    --dark:#241a0d;
    --dark-2:#1b150d;
    --card-w:210mm;
    --card-h:148mm;
    --preview-scale:0.5;
  }}
  @media (min-width:1100px){{:root{{--preview-scale:0.54;}}}}
  @media (max-width:720px){{:root{{--preview-scale:0.38;}}}}
  *{{box-sizing:border-box;margin:0;padding:0;}}
  html,body{{background:var(--dark-2);color:var(--ink);
    font-family:'Schibsted Grotesk',sans-serif;-webkit-font-smoothing:antialiased;}}
  .sun{{display:inline-block;line-height:0;}}
  .sun svg{{display:block;}}

  .stage{{max-width:1200px;margin:0 auto;padding:48px 24px 80px;}}
  .hero{{
    background:radial-gradient(120% 140% at 50% 0%, #3a2c19 0%, #221a0f 70%);
    border-radius:18px;padding:36px 28px;border:1px solid #4a3a22;margin-bottom:24px;
  }}
  .hero h1{{font-family:'Fraunces';font-weight:900;font-size:clamp(28px,4vw,40px);color:var(--paper);}}
  .hero p{{color:#c9b78f;font-size:14px;line-height:1.6;margin-top:10px;max-width:720px;}}
  .hero .meta{{margin-top:16px;font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--amber);}}

  .toolbar{{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:28px;}}
  .btn{{
    font-family:inherit;font-weight:700;font-size:13px;border:none;border-radius:999px;
    padding:12px 20px;cursor:pointer;letter-spacing:.02em;
  }}
  .btn-primary{{background:var(--amber);color:var(--dark);}}
  .btn-secondary{{background:#3a2c19;color:var(--paper);border:1px solid #4a3a22;}}
  .btn:hover{{filter:brightness(1.06);}}

  .guide{{
    background:#241a0d;border:1px solid #4a3a22;border-radius:14px;padding:18px 20px;
    margin-bottom:32px;color:#c9b78f;font-size:13.5px;line-height:1.65;
  }}
  .guide h2{{font-size:13px;letter-spacing:.2em;text-transform:uppercase;color:var(--amber);margin-bottom:10px;}}
  .guide ol{{margin-left:1.2em;}}
  .guide li{{margin:.35em 0;}}
  .guide b{{color:var(--paper);}}

  .preview-pair{{margin-bottom:36px;}}
  .pair-label{{color:#9b8a6c;font-size:11px;letter-spacing:.18em;text-transform:uppercase;font-weight:600;margin-bottom:12px;text-align:center;}}
  .pair-label .size-hint{{text-transform:none;letter-spacing:.04em;font-weight:500;color:#7a6b4f;}}
  .pair-cards{{
    display:flex;flex-wrap:wrap;justify-content:center;align-items:flex-start;gap:20px;
  }}
  /* Önizleme: gerçek kart ölçüsü, ekrana sığdırmak için ölçeklenir */
  .card-wrap{{
    width:calc(var(--card-w) * var(--preview-scale));
    height:calc(var(--card-h) * var(--preview-scale));
    flex:0 0 auto;overflow:hidden;position:relative;
  }}
  .card-wrap .card{{
    transform:scale(var(--preview-scale));
    transform-origin:top left;
  }}

  .card{{
    width:var(--card-w);height:var(--card-h);
    position:relative;overflow:hidden;
    display:flex;flex-direction:column;
    box-shadow:0 18px 40px rgba(0,0,0,.45);
    flex-shrink:0;
  }}

  .card-front{{
    background:var(--paper);color:var(--ink);
    padding:14mm 15mm 12mm;border:1px solid var(--line);
  }}
  .card-front::before{{content:"";position:absolute;left:0;right:0;bottom:0;height:46%;
    background:linear-gradient(180deg,transparent,rgba(224,138,44,.10));pointer-events:none;}}
  .card-num{{position:absolute;right:9mm;top:2mm;font-family:'Fraunces';
    font-weight:900;font-size:150px;line-height:1;color:rgba(177,74,38,.10);pointer-events:none;user-select:none;}}
  .card-top{{display:flex;align-items:center;justify-content:space-between;
    padding-bottom:6mm;border-bottom:1.5px solid var(--line);position:relative;z-index:2;flex-shrink:0;}}
  .lockup{{display:flex;align-items:center;gap:.06em;font-family:'Fraunces';font-weight:900;font-size:21px;color:var(--ink);}}
  .lockup .tagm{{font-family:'Schibsted Grotesk';font-weight:600;font-size:9px;
    letter-spacing:.26em;color:var(--terra);margin-left:10px;border-left:1.5px solid var(--line);
    padding-left:10px;text-transform:uppercase;}}
  .time-pill{{font-family:'Schibsted Grotesk';font-weight:700;font-size:12px;color:#fff;background:var(--sage);
    border-radius:999px;padding:6px 14px;letter-spacing:.03em;flex-shrink:0;}}
  .time-pill-ghost{{background:transparent;color:#8a7a5c;border:1px dashed var(--line);font-size:11px;}}
  .seg-name{{
    font-family:'Fraunces';font-weight:600;font-size:28px;
    margin:7mm 0 5mm;color:var(--terra);position:relative;z-index:2;flex-shrink:0;
    letter-spacing:-.01em;line-height:1.15;
  }}
  .card-continued .seg-name{{font-size:24px;}}
  .seg-name .seg-i{{color:var(--ink);font-weight:900;margin-right:.35em;}}
  .q-list{{
    position:relative;z-index:2;display:flex;flex-direction:column;gap:3.2mm;
    flex:1;min-height:0;overflow:hidden;
  }}
  .q{{display:flex;gap:11px;align-items:flex-start;}}
  .q .qn{{flex:none;width:23px;height:23px;border-radius:50%;background:var(--amber);
    color:#241a0d;font-family:'Fraunces';font-weight:900;font-size:13px;
    display:flex;align-items:center;justify-content:center;margin-top:1px;}}
  .q .qt{{font-size:16.5px;line-height:1.4;font-weight:500;}}
  .card-medium .q .qt{{font-size:15.5px;line-height:1.38;}}
  .card-dense .q .qt{{font-size:14.5px;line-height:1.35;}}
  .card-dense .q-list{{gap:2.6mm;}}
  .rapid{{position:relative;z-index:2;font-size:18px;line-height:1.9;font-weight:600;flex:1;min-height:0;overflow:hidden;}}
  .card-medium .rapid{{font-size:17px;}}
  .card-dense .rapid{{font-size:16px;line-height:1.8;}}
  .rapid .vs{{color:var(--terra);font-weight:700;margin:0 .35em;}}
  .tip{{
    margin-top:auto;position:relative;z-index:2;font-size:12.5px;line-height:1.45;
    color:#6b5c3c;font-style:italic;border-top:1.5px dashed var(--line);padding-top:4mm;flex-shrink:0;
  }}
  .tip b{{font-style:normal;color:var(--terra);font-weight:700;}}

  .card-back{{
    background:radial-gradient(120% 120% at 50% 0%, #3a2c19 0%, var(--dark) 65%);
    border:1px solid #4a3a22;color:var(--paper);
  }}
  .card-back::after{{content:"";position:absolute;inset:0;
    background:repeating-linear-gradient(0deg,transparent 0 3px,rgba(0,0,0,.06) 3px 4px);
    pointer-events:none;}}
  .back-num{{color:rgba(224,138,44,.12);}}
  .back-inner{{
    position:relative;z-index:2;flex:1;display:flex;flex-direction:column;
    align-items:center;justify-content:center;text-align:center;padding:12mm;
  }}
  .back-wordmark{{
    display:flex;align-items:center;justify-content:center;gap:.02em;
    font-family:'Fraunces';font-weight:900;font-size:52px;line-height:1;color:var(--paper);
  }}
  .back-tag{{
    margin-top:18px;font-weight:500;letter-spacing:.42em;text-transform:uppercase;
    font-size:11px;color:var(--amber);padding-left:.42em;
  }}
  .back-meta{{
    margin-top:auto;padding-top:12mm;display:flex;flex-direction:column;gap:6px;
    font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#9b8a6c;
  }}
  .back-meslek{{color:var(--paper);font-weight:600;font-size:13px;letter-spacing:.04em;text-transform:none;}}
  .back-seg{{color:#c9b78f;font-size:11px;text-transform:none;font-style:italic;max-width:90%;}}

  .print-zone{{display:none;}}
  .deck-print{{display:block;}}
  .sheet{{width:210mm;margin:0 auto;}}
  .sheet-row{{
    width:var(--card-w);height:var(--card-h);
    overflow:hidden;page-break-inside:avoid;
  }}
  .sheet-row .card{{
    width:var(--card-w);height:var(--card-h);
    box-shadow:none;border-radius:0;transform:none;
  }}
  .sheet-row + .sheet-row .card-front{{border-top:1px dashed #d8c79d;}}

  @media print{{
    @page{{size:A4 portrait;margin:0;}}
    html,body{{background:#fff;}}
    .stage,.preview-pair,.no-print{{display:none !important;}}
    .print-zone{{display:block !important;}}
    .card-wrap{{width:auto;height:auto;overflow:visible;}}
    .card-wrap .card{{transform:none;}}
    .sheet{{page-break-after:always;}}
    .sheet:last-child{{page-break-after:auto;}}
    .card{{box-shadow:none;}}
    body.print-fronts-only .backs-sheet{{display:none !important;}}
    body.print-backs-only .fronts-sheet{{display:none !important;}}
  }}
</style>
</head>
<body>

<div class="stage no-print">
  <div class="hero">
    <h1>{esc(data['meslek'])}</h1>
    <p>Paydos #{data['bolumNo']} — {n_sections} bölüm, <b>{n} kart</b> (A5 yatay · 210×148 mm). Önizleme ekrana sığsın diye küçültülür; <b>baskı/PDF gerçek kart boyutundadır</b>.</p>
    <div class="meta">{esc(data.get('videoBaslik', ''))}</div>
  </div>

  <div class="toolbar">
    <button class="btn btn-primary" onclick="printMode('all')">Çift taraflı baskı (arka + ön)</button>
    <button class="btn btn-secondary" onclick="printMode('backs')">Sadece arka yüz</button>
    <button class="btn btn-secondary" onclick="printMode('fronts')">Sadece ön yüz</button>
  </div>

  <div class="guide">
    <h2>Matbaaya / yazıcıya gönderirken</h2>
    <ol>
      <li>Bu <b>tek HTML dosyasını</b> paylaş — internet gerekir (Google Fonts).</li>
      <li><b>{n} kart</b> = {sheet_pairs} A4 sayfa çifti (arka/ön dönüşümlü). <b>Uzun kenardan çevir</b>, kenar boşluğu <b>Yok</b>, arka plan <b>Açık</b>.</li>
      <li>Her A4&apos;te <b>2 kart</b> (üst + alt, her biri 210×148 mm); yatay ortadan kes.</li>
      <li>Bir bölüm birden fazla karttaysa başlıkta <b>(1/2)</b> yazar — sırayla kullan.</li>
    </ol>
  </div>

{previews}
</div>

<div class="print-zone">
{print_deck}
</div>

<script>
function printMode(mode) {{
  document.body.classList.remove('print-backs-only','print-fronts-only');
  if (mode === 'backs') document.body.classList.add('print-backs-only');
  if (mode === 'fronts') document.body.classList.add('print-fronts-only');
  window.print();
}}
</script>
</body>
</html>
"""
    out.write_text(content, encoding="utf-8")


def update_registry(slug: str, data: dict) -> None:
    reg_path = MESLEKLER / "meslekler.json"
    reg = {"meslekler": []}
    if reg_path.exists():
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
    entry = {
        "slug": slug,
        "meslek": data["meslek"],
        "bolumNo": data["bolumNo"],
        "kartlar": f"{slug}/kartlar.html",
    }
    meslekler = [m for m in reg.get("meslekler", []) if m.get("slug") != slug]
    meslekler.append(entry)
    meslekler.sort(key=lambda m: m.get("bolumNo", 99))
    reg["meslekler"] = meslekler
    reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_index() -> None:
    reg_path = MESLEKLER / "meslekler.json"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    links = []
    for m in reg.get("meslekler", []):
        href = f"meslekler/{m['kartlar']}"
        links.append(
            f'    <a class="meslek-card" href="{esc(href)}">'
            f'<span class="num">#{m["bolumNo"]}</span>'
            f'<span class="name">{esc(m["meslek"])}</span>'
            f'<span class="go">Kartları aç →</span></a>'
        )
    items = "\n".join(links) if links else '    <p class="empty">Henüz meslek yok.</p>'

    index_html = f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Paydos — Program & Kartlar</title>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:wght@900&family=Schibsted+Grotesk:wght@500;600;700&display=swap" rel="stylesheet">
<style>
  :root{{--paper:#f4e8d2;--amber:#e08a2c;--dark:#1b150d;}}
  *{{box-sizing:border-box;margin:0;padding:0;}}
  body{{font-family:'Schibsted Grotesk',sans-serif;background:var(--dark);color:var(--paper);min-height:100vh;padding:48px 24px;}}
  h1{{font-family:'Fraunces';font-size:2.2rem;margin-bottom:8px;}}
  .sub{{color:#9b8a6c;margin-bottom:36px;font-size:14px;line-height:1.5;max-width:520px;}}
  .grid{{display:grid;gap:14px;max-width:560px;}}
  .meslek-card{{
    display:grid;grid-template-columns:auto 1fr auto;gap:12px;align-items:center;
    padding:18px 20px;background:#241a0d;border:1px solid #4a3a22;border-radius:14px;
    text-decoration:none;color:inherit;transition:border-color .15s,transform .12s;
  }}
  .meslek-card:hover{{border-color:var(--amber);transform:translateY(-1px);}}
  .num{{font-weight:700;color:var(--amber);font-size:13px;}}
  .name{{font-weight:600;}}
  .go{{font-size:12px;color:#9b8a6c;}}
  .empty{{color:#9b8a6c;}}
</style>
</head>
<body>
  <h1>Paydos Program</h1>
  <p class="sub">Tüm meslekler tek yerde. Kartları önizle ve baskıya gönder; soruları <code>meslekler/&lt;slug&gt;/bolum.json</code> dosyasından güncelle.</p>
  <div class="grid">
{items}
  </div>
</body>
</html>
"""
    (ROOT / "program" / "index.html").write_text(index_html, encoding="utf-8")


def build_all(slug: str) -> None:
    base = MESLEKLER / slug
    json_path = base / "bolum.json"
    if not json_path.exists():
        print(f"Bulunamadı: {json_path}", file=sys.stderr)
        sys.exit(1)
    data = json.loads(json_path.read_text(encoding="utf-8"))
    out = base / "kartlar.html"
    pages = expand_bolumler(data.get("bolumler", []))
    build_html(data, out)
    update_registry(slug, data)
    build_index()
    print(f"  ✓ {out.relative_to(ROOT)} ({len(pages)} kart)")
    print(f"  ✓ program/index.html")


if __name__ == "__main__":
    slug = sys.argv[1] if len(sys.argv) > 1 else "bilgisayar-muhendisligi"
    print(f"Kart HTML üretiliyor: {slug}\n")
    build_all(slug)
