"""Génère la présentation universitaire NoSQL E-Commerce Analytics.

Toutes les valeurs affichées proviennent du projet réel (rapports, API et stack
vérifiée le 2026-11-25). Le script produit :
  - NoSQL_Ecommerce_Analytics_Presentation.pptx (100 % modifiable)
  - Presentation_Script_FR.md (notes + répartition du temps)
Le PDF est exporté ensuite depuis le PPTX via PowerPoint (COM), jamais redessin.
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "presentation"
ASSETS = OUT / "assets"
SHOTS = OUT / "screenshots"

PPTX_PATH = OUT / "NoSQL_Ecommerce_Analytics_Presentation.pptx"
SCRIPT_PATH = OUT / "Presentation_Script_FR.md"

# ---------------------------------------------------------------------------
# Identité visuelle
# ---------------------------------------------------------------------------
BG = RGBColor(0x05, 0x12, 0x24)
BG_SOFT = RGBColor(0x0A, 0x1D, 0x36)
PANEL = RGBColor(0x0E, 0x26, 0x45)
PANEL_2 = RGBColor(0x11, 0x30, 0x54)
GRID = RGBColor(0x12, 0x2C, 0x4C)
CYAN = RGBColor(0x00, 0xD9, 0xE8)
CYAN_DARK = RGBColor(0x00, 0x8F, 0xA8)
BLUE = RGBColor(0x35, 0x7B, 0xFF)
GREEN = RGBColor(0x3D, 0xD9, 0x9B)
AMBER = RGBColor(0xFF, 0xC7, 0x4D)
TEXT = RGBColor(0xEC, 0xF4, 0xFC)
MUTED = RGBColor(0x9E, 0xB7, 0xCF)
CODE = RGBColor(0x8D, 0xE9, 0xF2)
FONT = "Segoe UI"
FONT_BOLD = "Segoe UI Semibold"
MONO = "Consolas"

SW, SH = 13.333, 7.5

prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)
BLANK = prs.slide_layouts[6]

SLIDE_META: list[dict[str, str]] = []


# ---------------------------------------------------------------------------
# Primitives de dessin
# ---------------------------------------------------------------------------
def new_slide() -> object:
    slide = prs.slides.add_slide(BLANK)
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = BG
    # Grille technique discrète
    for x in (0.9, 2.9, 4.9, 6.9, 8.9, 10.9, 12.6):
        ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(0), Inches(0.008), Inches(SH))
        ln.fill.solid()
        ln.fill.fore_color.rgb = GRID
        ln.line.fill.background()
    for y in (1.7, 3.5, 5.3, 7.1):
        ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(y), Inches(SW), Inches(0.008))
        ln.fill.solid()
        ln.fill.fore_color.rgb = GRID
        ln.line.fill.background()
    accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(SW), Inches(0.055))
    accent.fill.solid()
    accent.fill.fore_color.rgb = CYAN_DARK
    accent.line.fill.background()
    return slide


def box(slide, x, y, w, h, fill=PANEL, line=None, rounded=True, line_w=1.0):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    s = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(line_w)
    if rounded:
        try:
            s.adjustments[0] = 0.08
        except (IndexError, AttributeError):
            pass
    return s


def text(slide, x, y, w, h, content, size=16, color=TEXT, bold=False,
         align=PP_ALIGN.LEFT, font=FONT, valign=MSO_ANCHOR.TOP,
         line_spacing=1.10, italic=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = Inches(0.01)
    for i, line in enumerate(content.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(0)
        run = p.add_run()
        run.text = line
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
    return tb


def header(slide, num, kicker, title, subtitle=""):
    text(slide, 0.55, 0.28, 9.5, 0.24, kicker.upper(), 10, CYAN, True)
    text(slide, 0.55, 0.55, 12.2, 0.52, title, 27, TEXT, True)
    if subtitle:
        text(slide, 0.57, 1.10, 12.0, 0.30, subtitle, 12.5, MUTED)
    ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(1.43), Inches(12.2), Inches(0.018))
    ln.fill.solid()
    ln.fill.fore_color.rgb = CYAN_DARK
    ln.line.fill.background()


def footer(slide, num):
    text(slide, 0.55, 7.14, 9.0, 0.20, "NoSQL E-Commerce Analytics  ·  IRM-2  ·  2026-2027", 8.5, MUTED)
    text(slide, 11.9, 7.12, 0.85, 0.22, f"{num:02d} / 18", 9, CYAN, True, PP_ALIGN.RIGHT)


def chip(slide, x, y, w, h, label, color=CYAN, size=11, fill=PANEL_2):
    box(slide, x, y, w, h, fill, color, True, 1.0)
    text(slide, x + 0.06, y + 0.02, w - 0.12, h - 0.04, label, size, TEXT, True,
         PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)


def card(slide, x, y, w, h, title, body, accent=CYAN, title_size=14, body_size=11.5,
         fill=PANEL):
    box(slide, x, y, w, h, fill, RGBColor(0x1B, 0x3E, 0x64))
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(0.055), Inches(h))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()
    text(slide, x + 0.20, y + 0.12, w - 0.32, 0.30, title, title_size, accent, True)
    text(slide, x + 0.20, y + 0.48, w - 0.34, h - 0.58, body, body_size, TEXT, line_spacing=1.12)


def kpi(slide, x, y, w, h, value, label, accent=CYAN):
    box(slide, x, y, w, h, PANEL_2, accent, True, 1.4)
    text(slide, x + 0.12, y + 0.12, w - 0.24, 0.48, value, 23, accent, True, PP_ALIGN.CENTER)
    text(slide, x + 0.12, y + 0.66, w - 0.24, h - 0.74, label, 10.5, MUTED, False, PP_ALIGN.CENTER)


def arrow(slide, x, y, w=0.42, h=0.24, color=CYAN, direction="right"):
    shape = MSO_SHAPE.RIGHT_ARROW if direction == "right" else MSO_SHAPE.DOWN_ARROW
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = color
    s.line.fill.background()
    return s


def logo(slide, name, x, y, size=0.55):
    path = ASSETS / f"{name}.png"
    if path.exists():
        return slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(size), Inches(size))
    return None


def code_block(slide, x, y, w, h, lines, title="Extrait réel du projet", size=10.5):
    box(slide, x, y, w, h, RGBColor(0x04, 0x14, 0x28), RGBColor(0x1B, 0x3E, 0x64))
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.30))
    bar.fill.solid()
    bar.fill.fore_color.rgb = RGBColor(0x0C, 0x2B, 0x4C)
    bar.line.fill.background()
    text(slide, x + 0.12, y + 0.04, w - 0.24, 0.22, title, 9.5, CYAN, True)
    text(slide, x + 0.14, y + 0.42, w - 0.28, h - 0.50, "\n".join(lines), size, CODE,
         font=MONO, line_spacing=1.06)


def picture_fit(slide, path, x, y, w, h):
    """Ajoute une image en conservant son ratio, centrée dans la zone."""
    from PIL import Image
    with Image.open(path) as im:
        iw, ih = im.size
    ratio = iw / ih
    if w / h > ratio:
        nh, nw = h, h * ratio
    else:
        nw, nh = w, w / ratio
    return slide.shapes.add_picture(str(path), Inches(x + (w - nw) / 2), Inches(y + (h - nh) / 2),
                                    Inches(nw), Inches(nh))


def register(num, title, timing, notes):
    SLIDE_META.append({"num": num, "title": title, "timing": timing, "notes": notes})


# ===========================================================================
# SLIDE 1 — Page de garde
# ===========================================================================
s = new_slide()
glow = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(8.95), Inches(0.10), Inches(4.20), Inches(4.20))
glow.fill.solid(); glow.fill.fore_color.rgb = RGBColor(0x0A, 0x2A, 0x4D); glow.line.fill.background()
glow2 = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(10.20), Inches(3.95), Inches(3.00), Inches(3.00))
glow2.fill.solid(); glow2.fill.fore_color.rgb = RGBColor(0x08, 0x20, 0x3C); glow2.line.fill.background()
text(s, 0.75, 0.62, 9.4, 0.30, "PROJET FIN DE MODULE — BASES DE DONNÉES NoSQL", 12, CYAN, True)
text(s, 0.75, 1.12, 10.4, 1.55, "NoSQL E-Commerce\nAnalytics Platform", 40, TEXT, True, line_spacing=1.02)
text(s, 0.78, 2.82, 10.0, 0.55,
     "Analyse des données e-commerce avec MongoDB, Elasticsearch et Kibana.", 17, MUTED)
ln = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.78), Inches(3.55), Inches(2.2), Inches(0.045))
ln.fill.solid(); ln.fill.fore_color.rgb = CYAN; ln.line.fill.background()
box(s, 0.75, 3.95, 7.45, 1.60, PANEL, RGBColor(0x1B, 0x3E, 0x64))
text(s, 1.00, 4.12, 6.9, 0.30, "Étudiant : SNIHA MOHAMED AZIZ", 15, TEXT, True)
text(s, 1.00, 4.50, 6.9, 0.26, "Classe : IRM-2", 13, MUTED)
text(s, 1.00, 4.80, 6.9, 0.26, "Enseignante : Mme MSAKNI Imen", 13, MUTED)
text(s, 1.00, 5.10, 6.9, 0.26, "Année universitaire 2026-2027", 13, MUTED)
for i, name in enumerate(("mongodb", "elasticsearch", "kibana", "docker")):
    logo(s, name, 0.78 + i * 1.02, 5.95, 0.60)
text(s, 5.00, 6.10, 4.0, 0.30, "Dataset Olist  ·  Docker Compose  ·  Kibana BI", 11.5, MUTED)
# pipeline vertical à droite
for i, (label, col) in enumerate([("CSV Olist", MUTED), ("Python ETL", CYAN), ("MongoDB 7", GREEN),
                                  ("Elasticsearch 8.13", AMBER), ("Kibana 8.13", BLUE)]):
    yy = 1.20 + i * 0.92
    box(s, 9.35, yy, 3.20, 0.62, PANEL_2, col)
    text(s, 9.52, yy + 0.15, 2.9, 0.30, label, 13, TEXT, True, PP_ALIGN.CENTER)
    if i < 4:
        arrow(s, 10.82, yy + 0.66, 0.26, 0.20, CYAN_DARK, "down")
footer(s, 1)
register(1, "Page de garde", "0:15",
    "Bonjour. Je présente aujourd’hui une plateforme d’analytics e-commerce construite sur le jeu de "
    "données public brésilien Olist. Le projet suit l’architecture 4 du cahier des charges : MongoDB, "
    "puis Elasticsearch, puis Kibana, le tout déployé avec Docker Compose. Je vais montrer les choix de "
    "modélisation, le transfert vérifié entre les deux bases, les requêtes et enfin le dashboard. "
    "Mon nom et ma classe sont indiqués sur la diapositive.")

# ===========================================================================
# SLIDE 2 — Contexte et problématique
# ===========================================================================
s = new_slide()
header(s, 2, "01 · Contexte", "Contexte et problématique",
       "Pourquoi une plateforme NoSQL pour l’analyse e-commerce ?")
items = [
    ("Croissance du e-commerce", "Des millions de transactions, de nombreux statuts et cycles de vie."),
    ("Volume et diversité", "Commandes, articles, paiements, avis, géolocalisation : formats variés."),
    ("Besoin d’analyse", "Suivre les ventes, les clients, les délais et la satisfaction."),
    ("Difficultés classiques", "Jointures coûteuses, schéma rigide, extraction lente pour la BI."),
]
for i, (t, b) in enumerate(items):
    card(s, 0.55 + (i % 2) * 4.35, 1.75 + (i // 2) * 1.55, 4.15, 1.34, t, b,
         CYAN if i % 2 == 0 else BLUE, 14, 11.5)
box(s, 9.30, 1.75, 3.45, 3.85, PANEL_2, CYAN, True, 1.6)
text(s, 9.55, 2.02, 3.0, 0.32, "QUESTION CENTRALE", 11, CYAN, True)
text(s, 9.55, 2.45, 2.95, 2.4,
     "Comment exploiter efficacement des données e-commerce avec les technologies NoSQL "
     "pour produire des analyses pertinentes et interactives ?", 16, TEXT, True, line_spacing=1.18)
box(s, 0.55, 5.05, 12.20, 1.35, PANEL, RGBColor(0x1B, 0x3E, 0x64))
text(s, 0.80, 5.24, 11.7, 0.30, "Réponse retenue : une architecture documentaire + recherche + visualisation", 13, CYAN, True)
text(s, 0.80, 5.62, 11.7, 0.55,
     "MongoDB conserve le document métier complet, Elasticsearch accélère les recherches et agrégations, "
     "Kibana restitue les résultats sous forme de graphiques interactifs.", 12, TEXT)
footer(s, 2)
register(2, "Contexte et problématique", "0:30",
    "Le commerce électronique génère des données très hétérogènes : une commande contient des articles, "
    "des paiements, un client, un vendeur, des dates et parfois un avis. Un modèle relationnel obligerait à "
    "multiplier les jointures. La question que je pose est affichée à droite : comment exploiter ces "
    "données avec des technologies NoSQL pour obtenir des analyses utiles ? Ma réponse est de combiner "
    "un stockage documentaire, un moteur de recherche et un outil de visualisation.")

# ===========================================================================
# SLIDE 3 — Objectifs
# ===========================================================================
s = new_slide()
header(s, 3, "02 · Objectifs", "Objectifs du projet", "Sept étapes, du CSV brut au dashboard interactif")
objectives = [
    ("01", "Collecter", "Télécharger les 9 CSV Olist et valider leur présence."),
    ("02", "Nettoyer", "Typer, dater, dédupliquer et contrôler les colonnes."),
    ("03", "Stocker", "Construire 5 collections MongoDB dont orders enrichie."),
    ("04", "Interroger", "10 requêtes simples + 10 agrégations MongoDB."),
    ("05", "Transférer", "Synchroniser 99 441 documents vers Elasticsearch."),
    ("06", "Visualiser", "Dashboard Kibana : 14 panneaux, 5 types de graphiques."),
    ("07", "Automatiser", "Docker Compose et script tout-en-un vérifiés."),
]
for i, (n, t, b) in enumerate(objectives):
    col, row = i % 4, i // 4
    x = 0.55 + col * 3.12
    y = 1.78 + row * 2.10
    box(s, x, y, 2.95, 1.82, PANEL, RGBColor(0x1B, 0x3E, 0x64))
    text(s, x + 0.16, y + 0.14, 0.6, 0.35, n, 19, CYAN, True)
    text(s, x + 0.16, y + 0.58, 2.6, 0.34, t, 15, TEXT, True)
    text(s, x + 0.16, y + 1.00, 2.62, 0.66, b, 10.8, MUTED, line_spacing=1.10)
# 8e case : rappel contrainte
box(s, 9.91, 3.88, 2.95, 1.82, PANEL_2, BLUE)
text(s, 10.07, 4.02, 2.6, 0.34, "Contrainte", 15, BLUE, True)
text(s, 10.07, 4.44, 2.62, 1.10,
     "Un seul projet, une architecture au choix, démonstration de 10 minutes.", 11.3, TEXT)
footer(s, 3)
register(3, "Objectifs du projet", "0:25",
    "J’ai structuré le travail en sept objectifs. Les quatre premiers couvrent les données et MongoDB, "
    "les deux suivants la synchronisation et la visualisation, et le dernier l’automatisation. Ce découpage "
    "correspond directement aux sept points demandés dans le cahier des charges.")

# ===========================================================================
# SLIDE 4 — Dataset et source
# ===========================================================================
s = new_slide()
header(s, 4, "03 · Données", "Dataset et source des données", "Brazilian E-Commerce Public Dataset by Olist")
box(s, 0.55, 1.62, 12.2, 0.52, PANEL_2, CYAN)
text(s, 0.78, 1.74, 11.7, 0.28,
     "Source : https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce", 13, CODE, font=MONO)
files = [
    ("orders", "99 441"), ("customers", "99 441"), ("products", "32 951"),
    ("order_items", "112 650"), ("payments", "103 886"), ("reviews", "99 224"),
    ("sellers", "3 095"), ("geolocation", "1 000 163"), ("category_translation", "71"),
]
for i, (name, count) in enumerate(files):
    col, row = i % 3, i // 3
    x, y = 0.55 + col * 4.13, 2.35 + row * 0.92
    box(s, x, y, 3.95, 0.76, PANEL, RGBColor(0x1B, 0x3E, 0x64))
    text(s, x + 0.16, y + 0.10, 2.55, 0.26, name, 12.5, TEXT, True, font=MONO)
    text(s, x + 2.60, y + 0.10, 1.20, 0.26, count, 12.5, CYAN, True, PP_ALIGN.RIGHT)
    text(s, x + 0.16, y + 0.42, 3.6, 0.22, "lignes lues (CSV)", 9.5, MUTED)
text(s, 0.58, 5.18, 12.0, 0.28, "Diversité des données : cinq familles à modéliser", 13, CYAN, True)
families = [
    ("Relationnel", "commandes · clients · produits · vendeurs"),
    ("Temporel", "5 dates de commande + 2 dates d’avis"),
    ("Géographique", "coordonnées validées (lat, lon)"),
    ("Numérique", "prix, fret, paiements, notes"),
    ("Texte", "catégories, villes, commentaires"),
]
for i, (t, b) in enumerate(families):
    x = 0.55 + i * 2.48
    box(s, x, 5.55, 2.32, 1.10, PANEL_2, CYAN_DARK)
    text(s, x + 0.12, 5.68, 2.1, 0.26, t, 12, CYAN, True)
    text(s, x + 0.12, 5.99, 2.08, 0.55, b, 9.8, TEXT)
footer(s, 4)
register(4, "Dataset et source des données", "0:35",
    "J’utilise un jeu de données réel et public : le dataset Olist brésilien, disponible sur Kaggle. "
    "Il contient neuf fichiers CSV. Vous voyez les volumes réels relevés par la validation : 99 441 "
    "commandes, 112 650 lignes d’articles, 103 886 lignes de paiements et plus d’un million de points "
    "géographiques. Cette diversité justifie de ne pas tout stocker de la même manière : j’ai cinq familles "
    "de données, relationnelle, temporelle, géographique, numérique et textuelle.")

# ===========================================================================
# SLIDE 5 — Choix MongoDB
# ===========================================================================
s = new_slide()
header(s, 5, "04 · Choix de la base", "Choix et justification de MongoDB",
       "Architecture 4 du cahier des charges : MongoDB → Elasticsearch → Kibana")
reasons = [
    ("Modèle documentaire", "Une commande et ses enfants forment un document autonome."),
    ("Données semi-structurées", "Certaines dates ou avis sont absents : le schéma flexible tolère null."),
    ("Documents JSON / BSON", "Les types natifs conservent dates, tableaux et objets imbriqués."),
    ("Embedding + referencing", "Items embarqués, référentiels produits/clients séparés."),
    ("Agrégations", "10 pipelines $match, $group, $unwind, $lookup et $facet."),
    ("Indexation", "18 index nommés pour les filtres et tris les plus fréquents."),
]
for i, (t, b) in enumerate(reasons):
    x, y = 0.55 + (i % 3) * 4.13, 1.72 + (i // 3) * 1.78
    card(s, x, y, 3.95, 1.55, t, b, CYAN if i < 3 else BLUE, 13.5, 11)
box(s, 0.55, 5.42, 12.2, 1.20, PANEL_2, GREEN, True, 1.4)
text(s, 0.82, 5.58, 11.7, 0.30, "Justification par les requêtes du projet", 13, GREEN, True)
text(s, 0.82, 5.94, 11.7, 0.50,
     "Les filtres portent sur order_status, customer_state, review_score et les dates ; les analyses "
     "regroupent par catégorie, État et mois. MongoDB répond à ces besoins avec des index ciblés et "
     "des agrégations natives, sans jointures relationnelles coûteuses.", 11.8, TEXT)
footer(s, 5)
register(5, "Choix et justification de MongoDB", "0:35",
    "Le cahier des charges propose six architectures ; j’ai choisi l’architecture 4. MongoDB est adapté "
    "parce qu’une commande Olist est naturellement un document : elle contient une liste d’articles, de "
    "paiements et de vendeurs. Les données sont semi-structurées : certains avis ou dates de livraison "
    "manquent, ce qui est géré par null. Enfin les dix agrégations et les dix-huit index montrent que le "
    "modèle documentaire sait répondre aux questions métier.")

# ===========================================================================
# SLIDE 6 — Modélisation MongoDB
# ===========================================================================
s = new_slide()
header(s, 6, "05 · Modélisation", "Modélisation MongoDB",
       "Base ecommerce_analytics · 5 collections · _id = identifiant Olist")
text(s, 0.58, 1.50, 12.0, 0.20,
     "Vue de modélisation : collections, champs et références", 10.5, CYAN_DARK, True)

# Collection centrale enrichie
box(s, 3.75, 1.75, 5.55, 4.58, PANEL_2, CYAN, True, 1.6)
text(s, 3.98, 1.90, 5.10, 0.32, "orders  —  collection enrichie (99 441)", 14.5, CYAN, True)
groups = [
    ("Identité", "_id / order_id · customer_id · customer_state"),
    ("Cycle de vie", "order_status · 5 dates datetime | null"),
    ("Embarqué", "products[] · sellers[] · payment_information[]"),
    ("Filtres", "product_categories[] · payment_methods[]"),
    ("Métriques", "total_order_value · total_freight_value · item_count"),
    ("Avis / retard", "review_score · delivery_delay_days · is_delivered"),
]
for i, (t, b) in enumerate(groups):
    yy = 2.36 + i * 0.62
    text(s, 3.98, yy, 1.45, 0.24, t, 10.2, CYAN_DARK, True)
    text(s, 5.42, yy, 3.65, 0.38, b, 9.7, TEXT)

# Collections de référence (schéma : une boîte par collection)
refs = [
    ("customers", "99 441", "customer_id · unique_id · location", 0.55, 1.82),
    ("products", "32 951", "product_id · catégories · dimensions", 0.55, 3.32),
    ("sellers", "3 095", "seller_id · ville · État", 0.55, 4.82),
    ("reviews", "98 410", "review_id · order_id · score · dates", 10.05, 3.32),
]
for name, count, fields, x, y in refs:
    col = BLUE if name == "reviews" else CYAN_DARK
    box(s, x, y, 2.85, 1.18, PANEL, col, True, 1.2)
    text(s, x + 0.13, y + 0.10, 2.55, 0.26, name, 12.5, BLUE, True, font=MONO)
    text(s, x + 0.13, y + 0.40, 2.55, 0.22, count + " documents", 10, CYAN, True)
    text(s, x + 0.13, y + 0.68, 2.55, 0.42, fields, 9.2, TEXT)

# Connecteurs du schéma (références vers orders et orders vers reviews)
for yy in (2.41, 3.91, 5.41):
    arrow(s, 3.43, yy - 0.09, 0.30, 0.18, CYAN_DARK)
arrow(s, 9.34, 3.83, 0.68, 0.18, BLUE)

box(s, 10.05, 1.82, 2.72, 1.28, PANEL_2, GREEN)
text(s, 10.22, 1.96, 2.38, 0.28, "18 INDEX", 12.5, GREEN, True)
text(s, 10.22, 2.28, 2.38, 0.70,
     "orders 8 · customers 3\nproducts 3 · sellers 2\nreviews 2", 10.2, TEXT)

text(s, 0.58, 6.48, 12.0, 0.30,
     "Embarquement borné pour les enfants de la commande ; référencement pour les entités partagées. "
     "Les _id métier rendent les réimports idempotents.", 10.5, MUTED)
text(s, 0.58, 6.80, 12.0, 0.22,
     "Schéma de modélisation NoSQL des cinq collections et de leurs champs (vue équivalente à un schéma Mongo Modeler).",
     9.2, CYAN_DARK, italic=True)
footer(s, 6)
register(6, "Modélisation MongoDB", "0:45",
    "La base s’appelle ecommerce_analytics et contient cinq collections. Le schéma affiché présente les "
    "collections et leurs champs, avec les références vers customers, products et sellers. La collection "
    "orders est enrichie : elle embarque les articles, les vendeurs et les paiements de la commande, et "
    "conserve des listes de catégories pour filtrer rapidement. Les quatre autres collections servent de "
    "référentiels. J’ai dix-huit index répartis sur les cinq collections. Le point important est le choix "
    "des identifiants Olist comme _id : relancer l’import remplace le document au lieu de créer un doublon.")

# ===========================================================================
# SLIDE 7 — Nettoyage et ingestion
# ===========================================================================
s = new_slide()
header(s, 7, "06 · Ingestion", "Nettoyage et ingestion des données", "Pipeline réel : CSV → Validation → Nettoyage → Transformation → MongoDB")
steps = ["CSV Olist", "Validation", "Nettoyage pandas", "Transformation", "MongoDB"]
for i, label in enumerate(steps):
    x = 0.55 + i * 2.53
    box(s, x, 1.82, 2.20, 0.82, PANEL_2, CYAN if i in (1, 4) else CYAN_DARK, True, 1.3)
    text(s, x + 0.10, 2.03, 2.0, 0.36, f"{i+1}. {label}", 12.5, TEXT, True, PP_ALIGN.CENTER)
    if i < 4:
        arrow(s, x + 2.27, 2.10, 0.24, 0.24, CYAN)
rules = [
    ("Valeurs manquantes", "NaN convertis en None ; jamais 0 pour une date absente."),
    ("Dates", "pd.to_datetime(errors='coerce') → BSON datetime."),
    ("Doublons", "Clés métier : order_id, (order_id, order_item_id), review_id."),
    ("Contrôles", "Colonnes requises, bornes lat/lon, scores 1–5, prix ≥ 0."),
]
for i, (t, b) in enumerate(rules):
    card(s, 0.55 + i * 3.12, 2.98, 2.95, 1.55, t, b, BLUE, 12.5, 10.5)
box(s, 0.55, 4.78, 12.2, 1.70, PANEL, GREEN, True, 1.4)
text(s, 0.80, 4.96, 11.7, 0.30, "Résultats réels du pipeline", 13, GREEN, True)
vals = [("99 441", "commandes importées"), ("112 650", "articles"), ("98 410", "avis après dédup"),
        ("1 000 123", "géolocations valides"), ("0", "échec de bulk")]
for i, (v, l) in enumerate(vals):
    x = 0.80 + i * 2.40
    text(s, x, 5.35, 2.2, 0.42, v, 19, CYAN, True)
    text(s, x, 5.82, 2.2, 0.40, l, 10, MUTED)
text(s, 0.58, 6.62, 12.0, 0.30,
     "Import par bulk_write / ReplaceOne(upsert=True), lots de 500 : relançable sans doublon.", 11, MUTED)
footer(s, 7)
register(7, "Nettoyage et ingestion", "0:40",
    "Les CSV sont lus en chaînes pour préserver les zéros initiaux des codes postaux. La validation "
    "vérifie les neuf fichiers et leurs colonnes. Le nettoyage convertit les dates et les montants, "
    "supprime les lignes sans clé ou hors bornes, et déduplique les avis : 99 224 lignes brutes donnent "
    "98 410 avis. La géolocalisation passe de 1 000 163 à 1 000 123 lignes après contrôle des bornes "
    "brésiliennes. L’import MongoDB utilise des lots de cinq cents et des upserts par identifiant.")

# ===========================================================================
# SLIDE 8 — Architecture globale
# ===========================================================================
s = new_slide()
header(s, 8, "07 · Architecture", "Architecture globale", "Un pipeline unique, trois services conteneurisés")
# Docker boundary
box(s, 3.55, 1.72, 9.55, 4.72, RGBColor(0x08, 0x20, 0x3C), CYAN_DARK, True, 1.2)
text(s, 3.80, 1.86, 3.0, 0.26, "DOCKER COMPOSE — ecommerce-net", 10.5, CYAN_DARK, True)
nodes = [
    (0.55, "Dataset Olist", "9 CSV · dataset/raw", MUTED, None),
    (3.85, "MongoDB 7", "5 collections · 18 index", GREEN, "mongodb"),
    (7.15, "Elasticsearch 8.13", "99 441 docs · mapping strict", AMBER, "elasticsearch"),
    (10.45, "Kibana 8.13", "14 panneaux · 5 types", BLUE, "kibana"),
]
for x, title, sub, col, logoname in nodes:
    box(s, x, 2.65, 2.35, 1.55, PANEL_2, col, True, 1.5)
    if logoname:
        logo(s, logoname, x + 0.10, 2.77, 0.42)
        tx = x + 0.60
    else:
        tx = x + 0.15
    text(s, tx, 2.82, 2.35 - (tx - x) - 0.1, 0.34, title, 12.5, TEXT, True)
    text(s, x + 0.15, 3.45, 2.05, 0.52, sub, 10, MUTED)
for x in (2.95, 6.25, 9.55):
    arrow(s, x, 3.27, 0.42, 0.25, CYAN)
# Python ETL sous le dataset
box(s, 0.55, 4.62, 2.35, 1.18, PANEL, CYAN, True, 1.3)
text(s, 0.72, 4.78, 2.0, 0.28, "Python ETL", 13, CYAN, True)
text(s, 0.72, 5.13, 2.0, 0.52, "validation · nettoyage\nsynchronisation", 10, TEXT)
arrow(s, 1.50, 4.25, 0.26, 0.32, CYAN, "down")
#同步 flèche MongoDB -> ES via Python
box(s, 5.05, 5.12, 3.40, 0.92, PANEL, AMBER, True, 1.2)
text(s, 5.22, 5.28, 3.05, 0.28, "Script de synchronisation Python", 11.5, AMBER, True)
text(s, 5.22, 5.60, 3.05, 0.28, "transform_for_es() · bulk · _id = order_id", 9.8, TEXT)
arrow(s, 6.50, 4.30, 0.26, 0.72, AMBER, "down")
text(s, 0.58, 6.52, 12.0, 0.40,
     "Rôle : MongoDB = document métier · Elasticsearch = recherche et agrégations · Kibana = restitution visuelle.", 11.5, MUTED)
footer(s, 8)
register(8, "Architecture globale", "0:35",
    "Voici l’architecture complète. À gauche, les CSV Olist alimentent le script Python qui valide, "
    "nettoie et transforme les données. MongoDB stocke les documents enrichis. Un second script Python "
    "lit MongoDB, transforme chaque commande pour Elasticsearch et l’indexe en bulk. Kibana lit "
    "l’index Elasticsearch et affiche le dashboard. MongoDB, Elasticsearch et Kibana sont dans le même "
    "réseau Docker Compose, avec des ports distincts et des volumes persistants.")

# ===========================================================================
# SLIDE 9 — Déploiement Docker
# ===========================================================================
s = new_slide()
header(s, 9, "08 · Déploiement", "Déploiement Docker", "docker-compose.yml · 3 services · 3 conteneurs healthy")
services = [
    ("mongodb", "mongo:7.0", "27018 → 27017", "mongodb_data", "ping mongosh / 10 s"),
    ("elasticsearch", "8.13.4", "9200", "elasticsearch_data", "cluster health / 10 s"),
    ("kibana", "8.13.4", "5601", "—", "GET /api/status / 15 s"),
]
text(s, 0.58, 1.70, 6.1, 0.26, "SERVICE", 10, CYAN, True)
text(s, 2.35, 1.70, 2.2, 0.26, "IMAGE", 10, CYAN, True)
text(s, 4.30, 1.70, 1.7, 0.26, "PORT", 10, CYAN, True)
for i, (name, image, port, vol, hc) in enumerate(services):
    y = 2.02 + i * 1.12
    box(s, 0.55, y, 6.30, 0.96, PANEL, RGBColor(0x1B, 0x3E, 0x64))
    text(s, 0.72, y + 0.10, 1.55, 0.26, name, 12, TEXT, True, font=MONO)
    text(s, 2.35, y + 0.10, 1.85, 0.26, image, 10.5, MUTED, font=MONO)
    text(s, 4.30, y + 0.10, 1.65, 0.26, port, 11, CYAN, True, font=MONO)
    text(s, 0.72, y + 0.52, 5.9, 0.24, f"volume : {vol}   |   healthcheck : {hc}", 9.3, MUTED)
box(s, 0.55, 5.48, 6.30, 1.20, PANEL_2, BLUE)
text(s, 0.75, 5.64, 5.9, 0.30, "Réseau commun : ecommerce-net (bridge)", 12, BLUE, True)
text(s, 0.75, 6.00, 5.9, 0.52,
     "restart: unless-stopped · Kibana attend que Elasticsearch soit healthy · "
     "sécurité locale désactivée (non-production).", 10.5, TEXT)
box(s, 7.12, 1.72, 5.65, 4.95, PANEL, RGBColor(0x1B, 0x3E, 0x64))
text(s, 7.32, 1.90, 5.2, 0.28, "Sortie réelle : docker compose ps", 12, CYAN, True)
picture_fit(s, SHOTS / "docker_compose_ps.png", 7.28, 2.25, 5.30, 2.20)
text(s, 7.32, 4.62, 5.2, 0.26, "Interfaces accessibles", 12, CYAN, True)
for i, (n, u) in enumerate([("MongoDB", "localhost:27018"), ("Elasticsearch", "localhost:9200"),
                            ("Kibana", "localhost:5601")]):
    yy = 4.98 + i * 0.48
    chip(s, 7.32, yy, 2.05, 0.36, n, CYAN_DARK, 10)
    text(s, 9.55, yy + 0.05, 3.0, 0.26, u, 10.5, TEXT, font=MONO)
footer(s, 9)
register(9, "Déploiement Docker", "0:30",
    "Le déploiement repose sur un seul fichier docker-compose.yml avec trois services. MongoDB expose "
    "le port 27018 sur l’hôte parce qu’un mongod local occupe déjà le 27017 ; Elasticsearch utilise "
    "9200 et Kibana 5601. Chaque service a un healthcheck et les trois conteneurs sont healthy dans la "
    "sortie réelle affichée. Les deux bases conservent leurs données dans des volumes nommés. Cette "
    "configuration est volontairement simplifiée pour un usage local et n’est pas destinée à la "
    "production.")

# ===========================================================================
# SLIDE 10 — Communication MongoDB → Elasticsearch
# ===========================================================================
s = new_slide()
header(s, 10, "09 · Communication", "Transfert MongoDB → Elasticsearch", "Six étapes vérifiées, avec _id = order_id")
etl = [
    "Connexion à MongoDB (admin / authSource=admin)",
    "Extraction des 99 441 documents de orders",
    "transform_for_es() : liste blanche des champs",
    "Validation des geo_point aux bornes du Brésil",
    "Indexation bulk par lots de 500 (yield_ok=True)",
    "verify_sync() : comptage des deux côtés",
]
for i, step in enumerate(etl):
    y = 1.72 + i * 0.72
    box(s, 0.55, y, 5.55, 0.58, PANEL, CYAN_DARK)
    text(s, 0.70, y + 0.13, 0.42, 0.28, str(i + 1), 13, CYAN, True)
    text(s, 1.15, y + 0.13, 4.75, 0.30, step, 11.2, TEXT)
text(s, 0.58, 6.10, 5.6, 0.52,
     "Mapping strict : dynamic = strict · 3 champs nested · 1 geo_point · "
     "keyword / text / date / float / integer / boolean.", 10.2, MUTED)
box(s, 6.40, 1.72, 6.38, 3.30, PANEL_2, GREEN, True, 1.4)
text(s, 6.65, 1.90, 5.9, 0.30, "Résultat réel du transfert", 13, GREEN, True)
for i, (v, l) in enumerate([("99 441", "documents lus dans MongoDB"),
                            ("99 441", "bulk operations réussies"),
                            ("0", "bulk operations en échec"),
                            ("true", "in_sync (booléen)")]):
    y = 2.36 + i * 0.60
    text(s, 6.70, y, 1.55, 0.38, v, 18, CYAN if i < 3 else GREEN, True)
    text(s, 8.35, y + 0.08, 4.0, 0.30, l, 11, TEXT)
box(s, 6.40, 5.18, 6.38, 1.35, PANEL, RGBColor(0x1B, 0x3E, 0x64))
text(s, 6.62, 5.32, 5.9, 0.26, "Vérification indépendante", 11.5, CYAN, True)
picture_fit(s, SHOTS / "elasticsearch_sync_check.png", 6.58, 5.62, 6.0, 0.76)
footer(s, 10)
register(10, "Communication MongoDB → Elasticsearch", "0:45",
    "La communication entre les deux bases est assurée par un script Python, pas par Logstash. Il lit "
    "les commandes enrichies, applique une liste blanche de champs, valide les coordonnées, puis envoie "
    "les documents par lots de cinq cents. Chaque document reçoit comme identifiant l’order_id, ce qui "
    "permet de relancer la synchronisation sans doublon. Le rapport réel indique 99 441 opérations "
    "réussies, zéro échec et in_sync à true ; j’ai aussi rejoué la vérification depuis le shell.")

# ===========================================================================
# SLIDE 11 — Requêtes MongoDB
# ===========================================================================
s = new_slide()
header(s, 11, "10 · Requêtes", "Requêtes MongoDB", "10 requêtes simples + 10 agrégations avancées · 0 erreur à l’exécution")
box(s, 0.55, 1.70, 5.95, 4.95, PANEL, CYAN_DARK)
text(s, 0.78, 1.88, 5.5, 0.30, "SIMPLES — find, projection, filtres", 12.5, CYAN, True)
simple = ["Dernières commandes (sort + limit)", "Commandes livrées / annulées",
          "Montant supérieur à 500 R$ ($gte)", "Commandes sur une période (datetime)",
          "Commandes d’un client", "Produits d’une catégorie ($regex)",
          "Avis de score ≤ 2 ($lte)", "Commandes par État",
          "Projection + tri composé", "Pagination skip / limit"]
for i, item in enumerate(simple):
    y = 2.32 + i * 0.39
    text(s, 0.80, y, 0.36, 0.26, f"{i+1:02d}", 10, CYAN_DARK, True)
    text(s, 1.18, y, 5.05, 0.28, item, 10.8, TEXT)
box(s, 6.75, 1.70, 6.03, 4.95, PANEL, BLUE)
text(s, 6.98, 1.88, 5.5, 0.30, "AVANCÉES — pipelines d’agrégation", 12.5, BLUE, True)
adv = ["CA par mois ($dateToString)", "Top catégories ($unwind + $sum)",
       "Commandes par État ($addToSet)", "Panier moyen : avg / min / max",
       "Distribution des paiements", "Performance vendeurs ($lookup)",
       "Analyse des délais ($bucket)", "Distribution des avis",
       "Meilleurs clients (lifetime value)", "Évolution avec $facet"]
for i, item in enumerate(adv):
    y = 2.32 + i * 0.39
    text(s, 7.00, y, 0.36, 0.26, f"{i+1:02d}", 10, BLUE, True)
    text(s, 7.38, y, 5.10, 0.28, item, 10.8, TEXT)
code_block(s, 0.55, 6.05, 12.23, 0.90,
           ['db.orders.aggregate([{"$match": {"order_status": "delivered"}},',
            '  {"$group": {"_id": {"$dateToString": {"format": "%Y-%m", "date": "$order_purchase_timestamp"}}, "ca": {"$sum": "$total_order_value"}}}, {"$sort": {"ca": -1}}])'],
           "Extrait réel — src/mongodb/aggregations.py", 9.5)
footer(s, 11)
register(11, "Requêtes MongoDB", "0:45",
    "J’ai écrit dix requêtes simples : find avec projection, filtres exacts, comparaisons, recherche par "
    "client, par catégorie ou par période. Les dix requêtes avancées utilisent des pipelines : CA mensuel, "
    "top catégories, panier moyen, paiements, vendeurs avec lookup, buckets de retard, avis et facet. "
    "Les deux listes sont exécutées par des modules Python et aussi fournies en miroir mongosh. "
    "Les vingt blocs ont été exécutés sur les données réelles sans erreur. Le point délicat corrigé "
    "était le calcul du chiffre d’affaires vendeur, qui comptait deux fois les commandes multi-vendeurs.")

# ===========================================================================
# SLIDE 12 — Requêtes Elasticsearch
# ===========================================================================
s = new_slide()
header(s, 12, "11 · Requêtes", "Requêtes Elasticsearch Query DSL", "10 simples + 10 avancées · même jeu de données, autre moteur")
techs = ["match_all", "term", "match", "range", "exists", "bool",
         "filter", "nested", "terms agg", "date_histogram", "cardinality", "reverse_nested"]
for i, t in enumerate(techs):
    chip(s, 0.55 + (i % 6) * 2.06, 1.72 + (i // 6) * 0.58, 1.90, 0.44, t,
         CYAN if i < 6 else BLUE, 10.5)
code_block(s, 0.55, 3.05, 7.25, 2.85, [
    'GET ecommerce_orders/_search',
    '{ "size": 0,',
    '  "query": { "term": { "order_status": "delivered" } },',
    '  "aggs": { "par_mois": {',
    '      "date_histogram": {"field": "order_purchase_timestamp",',
    '                         "calendar_interval": "month"},',
    '      "aggs": {"ca": {"sum": {"field": "total_order_value"}}} } } }',
], "Extrait réel — queries/elasticsearch_advanced_queries.json", 10)
code_block(s, 8.05, 3.05, 4.73, 2.85, [
    '{ "query": {',
    '   "bool": {',
    '    "must": [{"term": {"order_status":',
    '              "delivered"}}],',
    '    "filter": [{"range": {',
    '      "total_order_value": {"gte": 500}}}]',
    '   } } }',
], "Bool + filter — requête simple n°6", 9.5)
box(s, 0.55, 6.12, 12.23, 0.78, PANEL_2, CYAN_DARK)
text(s, 0.78, 6.24, 11.7, 0.50,
     "MongoDB : document métier + agrégations de pipeline.   Elasticsearch : recherche, filtres non scorés "
     "et agrégations distribuées pour Kibana.", 11.3, TEXT)
footer(s, 12)
register(12, "Requêtes Elasticsearch", "0:40",
    "Les requêtes Elasticsearch sont stockées au format JSON et exécutées par un module Python. Les "
    "simples couvrent match, term, range, exists, bool et la pagination ; les avancées utilisent les "
    "agrégations : par mois, par catégorie avec nested, par État, statistiques, top produits, vendeurs "
    "avec reverse_nested, paiements, délais et avis. La différence avec MongoDB est importante : MongoDB "
    "gère le document métier et les pipelines, Elasticsearch est optimisé pour la recherche et les "
    "agrégations rapides qui alimentent Kibana.")

# ===========================================================================
# SLIDE 13 — Dashboard Kibana
# ===========================================================================
s = new_slide()
header(s, 13, "12 · Visualisation", "Dashboard Kibana", "E-COMMERCE BUSINESS ANALYTICS · 14 panneaux · 5 types de graphiques")
box(s, 0.55, 1.68, 4.55, 5.10, PANEL, RGBColor(0x1B, 0x3E, 0x64))
picture_fit(s, SHOTS / "kibana_dashboard.png", 0.68, 1.78, 4.30, 4.90)
kpi(s, 5.35, 1.70, 3.55, 1.05, "13 591 643,7", "Total Revenue (R$)", CYAN)
kpi(s, 9.10, 1.70, 3.68, 1.05, "99 441", "Total Orders", GREEN)
kpi(s, 5.35, 2.90, 3.55, 1.05, "136,68", "Average Order Value (R$)", AMBER)
kpi(s, 9.10, 2.90, 3.68, 1.05, "14 / 5", "panneaux / types de graphiques", BLUE)
box(s, 5.35, 4.10, 7.43, 2.68, PANEL_2, BLUE, True, 1.3)
text(s, 5.58, 4.26, 6.95, 0.30, "Visualisations réellement disponibles", 12.5, BLUE, True)
text(s, 5.58, 4.66, 6.95, 1.95,
     "metric  ·  Total Revenue, Total Orders, Average Order Value\n"
     "line  ·  Revenue Evolution Over Time, Monthly Order Trends\n"
     "bar  ·  statuts, catégories, États, paiements, retards, avis, top produits\n"
     "pie  ·  Orders by Status (Donut)\n"
     "table  ·  Revenue by Category (Table)\n"
     "1 data view · 3 recherches sauvegardées · vérifié par API et navigateur",
     10.4, TEXT, line_spacing=1.16)
footer(s, 13)
register(13, "Dashboard Kibana", "0:50",
    "Le dashboard s’appelle E-COMMERCE BUSINESS ANALYTICS. Il contient quatorze panneaux et cinq types "
    "de graphiques : les indicateurs de revenu, commandes et panier moyen, les courbes d’évolution, les "
    "barres catégorielles, un donut des statuts et un tableau du chiffre d’affaires par catégorie. "
    "La capture affichée est réelle : elle provient du navigateur connecté à Kibana. J’ai "
    "vérifié qu’aucun panneau ne reste en chargement et que les valeurs affichées viennent bien des "
    "99 441 documents Elasticsearch. Les trois indicateurs principaux sont 13 591 643,7 de revenu, "
    "99 441 commandes et 136,68 de panier moyen.")

# ===========================================================================
# SLIDE 14 — Analyse et interprétation
# ===========================================================================
s = new_slide()
header(s, 14, "13 · Analyse", "Analyse et interprétation", "Observations calculées sur le dataset Olist réel — aucune valeur simulée")
obs = [
    ("Pic d’activité", "2017-11 : 987 765,37 R$ et 7 289 commandes livrées.",
     "Le graphique temporel montre un pic net en novembre 2017.", CYAN),
    ("Catégorie dominante", "health_beauty : 1 233 131,72 R$ et 9 465 articles.",
     "Le top catégories identifie les lignes les plus contributrices.", GREEN),
    ("Concentration géographique", "SP : 41 746 commandes, devant RJ (12 852) et MG (11 635).",
     "Le graphique des États confirme la domination de São Paulo.", BLUE),
    ("Moyens de paiement", "credit_card : 76 505 commandes, boleto : 19 784.",
     "La répartition explique le parcours de paiement dominant.", AMBER),
    ("Délais de livraison", "6 535 retards sur 96 476 commandes livrées datées, soit 6,77 %.",
     "Le graphique sépare les livraisons à l’heure et en retard.", CYAN),
    ("Satisfaction", "56 762 notes maximales sur 98 167 avis ; moyenne 4,09 / 5.",
     "La distribution des notes montre une forte satisfaction.", GREEN),
]
for i, (t, v, meaning, col) in enumerate(obs):
    x = 0.55 + (i % 3) * 4.13
    y = 1.70 + (i // 3) * 2.52
    box(s, x, y, 3.95, 2.28, PANEL, RGBColor(0x1B, 0x3E, 0x64))
    text(s, x + 0.18, y + 0.14, 3.6, 0.30, t, 13, col, True)
    text(s, x + 0.18, y + 0.54, 3.58, 0.78, v, 11.2, TEXT, True, line_spacing=1.12)
    ln = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x + 0.18), Inches(y + 1.40), Inches(3.58), Inches(0.014))
    ln.fill.solid(); ln.fill.fore_color.rgb = CYAN_DARK; ln.line.fill.background()
    text(s, x + 0.18, y + 1.52, 3.58, 0.60, meaning, 10.2, MUTED)
text(s, 0.58, 6.76, 12.0, 0.26,
     "Définitions : CA livré = somme des prix des commandes « delivered » ; retard = date livrée − date estimée > 0.", 9.8, MUTED)
footer(s, 14)
register(14, "Analyse et interprétation", "0:50",
    "Ces chiffres ont été recalculés depuis les données réelles. Le pic mensuel est novembre 2017 avec "
    "987 765,37 reais et 7 289 commandes livrées. La catégorie health_beauty arrive en tête du chiffre "
    "d’affaires avec 1 233 131,72 reais. São Paulo concentre 41 746 commandes. Le paiement par carte de "
    "crédit domine avec 76 505 commandes. Sur les 96 476 commandes livrées datées, 6 535 sont en retard, "
    "soit 6,77 pour cent. Enfin, la note maximale représente 56 762 avis sur 98 167, pour une moyenne "
    "de 4,09 sur 5. Chaque graphique répond donc à une question métier précise.")

# ===========================================================================
# SLIDE 15 — Difficultés et solutions
# ===========================================================================
s = new_slide()
header(s, 15, "14 · Retour d’expérience", "Difficultés et solutions", "Les problèmes réellement rencontrés et leur correction vérifiée")
pairs = [
    ("Qualité des données", "814 avis en doublon, 40 géolocations hors bornes.",
     "Clés de dédup et validation des bornes lat/lon."),
    ("Modélisation", "CA vendeur double-compté sur 1 278 commandes multi-vendeurs.",
     "Somme de products.price par article + products.seller_id."),
    ("Versions", "Client Python 8.13.2 face au serveur 8.13.4.",
     "Plage >=8.13,<8.14 respectée, aucune erreur observée."),
    ("Connexion des services", "Kibana peut démarrer avant Elasticsearch.",
     "depends_on service_healthy + healthchecks des 3 services."),
    ("Transfert ETL", "Bulk silencieux et rapport d’import ambigu.",
     "yield_ok=True, comptage succès/échecs, in_sync booléen."),
    ("Docker & Kibana", "Port 27017 occupé ; seulement 3 types de graphiques.",
     "MONGO_PORT=27018 ; ajout des graphiques pie et table."),
]
for i, (problem, detail, solution) in enumerate(pairs):
    y = 1.68 + i * 0.87
    box(s, 0.55, y, 5.90, 0.74, PANEL, RGBColor(0x6B, 0x35, 0x45))
    text(s, 0.72, y + 0.08, 5.5, 0.24, problem, 11.8, RGBColor(0xFF, 0x8A, 0xA0), True)
    text(s, 0.72, y + 0.36, 5.5, 0.30, detail, 10, TEXT)
    arrow(s, 6.53, y + 0.26, 0.30, 0.20, CYAN)
    box(s, 6.95, y, 5.83, 0.74, PANEL, RGBColor(0x1E, 0x5A, 0x50))
    text(s, 7.12, y + 0.08, 5.45, 0.24, "Solution vérifiée", 11.8, GREEN, True)
    text(s, 7.12, y + 0.36, 5.45, 0.30, solution, 10, TEXT)
footer(s, 15)
register(15, "Difficultés et solutions", "0:30",
    "J’ai rencontré six difficultés concrètes. Les données contenaient des avis dupliqués et des "
    "coordonnées hors bornes. Le premier calcul du chiffre d’affaires vendeur comptait deux fois les "
    "commandes avec plusieurs vendeurs. Il a fallu gérer la différence de patch entre le client et le "
    "serveur Elasticsearch, l’ordre de démarrage des conteneurs, le silence du bulk et le conflit sur "
    "le port 27017. Chaque fois, la solution a été appliquée dans le code puis vérifiée par une commande "
    "ou une API.")

# ===========================================================================
# SLIDE 16 — Limites et perspectives
# ===========================================================================
s = new_slide()
header(s, 16, "15 · Limites et perspectives", "Limites et perspectives", "Ce qui est fait aujourd’hui / ce qui reste à faire")
box(s, 0.55, 1.72, 5.95, 4.95, PANEL, GREEN, True, 1.5)
text(s, 0.80, 1.92, 5.5, 0.32, "RÉALISÉ ET VÉRIFIÉ", 13, GREEN, True)
done = [
    "Import idempotent des 5 collections MongoDB",
    "18 index nommés et 20 requêtes par moteur",
    "Synchronisation complète et vérifiée (in_sync: true)",
    "Dashboard 14 panneaux / 5 types de graphiques",
    "Docker Compose + script tout-en-un + 16 tests",
]
for i, item in enumerate(done):
    y = 2.42 + i * 0.78
    chip(s, 0.80, y, 0.34, 0.34, "✓", GREEN, 12)
    text(s, 1.28, y + 0.02, 4.95, 0.60, item, 11.3, TEXT)
box(s, 6.78, 1.72, 6.00, 4.95, PANEL, BLUE, True, 1.5)
text(s, 7.03, 1.92, 5.5, 0.32, "PERSPECTIVES FUTURES", 13, BLUE, True)
future = [
    "Synchronisation incrémentale plutôt que complète",
    "Optimisation des index et du temps de réponse",
    "Intégration continue et tests du rendu Kibana",
    "Nouvelles sources : API, catalogue, données temps réel",
    "Prédiction des retards et détection d’anomalies",
]
for i, item in enumerate(future):
    y = 2.42 + i * 0.78
    chip(s, 7.03, y, 0.34, 0.34, str(i + 1), BLUE, 11)
    text(s, 7.51, y + 0.02, 4.95, 0.60, item, 11.3, TEXT)
text(s, 0.58, 6.78, 12.0, 0.24,
     "Limite actuelle assumée : sécurité désactivée en local (non-production) ; buckets vides après octobre 2018.", 9.8, MUTED)
footer(s, 16)
register(16, "Limites et perspectives", "0:25",
    "Je distingue clairement ce qui est réalisé de ce qui est envisagé. À gauche : l’import idempotent, "
    "les dix-huit index, les requêtes, la synchronisation vérifiée, le dashboard et les tests. À droite : "
    "une synchronisation incrémentale, l’optimisation des performances, l’automatisation des tests de "
    "rendu, de nouvelles sources et des analyses prédictives. Cassandra n’a pas été retenu ici, car le "
    "cahier des charges demande de choisir une seule architecture.")

# ===========================================================================
# SLIDE 17 — Conclusion
# ===========================================================================
s = new_slide()
header(s, 17, "16 · Conclusion", "Conclusion", "Tous les objectifs du cahier des charges sont atteints")
box(s, 0.55, 1.70, 12.23, 0.86, PANEL_2, GREEN, True, 1.4)
text(s, 0.82, 1.88, 11.7, 0.46,
     "Dataset réel → MongoDB → Elasticsearch → Kibana : un pipeline complet, reproductible et vérifié.",
     14, TEXT, True, PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
contrib = [
    ("MongoDB", "Document enrichi, 18 index, agrégations.", GREEN, "mongodb"),
    ("Elasticsearch", "Recherche DSL, mapping strict, bulk.", AMBER, "elasticsearch"),
    ("Kibana", "14 panneaux, 5 types, valeurs réelles.", BLUE, "kibana"),
    ("Docker", "3 services healthy, volumes, réseau commun.", CYAN, "docker"),
]
for i, (t, b, col, logoname) in enumerate(contrib):
    x = 0.55 + i * 3.12
    box(s, x, 2.90, 2.95, 2.10, PANEL, col, True, 1.3)
    logo(s, logoname, x + 0.18, 3.08, 0.56)
    text(s, x + 0.18, 3.78, 2.6, 0.32, t, 14, col, True)
    text(s, x + 0.18, 4.18, 2.6, 0.66, b, 10.8, TEXT)
box(s, 0.55, 5.32, 12.23, 1.30, PANEL, CYAN_DARK)
text(s, 0.82, 5.50, 11.7, 0.30, "Compétences acquises", 13, CYAN, True)
text(s, 0.82, 5.88, 11.7, 0.60,
     "Modélisation NoSQL · nettoyage pandas · Elasticsearch Query DSL · agrégations · "
     "Docker Compose · automatisation · esprit critique sur la vérification des résultats.", 11.5, TEXT)
footer(s, 17)
register(17, "Conclusion", "0:25",
    "Pour conclure, les sept exigences du cahier des charges sont couvertes et vérifiées. MongoDB apporte "
    "la souplesse du document, Elasticsearch la puissance de recherche et d’agrégation, Kibana la "
    "restitution visuelle et Docker la reproductibilité. Ce projet m’a permis de pratiquer la "
    "modélisation NoSQL, le nettoyage de données, les requêtes DSL, l’automatisation et surtout la "
    "vérification systématique des résultats avant de les présenter.")

# ===========================================================================
# SLIDE 18 — Merci
# ===========================================================================
s = new_slide()
ln = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5.55), Inches(2.05), Inches(2.2), Inches(0.05))
ln.fill.solid(); ln.fill.fore_color.rgb = CYAN; ln.line.fill.background()
text(s, 1.0, 2.35, 11.33, 0.95, "Merci pour votre attention.", 38, TEXT, True, PP_ALIGN.CENTER)
text(s, 1.0, 3.45, 11.33, 0.50, "Questions et discussion.", 20, CYAN, False, PP_ALIGN.CENTER)
for i, name in enumerate(("mongodb", "elasticsearch", "kibana", "docker")):
    logo(s, name, 5.05 + i * 0.82, 4.45, 0.52)
text(s, 1.0, 5.45, 11.33, 0.30, "NoSQL E-Commerce Analytics Platform  ·  IRM-2  ·  2026-2027", 11, MUTED, False, PP_ALIGN.CENTER)
footer(s, 18)
register(18, "Merci", "0:10",
    "Je vous remercie pour votre attention et je suis prêt à répondre à vos questions, notamment sur "
    "les choix de modélisation, le transfert MongoDB vers Elasticsearch ou la construction du dashboard.")


# ---------------------------------------------------------------------------
# Écriture des livrables
# ---------------------------------------------------------------------------
def write_script() -> None:
    total = sum(int(m["timing"].split(":")[0]) * 60 + int(m["timing"].split(":")[1])
                for m in SLIDE_META)
    lines = [
        "# Script de soutenance — NoSQL E-Commerce Analytics Platform",
        "",
        "Durée cible : **10 minutes** (durée cumulée des notes : "
        f"{total // 60} min {total % 60:02d} s).",
        "",
        "Ces notes reprennent exactement les notes intégrées au fichier PPTX. Elles sont écrites pour "
        "être dites naturellement, sans lire les diapositives mot pour mot. Les chiffres cités ont été "
        "vérifiés sur la stack locale le 25 novembre 2026.",
        "",
    ]
    for m in SLIDE_META:
        lines += [f"## Diapositive {m['num']} — {m['title']}", "",
                  f"*Temps indicatif : {m['timing']}*", "", m["notes"], ""]
    lines += [
        "## Règles à respecter pendant la démonstration", "",
        "- Ouvrir le dashboard depuis <http://localhost:5601> → **Dashboards** → "
        "**E-COMMERCE BUSINESS ANALYTICS**.",
        "- Ne citer que les valeurs produites par les commandes du projet : `pipeline_report.json`, "
        "`verify_sync()` et l’API Saved Objects.",
        "- Si les CSV Olist sont absents, la validation échoue explicitement : ne jamais présenter de "
        "chiffres simulés.",
        "- Le `mongod.exe` local sur 27017 ne doit pas être arrêté ; la stack utilise 27018.",
        "",
    ]
    SCRIPT_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    assert len(prs.slides) == 18, len(prs.slides)
    for i, meta in enumerate(SLIDE_META, start=1):
        slide = prs.slides[i - 1]
        slide.notes_slide.notes_text_frame.text = meta["notes"]
        assert i == meta["num"]
    prs.save(PPTX_PATH)
    write_script()
    print(f"PPTX : {PPTX_PATH} ({len(prs.slides)} diapositives)")
    print(f"Script : {SCRIPT_PATH}")


if __name__ == "__main__":
    main()
