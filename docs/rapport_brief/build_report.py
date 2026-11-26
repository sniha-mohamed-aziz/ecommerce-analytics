"""Génère un rapport PDF bref avec captures réelles du projet.

Captures produites :
  - résultats de requêtes MongoDB et Elasticsearch exécutés sur la stack active ;
  - schéma de modélisation MongoDB et architecture (extraits du PPTX validé) ;
  - captures existantes du dashboard, de Docker et de la synchronisation.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import textwrap
import urllib.request
from pathlib import Path

import pymupdf
from PIL import Image as PILImage, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image as RLImage,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
CAP = OUT / "captures"
PRES = ROOT / "docs" / "presentation"
SHOTS = PRES / "screenshots"

PDF_PATH = OUT / "Rapport_Bref_NoSQL_Ecommerce_Analytics.pdf"
PPT_PDF = PRES / "NoSQL_Ecommerce_Analytics_Presentation.pdf"

FONT_SANS = r"C:\Windows\Fonts\arial.ttf"
FONT_SANS_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
FONT_MONO = r"C:\Windows\Fonts\consola.ttf"

NAVY = colors.HexColor("#051224")
NAVY2 = colors.HexColor("#0A1D36")
CYAN = colors.HexColor("#00D9E8")
CYAN_DARK = colors.HexColor("#008FA8")
INK = colors.HexColor("#0B1B2B")
MUTED = colors.HexColor("#5B7086")
LIGHT = colors.HexColor("#ECF4FC")
GREEN = colors.HexColor("#1E7A5A")

OUT.mkdir(parents=True, exist_ok=True)
CAP.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Captures réelles
# ---------------------------------------------------------------------------


def wrap(text: str, width: int) -> list[str]:
    result = []
    for line in str(text).splitlines() or [""]:
        result.extend(textwrap.wrap(line, width=width, break_long_words=True,
                                     break_on_hyphens=False) or [""])
    return result


def clip_lines(text: str, limit: int = 9) -> str:
    lines = str(text).splitlines()
    if len(lines) <= limit:
        return str(text)
    return "\n".join(lines[:limit]) + "\n... (extrait tronqué pour la lisibilité)"


def render_terminal_capture(path: Path, title: str, sections: list[dict[str, str]]) -> None:
    """Capture de terminal en noir et blanc : fond noir, texte blanc, requêtes en gris clair."""
    font = ImageFont.truetype(FONT_MONO, 13)
    font_title = ImageFont.truetype(FONT_SANS_BOLD, 17)
    label_font = ImageFont.truetype(FONT_MONO, 14)
    width = 1600
    line_h = 18
    lines: list[tuple[str, str]] = []
    for sec in sections:
        lines.append(("label", sec["label"]))
        for line in wrap(sec["query"], 150):
            lines.append(("query", "  " + line))
        for line in wrap(sec["output"], 150):
            lines.append(("out", "    " + line))
        lines.append(("sep", ""))
    height = min(1150, 74 + len(lines) * line_h)
    im = PILImage.new("RGB", (width, height), (0, 0, 0))
    draw = ImageDraw.Draw(im)
    draw.rectangle((0, 0, width, 50), fill=(20, 20, 20))
    draw.line((0, 50, width, 50), fill=(90, 90, 90), width=2)
    draw.text((28, 15), title, font=font_title, fill=(255, 255, 255))
    palette = {
        "label": (255, 255, 255),
        "query": (190, 190, 190),
        "out": (255, 255, 255),
    }
    y = 64
    for kind, txt in lines:
        if kind == "sep":
            draw.line((28, y + 7, width - 28, y + 7), fill=(65, 65, 65), width=1)
        else:
            draw.text((28, y), txt, font=label_font if kind == "label" else font,
                      fill=palette[kind])
        y += line_h
    im.save(path)


def mongo_query_sections(group: str) -> list[dict[str, str]]:
    """Exécute les 10 requêtes du fichier .js et associe chaque requête à sa sortie réelle."""
    source = ROOT / "queries" / f"mongodb_{group}_queries.js"
    script = source.read_text(encoding="utf-8")

    queries: dict[int, dict[str, str]] = {}
    current = None
    collecting = False
    for line in script.splitlines():
        found = re.match(r'^print\("(\d+)\.\s*(.*)"\);\s*$', line)
        if found:
            current = int(found.group(1))
            queries[current] = {"title": found.group(2), "query": ""}
            collecting = False
            continue
        if current is None:
            continue
        if "printjson(" in line:
            collecting = True
            queries[current]["query"] = line.strip().split("printjson(", 1)[1]
            continue
        if collecting:
            queries[current]["query"] += " " + line.strip()

    proc = subprocess.run(
        ["docker", "compose", "exec", "-T", "mongodb", "mongosh", "--quiet",
         "-u", "admin", "-p", "admin", "--authenticationDatabase", "admin",
         "--eval", script],
        capture_output=True, text=True, timeout=300,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"mongosh a échoué : {proc.stderr[-500:]}")

    outputs: dict[int, list[str]] = {}
    current = None
    for line in proc.stdout.splitlines():
        found = re.match(r"^(\d+)\.\s+(.*)$", line)
        if found:
            current = int(found.group(1))
            outputs[current] = []
        elif current is not None:
            outputs[current].append(line)

    sections = [
        {
            "label": f"{number}. {queries[number]['title']}",
            "query": " ".join(queries[number]["query"].split()).rstrip(";"),
            "output": clip_lines("\n".join(outputs.get(number, [])), 4),
        }
        for number in sorted(queries)
    ]
    missing = [s["label"] for s in sections if not s["query"] or not s["output"]]
    if missing:
        raise RuntimeError(f"Résultats manquants pour {group} : {missing}")
    return sections


def es_json(body: dict) -> dict:
    req = urllib.request.Request(
        "http://localhost:9200/ecommerce_orders/_search",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def trim(obj: object, max_items: int = 3) -> object:
    """Réduit les tableaux pour garder une capture lisible, sans modifier les données."""
    if isinstance(obj, dict):
        return {key: trim(value, max_items) for key, value in obj.items()}
    if isinstance(obj, list):
        return [trim(item, max_items) for item in obj[:max_items]]
    return obj


def es_query_sections(group: str) -> list[dict[str, str]]:
    """Exécute les 10 requêtes JSON du fichier et résume leur résultat réel."""
    source = ROOT / "queries" / f"elasticsearch_{group}_queries.json"
    items = json.loads(source.read_text(encoding="utf-8"))
    sections = []
    for item in items:
        result = es_json(item["body"])
        if result.get("aggregations"):
            summary = trim(result["aggregations"])
        else:
            summary = {
                "total": result["hits"]["total"]["value"],
                "hits": [hit["_source"] for hit in result["hits"]["hits"][:2]],
            }
        sections.append({
            "label": item["name"],
            "query": json.dumps(item["body"], separators=(",", ":")),
            "output": clip_lines(json.dumps(summary, separators=(",", ":"),
                                            ensure_ascii=False), 3),
        })
    if any(not s["query"] or not s["output"] for s in sections):
        raise RuntimeError(f"Résultats manquants pour Elasticsearch {group}")
    return sections


def build_query_captures() -> None:
    groups = [
        ("mongo_simples", "MONGODB — 10 REQUÊTES SIMPLES", mongo_query_sections("simple")),
        ("mongo_complexes", "MONGODB — 10 REQUÊTES COMPLEXES", mongo_query_sections("advanced")),
        ("elastic_simples", "ELASTICSEARCH — 10 REQUÊTES SIMPLES", es_query_sections("simple")),
        ("elastic_complexes", "ELASTICSEARCH — 10 REQUÊTES COMPLEXES", es_query_sections("advanced")),
    ]
    for prefix, title, sections in groups:
        assert len(sections) == 10, (prefix, len(sections))
        for part in (1, 2):
            part_sections = sections[(part - 1) * 5:part * 5]
            render_terminal_capture(
                CAP / f"{prefix}_{part}.png",
                f"{title} — PARTIE {part}/2",
                part_sections,
            )
    for old in ("requetes_mongo.png", "requetes_elastic.png"):
        (CAP / old).unlink(missing_ok=True)


def render_slide_capture(page_index: int, path: Path) -> None:
    doc = pymupdf.open(PPT_PDF)
    page = doc[page_index]
    pix = page.get_pixmap(matrix=pymupdf.Matrix(1.6, 1.6), alpha=False)
    pix.save(path)
    doc.close()


def build_captures() -> None:
    build_query_captures()
    render_slide_capture(5, CAP / "schema_mongo.png")
    render_slide_capture(7, CAP / "architecture.png")
    for name in ("docker_compose_ps.png", "elasticsearch_sync_check.png",
                 "kibana_dashboard.png", "mongodb_counts.png"):
        shutil.copy2(SHOTS / name, CAP / name)


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------
pdfmetrics.registerFont(TTFont("Arial", FONT_SANS))
pdfmetrics.registerFont(TTFont("Arial-Bold", FONT_SANS_BOLD))
registerFontFamily("Arial", normal="Arial", bold="Arial-Bold",
                   italic="Arial", boldItalic="Arial-Bold")

S = {
    "cover_kicker": ParagraphStyle("cover_kicker", fontName="Arial-Bold", fontSize=11,
                                   textColor=CYAN, leading=15),
    "cover_title": ParagraphStyle("cover_title", fontName="Arial-Bold", fontSize=27,
                                  textColor=LIGHT, leading=33),
    "cover_sub": ParagraphStyle("cover_sub", fontName="Arial", fontSize=13,
                                textColor=colors.HexColor("#9EB7CF"), leading=18),
    "cover_text": ParagraphStyle("cover_text", fontName="Arial", fontSize=11,
                                 textColor=LIGHT, leading=16),
    "h1": ParagraphStyle("h1", fontName="Arial-Bold", fontSize=16, textColor=CYAN_DARK,
                         leading=20, spaceBefore=10, spaceAfter=7),
    "h2": ParagraphStyle("h2", fontName="Arial-Bold", fontSize=11.5, textColor=NAVY,
                         leading=15, spaceBefore=8, spaceAfter=4),
    "body": ParagraphStyle("body", fontName="Arial", fontSize=9.3, textColor=INK,
                           leading=13.2, alignment=TA_LEFT),
    "bullet": ParagraphStyle("bullet", fontName="Arial", fontSize=9.3, textColor=INK,
                             leading=13.2, leftIndent=12, bulletIndent=2),
    "caption": ParagraphStyle("caption", fontName="Arial", fontSize=8, textColor=MUTED,
                              leading=11, alignment=TA_CENTER),
    "small": ParagraphStyle("small", fontName="Arial", fontSize=8.2, textColor=MUTED,
                            leading=11.5),
}


def fit_image(path: Path, max_w: float, max_h: float = 10_000) -> RLImage:
    with PILImage.open(path) as im:
        iw, ih = im.size
    ratio = iw / ih
    w = max_w
    h = w / ratio
    if h > max_h:
        h = max_h
        w = h * ratio
    return RLImage(str(path), width=w, height=h)


def bullets(items: list[str]) -> list:
    return [Paragraph(item, S["bullet"], bulletText="•") for item in items]


def first_page(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, A4[0], A4[1], fill=1, stroke=0)
    canvas.setFillColor(CYAN)
    canvas.rect(0, A4[1] - 12, A4[0], 12, fill=1, stroke=0)
    canvas.restoreState()


def later_pages(canvas, doc) -> None:
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#D6E3EE"))
    canvas.setLineWidth(0.7)
    canvas.line(40, A4[1] - 34, A4[0] - 40, A4[1] - 34)
    canvas.setFont("Arial", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(40, A4[1] - 29, "Rapport bref — NoSQL E-Commerce Analytics Platform")
    canvas.drawRightString(A4[0] - 40, 26, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf() -> None:
    doc = SimpleDocTemplate(
        str(PDF_PATH), pagesize=A4,
        leftMargin=40, rightMargin=40, topMargin=48, bottomMargin=38,
        title="Rapport bref — NoSQL E-Commerce Analytics Platform",
        author="SNIHA MOHAMED AZIZ",
    )
    story = []

    # Page de garde
    story += [
        Spacer(1, 78),
        Paragraph("IRM-2  ·  BASES DE DONNÉES NoSQL  ·  2026-2027", S["cover_kicker"]),
        Spacer(1, 14),
        Paragraph("Rapport bref", S["cover_title"]),
        Paragraph("NoSQL E-Commerce<br/>Analytics Platform", S["cover_title"]),
        Spacer(1, 12),
        Paragraph("Du dataset Olist au dashboard Kibana : toutes les étapes, avec captures réelles.",
                  S["cover_sub"]),
        Spacer(1, 34),
    ]
    cover_rows = [
        ["Étudiant", "SNIHA MOHAMED AZIZ"],
        ["Classe", "IRM-2"],
        ["Enseignante", "Mme MSAKNI Imen"],
        ["Année universitaire", "2026-2027"],
        ["Date du rapport", "26 novembre 2026"],
    ]
    t = Table(cover_rows, colWidths=[130, 350])
    t.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "Arial"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("TEXTCOLOR", (0, 0), (0, -1), CYAN),
        ("TEXTCOLOR", (1, 0), (1, -1), LIGHT),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LINEBELOW", (0, 0), (-1, -2), 0.3, colors.HexColor("#1B3E64")),
    ]))
    story += [t, Spacer(1, 34),
              Paragraph("Synthèse chiffrée", S["h2"])]
    story += bullets([
        "<font color='#00D9E8'>99 441</font> commandes Olist importées et indexées, "
        "sur la période 2016-09-04 → 2018-10-17.",
        "<font color='#00D9E8'>13 591 643,70 R$</font> de chiffre d’affaires total ; "
        "panier moyen 136,68 R$.",
        "<font color='#00D9E8'>5 collections</font> MongoDB, <font color='#00D9E8'>18 index</font>, "
        "<font color='#00D9E8'>20 requêtes</font> par moteur.",
        "<font color='#00D9E8'>14 panneaux</font> Kibana et <font color='#00D9E8'>5 types</font> "
        "de graphiques ; <font color='#00D9E8'>16 tests</font> pytest verts.",
    ])
    story.append(PageBreak())

    # Page 2 — étapes
    story.append(Paragraph("1. Les étapes du projet", S["h1"]))
    story.append(Paragraph(
        "Le projet suit l’architecture 4 du cahier des charges : MongoDB → Elasticsearch → Kibana, "
        "le tout déployé avec Docker Compose. Chaque étape produit un artefact vérifiable.",
        S["body"]))
    steps = [
        ["#", "Étape", "Résultat concret"],
        ["1", "Source des données", "9 CSV du dataset public Olist (Kaggle)"],
        ["2", "Validation et nettoyage", "Dates typées, doublons retirés, bornes géographiques contrôlées"],
        ["3", "Choix et modélisation MongoDB", "5 collections, `_id` métier, embarquement borné"],
        ["4", "Ingestion MongoDB", "99 441 commandes, 18 index nommés, imports idempotents"],
        ["5", "Déploiement Docker", "3 services healthy, réseau commun, volumes persistants"],
        ["6", "Transfert vers Elasticsearch", "99 441 documents, 0 échec, `in_sync = true`"],
        ["7", "Requêtes", "10 simples + 10 avancées par moteur, 0 erreur"],
        ["8", "Visualisation Kibana", "Dashboard 14 panneaux, 5 types de graphiques"],
        ["9", "Vérification", "16 tests pytest, captures navigateur et API"],
    ]
    t = Table(steps, colWidths=[24, 145, 346], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY2),
        ("TEXTCOLOR", (0, 0), (-1, 0), LIGHT),
        ("FONTNAME", (0, 0), (-1, 0), "Arial-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Arial"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.4),
        ("TEXTCOLOR", (0, 1), (-1, -1), INK),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F7FB")]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#D6E3EE")),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story += [t, Spacer(1, 10)]
    story.append(Paragraph(
        "Lecture du flux : les CSV sont validés puis nettoyés par pandas, transformés en documents "
        "BSON dans MongoDB, projetés vers un index Elasticsearch au mapping strict, puis agrégés "
        "et affichés dans Kibana.", S["body"]))
    story.append(PageBreak())

    # Page 3 — données et modélisation
    story.append(Paragraph("2. Données, nettoyage et modélisation MongoDB", S["h1"]))
    story.append(Paragraph("Source et volumes", S["h2"]))
    story += bullets([
        "Dataset : <b>Brazilian E-Commerce Public Dataset by Olist</b>, Kaggle, 9 fichiers CSV.",
        "99 441 commandes · 112 650 articles · 103 886 paiements · 32 951 produits · 3 095 vendeurs.",
        "Nettoyage : dates converties en BSON datetime, NaN → null, déduplication par clé métier "
        "(99 224 avis bruts → 98 410 avis), coordonnées vérifiées aux bornes du Brésil.",
    ])
    story.append(Paragraph("Choix des collections et de leurs champs", S["h2"]))
    story += bullets([
        "<b>orders</b> (99 441) : identité client, statut, 5 dates, tableaux embarqués "
        "<i>products[]</i>, <i>sellers[]</i>, <i>payment_information[]</i>, listes de filtres, "
        "montants calculés, note et indicateur de retard.",
        "<b>customers</b>, <b>products</b>, <b>sellers</b>, <b>reviews</b> : collections de "
        "référence pour éviter la duplication des attributs partagés.",
        "Embarquement borné pour les enfants de la commande ; référencement pour les entités "
        "partagées ; <i>_id</i> = identifiant Olist pour l’idempotence des réimports.",
        "18 index répartis sur les 5 collections (statut, date, État, catégorie, note, etc.).",
    ])
    story.append(Spacer(1, 4))
    story.append(KeepTogether([
        fit_image(CAP / "schema_mongo.png", 500, 260),
        Paragraph("Capture 1 — Schéma de modélisation MongoDB : collections, champs clés et références "
                  "(vue équivalente à un schéma Mongo Modeler).", S["caption"]),
    ]))
    story.append(PageBreak())

    # Page 4 — architecture et Docker
    story.append(Paragraph("3. Architecture et déploiement Docker", S["h1"]))
    story.append(KeepTogether([
        fit_image(CAP / "architecture.png", 500, 270),
        Paragraph("Capture 2 — Architecture complète du pipeline de données.", S["caption"]),
    ]))
    story += bullets([
        "<b>mongodb</b> (mongo:7.0) : port hôte 27018 → 27017, volume <i>mongodb_data</i>, "
        "utilisateur admin/admin.",
        "<b>elasticsearch</b> (8.13.4) : port 9200, volume <i>elasticsearch_data</i>, "
        "sécurité locale désactivée.",
        "<b>kibana</b> (8.13.4) : port 5601, attend que Elasticsearch soit healthy.",
        "Réseau commun <i>ecommerce-net</i>, healthchecks sur les 3 services, "
        "<i>restart: unless-stopped</i>.",
    ])
    story += [
        Spacer(1, 6),
        KeepTogether([
            fit_image(CAP / "docker_compose_ps.png", 480, 150),
            Paragraph("Capture 3 — Sortie réelle de <i>docker compose ps</i> : trois conteneurs healthy.",
                      S["caption"]),
        ]),
    ]
    story.append(PageBreak())

    # Page 5 — transfert
    story.append(Paragraph("4. Communication MongoDB → Elasticsearch", S["h1"]))
    story.append(Paragraph(
        "La synchronisation est assurée par un script Python, pas par Logstash. Il lit les 99 441 "
        "documents de <i>orders</i>, applique une liste blanche de champs, valide les geo_point, "
        "puis indexe en lots de 500 avec <i>_id = order_id</i>. Le mapping est strict et contient "
        "3 champs nested et 1 geo_point.", S["body"]))
    story += bullets([
        "Résultat réel : 99 441 opérations réussies, 0 échec, <i>in_sync = true</i>.",
        "Relancer la synchronisation remplace les documents existants sans créer de doublon.",
        "Vérification indépendante par comptage MongoDB / Elasticsearch et par la commande "
        "<i>verify_sync()</i>.",
    ])
    story += [
        KeepTogether([
            fit_image(CAP / "elasticsearch_sync_check.png", 480, 210),
            Paragraph("Capture 4 — Contrôle réel de correspondance des comptages et de l’index "
                      "Elasticsearch.", S["caption"]),
        ]),
        Spacer(1, 8),
        KeepTogether([
            fit_image(CAP / "mongodb_counts.png", 330, 140),
            Paragraph("Capture 5 — Comptages MongoDB des cinq collections.", S["caption"]),
        ]),
    ]
    story.append(PageBreak())

    # Pages 6 à 9 — les 40 requêtes et leurs résultats réels
    query_pages = [
        ("5. Requêtes MongoDB — 10 requêtes simples",
         "Les dix requêtes simples du fichier queries/mongodb_simple_queries.js ont été "
         "exécutées sur la base ecommerce_analytics (sortie mongosh réelle, terminal noir et blanc).",
         "mongo_simples"),
        ("5. Requêtes MongoDB — 10 requêtes complexes",
         "Les dix agrégations avancées du fichier queries/mongodb_advanced_queries.js "
         "($match, $group, $unwind, $lookup, $bucket, $facet…), exécutées sur la stack active.",
         "mongo_complexes"),
        ("5. Requêtes Elasticsearch — 10 requêtes simples",
         "Les dix requêtes simples du fichier queries/elasticsearch_simple_queries.json "
         "(match_all, term, match, range, exists, bool, tri et pagination).",
         "elastic_simples"),
        ("5. Requêtes Elasticsearch — 10 requêtes complexes",
         "Les dix agrégations avancées du fichier queries/elasticsearch_advanced_queries.json "
         "(date_histogram, terms, nested, reverse_nested, cardinality, range…).",
         "elastic_complexes"),
    ]
    capture_no = 6
    for heading, intro, prefix in query_pages:
        story.append(Paragraph(heading, S["h1"]))
        story.append(Paragraph(intro, S["body"]))
        for part in (1, 2):
            story.append(Spacer(1, 6))
            story.append(KeepTogether([
                fit_image(CAP / f"{prefix}_{part}.png", 480, 275),
                Paragraph(f"Capture {capture_no} — requêtes {((part - 1) * 5) + 1} à "
                          f"{part * 5}/10, requête et résultat réel.", S["caption"]),
            ]))
            capture_no += 1
        story.append(PageBreak())

    # Page 7 — Kibana et analyse
    story.append(Paragraph("6. Dashboard Kibana et analyse", S["h1"]))
    img = fit_image(CAP / "kibana_dashboard.png", 235, 390)
    side = Paragraph(
        "<b>E-COMMERCE BUSINESS ANALYTICS</b><br/><br/>"
        "14 panneaux · 5 types de graphiques : metric, line, bar, pie, table.<br/><br/>"
        "Valeurs réellement rendues :<br/>"
        "• CA total : 13 591 643,7 R$<br/>"
        "• Commandes : 99 441<br/>"
        "• Panier moyen : 136,68 R$<br/>"
        "• Livrées : 96 478<br/>"
        "• SP : 41 746 commandes<br/>"
        "• Carte bancaire : 76 505 commandes",
        S["body"],
    )
    t = Table([[img, side]], colWidths=[245, 230])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story += [
        t,
        Spacer(1, 6),
        Paragraph("Capture 14 — Dashboard réel vérifié dans le navigateur : aucun panneau en chargement.",
                  S["caption"]),
        Spacer(1, 10),
        Paragraph("Lectures métier", S["h2"]),
    ]
    story += bullets([
        "Pic mensuel livré : <b>2017-11</b>, 987 765,37 R$ et 7 289 commandes.",
        "Top catégorie : <b>health_beauty</b>, 1 233 131,72 R$ ; top État : <b>SP</b>, 41 746 commandes.",
        "6 535 retards sur 96 476 commandes livrées datées, soit <b>6,77 %</b>.",
        "56 762 notes maximales sur 98 167 avis ; moyenne <b>4,09 / 5</b>.",
    ])
    story.append(PageBreak())

    # Page 8 — vérification et limites
    story.append(Paragraph("7. Vérification, difficultés et limites", S["h1"]))
    checks = [
        ["Contrôle", "Résultat"],
        ["Import MongoDB", "99 441 commandes, 0 échec de bulk"],
        ["Index MongoDB", "18 index nommés sur 5 collections"],
        ["Requêtes", "20 MongoDB + 20 Elasticsearch, 0 erreur"],
        ["Synchronisation", "99 441 docs, 0 échec, in_sync = true"],
        ["Kibana", "successCount 19, 14 panneaux, 5 types, 0 indicateur de chargement"],
        ["Tests pytest", "16 passed"],
    ]
    t = Table(checks, colWidths=[150, 365], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY2),
        ("TEXTCOLOR", (0, 0), (-1, 0), LIGHT),
        ("FONTNAME", (0, 0), (-1, 0), "Arial-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Arial"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.6),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F7FB")]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#D6E3EE")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story += [t, Spacer(1, 10),
              Paragraph("Difficultés rencontrées et solutions", S["h2"])]
    story += bullets([
        "Avis dupliqués (814) et géolocations hors bornes (40) : déduplication et validation.",
        "CA vendeur double-compté sur 1 278 commandes multi-vendeurs : somme par article "
        "et <i>products.seller_id</i>.",
        "Client Elasticsearch 8.13.2 face au serveur 8.13.4 : plage <i>&gt;=8.13,&lt;8.14</i>.",
        "Port 27017 occupé : <i>MONGO_PORT=27018</i> ; dashboard initialement 3 types de "
        "graphiques : ajout du pie et du table.",
    ])
    story.append(Paragraph("Commandes utiles", S["h2"]))
    story += bullets([
        "<font face='Arial-Bold'>docker compose up -d</font> — démarrer la stack.",
        "<font face='Arial-Bold'>python -m src.etl.pipeline --step all --recreate-index</font> — pipeline complet.",
        "<font face='Arial-Bold'>python -m src.elasticsearch.queries --group all</font> — exécuter les 20 requêtes ES.",
        "<font face='Arial-Bold'>python -m pytest -q</font> — vérifier les 16 tests.",
    ])
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "Limites assumées : sécurité désactivée en local (non-production), buckets vides après "
        "octobre 2018 car le dataset s’arrête à cette date, synchronisation complète plutôt "
        "qu’incrémentale.", S["small"]))

    doc.build(story, onFirstPage=first_page, onLaterPages=later_pages)


if __name__ == "__main__":
    build_captures()
    build_pdf()
    print(f"PDF  : {PDF_PATH}")
    print(f"Captures : {CAP}")
