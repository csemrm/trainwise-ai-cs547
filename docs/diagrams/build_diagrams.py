"""Build the architecture and ER diagrams as vector SVG pages and print them to one PDF with headless Chrome.

Usage: python docs/diagrams/build_diagrams.py        (needs Google Chrome; writes into docs/diagrams/)
Outputs: trainwise-diagrams.pdf, page-*.svg (for slides), trainwise-diagrams.html (the print source).
The diagrams are drawn with hand-placed coordinates, so edit the layout here, not in a tool.
"""
import html
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
W, H = 1100, 850

INK, MUTED, PAPER, CARD, LINE = "#1B2430", "#5D6773", "#F6F4EF", "#FFFDF9", "#C9C3B5"
SLATE, TEAL, AMBER, BLUE = "#16212E", "#0B6B5D", "#D9822B", "#2F5D9B"
SANS = "Helvetica, Arial, sans-serif"
MONO = "Menlo, Courier New, monospace"


def esc(s):
    return html.escape(str(s), quote=True)


class Page:
    def __init__(self, title, subtitle, number, total):
        self.parts = []
        self.rect(0, 0, W, H, PAPER, None, rx=0)
        self.text(40, 46, title, 28, 700, INK)
        self.text(40, 70, subtitle, 14, 400, MUTED)
        self.line(40, 82, W - 40, 82, LINE, 1)
        self.text(40, H - 18, "TrainWise AI · CS 547 Advanced Database Systems · Group 2", 11, 400, MUTED)
        self.text(W - 40, H - 18, f"{number} / {total}", 11, 400, MUTED, anchor="end")

    def add(self, s):
        self.parts.append(s)

    def rect(self, x, y, w, h, fill=CARD, stroke=LINE, rx=10, dash=None, sw=1.5):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"{st}{d}/>')

    def text(self, x, y, s, size=14, weight=400, fill=INK, anchor="start", font=SANS):
        s = str(s)
        s = "\u00a0" * (len(s) - len(s.lstrip(" "))) + s.lstrip(" ")  # SVG collapses leading spaces; keep indents
        self.add(f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
                 f'fill="{fill}" text-anchor="{anchor}">{esc(s)}</text>')

    def lines(self, x, y, items, size=13, gap=19, fill=INK, anchor="start", font=SANS, weight=400):
        for i, s in enumerate(items):
            self.text(x, y + i * gap, s, size, weight, fill, anchor, font)

    def line(self, x1, y1, x2, y2, color=INK, sw=2, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{sw}"{d}/>')

    def path(self, d, color=INK, sw=2, arrow=True, dash=None, both=False):
        a = ' marker-end="url(#arrow)"' if arrow else ""
        b = ' marker-start="url(#arrow-start)"' if both else ""
        dd = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}"{a}{b}{dd}/>')

    def card(self, x, y, w, h, title, body=(), accent=TEAL, size=13, title_size=15, mono=False):
        self.rect(x, y, w, h, CARD, LINE)
        self.add(f'<path d="M{x},{y + 10} a10,10 0 0 1 10,-10 h{w - 20} a10,10 0 0 1 10,10 v22 h-{w} z" fill="{accent}"/>')
        self.text(x + 14, y + 22, title, title_size, 700, "#FFFFFF")
        self.lines(x + 14, y + 52, body, size, 19, INK, font=MONO if mono else SANS)

    def svg(self):
        defs = (f'<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                f'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker>'
                f'<marker id="arrow-start" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="7" markerHeight="7" '
                f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker></defs>')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
                f'{defs}{"".join(self.parts)}</svg>')


# ----------------------------------------------------------------------------------------------- page 1
def architecture(n, total):
    p = Page("System architecture", "One set of retrieval and answer services behind every client", n, total)
    for x, label in ((30, "SOURCES AND INGESTION"), (290, "STORAGE"), (580, "SERVICES")):
        p.text(x, 120, label, 12, 700, MUTED)
    p.card(30, 170, 200, 130, "11 AWS PDFs", ["public AWS documents", "corpus/raw (git-ignored)", "MANIFEST: URLs + SHA-256", "download.sh verifies hashes"], SLATE, 12)
    p.path("M130,300 V340", INK)
    p.card(30, 340, 200, 280, "Ingestion", ["1  Extract and clean", "    headers, footers, ligatures", "2  Chunk (≤ 450 tokens)", "    sentence-aware, one page", "3  Load to PostgreSQL", "    1 transaction / document", "    skip if SHA-256 unchanged", "4  Embed and index", "    only new / changed chunks", "CLI or admin page"], TEAL, 12)
    p.card(290, 170, 230, 230, "PostgreSQL 16", ["metadata, search, logs", "documents · document_chunks", "topics · document_topics", "questions · retrieval_results", "evaluation_results", "GIN full-text index (keyword)"], BLUE, 12)
    p.card(290, 430, 230, 190, "ChromaDB", ["vectors keyed by vector_id", "cosine similarity", "one collection per", "embedding model", "named Docker volume"], BLUE, 12)
    p.path("M230,372 H290", INK)
    p.text(236, 364, "rows", 11, 400, MUTED)
    p.path("M230,520 H290", INK)
    p.text(234, 512, "vectors", 11, 400, MUTED)
    p.card(580, 170, 480, 160, "Retrieval services", ["keyword  PostgreSQL full-text, ranked by ts_rank_cd", "vector   embed the query, ChromaDB cosine, join PostgreSQL", "hybrid   keyword + vector fused (reciprocal rank)", "documents: get_document, list_documents", "one batched embedding call per question, cached"], TEAL, 13)
    p.path("M520,235 H580", INK, both=True)
    p.path("M522,455 H552 V305 H580", INK)
    p.path("M820,330 V370", INK)
    p.card(580, 370, 480, 270, "RAG pipeline (answers)", ["0  Clarify: no subject (\"How much does it cost?\") is asked back", "1  Parse options (A. B. C.), rewrite long questions", "2  Search (stem + each option), up to 20 passages", "3  Generate: strict JSON answer, quotes, chosen option", "4  Check citations against the supplied passages", "5  Check each quote occurs on the cited page (in code)", "6  Support check: independent second model call", "7  Answer with exact quotes, or withhold with a reason", "8  Log question, passages and cited flags"], AMBER, 13)
    p.path("M580,615 H538 V386 H522", INK, dash="6 4")
    p.text(546, 520, "log", 11, 400, MUTED)
    p.rect(830, 92, 230, 52, "#FFFFFF", LINE, dash="6 4")
    p.text(945, 114, "OpenAI API (external)", 13, 700, INK, "middle")
    p.text(945, 134, "embeddings · chat models", 12, 400, MUTED, "middle")
    p.path("M1020,144 V170", INK, both=True)
    p.path("M1062,118 H1082 V500 H1062", INK, both=True)
    p.add(f'<text transform="translate(1094,330) rotate(90)" font-family="{SANS}" font-size="11" fill="{MUTED}">rewrite · generate · verify</text>')
    p.text(30, 668, "CLIENTS", 12, 700, MUTED)
    p.card(290, 680, 240, 112, "Streamlit UI", ["http://localhost:8501", "answers, exact quotes, pages", "admin page (opt-in)"], SLATE, 12, 14)
    p.card(555, 680, 250, 112, "MCP server (stdio)", ["search_documents", "get_document, list_documents", "for Claude Code and others"], SLATE, 12, 14)
    p.card(830, 680, 230, 112, "Evaluation runner", ["2 question sets, repeats", "metrics, grading sheets", "chunk-size experiment"], SLATE, 12, 14)
    p.line(410, 680, 410, 662, INK, 2)
    p.line(410, 662, 945, 662, INK, 2)
    p.line(680, 680, 680, 662, INK, 2)
    p.line(945, 680, 945, 662, INK, 2)
    p.path("M820,662 V642", INK)
    p.text(30, 700, "all three clients call the", 12, 400, MUTED)
    p.text(30, 717, "same retrieval and RAG", 12, 400, MUTED)
    p.text(30, 734, "code in rag/ and retrieval/", 12, 400, MUTED)
    p.text(30, 812, "Runs under Docker Compose: postgres, app (UI), mcp (on demand). Ports bound to 127.0.0.1. Solid arrow: data flow. Dashed: logging.", 11, 400, MUTED)
    return p


# ----------------------------------------------------------------------------------------------- page 2
def step(p, x, y, w, h, num, title, body, color=TEAL):
    p.rect(x, y, w, h, CARD, LINE)
    p.add(f'<circle cx="{x + 24}" cy="{y + 26}" r="14" fill="{color}"/>')
    p.text(x + 24, y + 31, num, 14, 700, "#FFFFFF", "middle")
    p.text(x + 46, y + 31, title, 14, 700, INK)
    p.lines(x + 14, y + 58, body, 12, 16, MUTED)


def flows(n, total):
    p = Page("Request flows", "How documents get in, and how a question is answered", n, total)
    p.text(40, 118, "1  Ingestion (python -m ingestion.load, then ingestion.index)", 16, 700, INK)
    xs = [40, 253, 466, 679, 892]
    items = [("1", "Download", ["corpus/download.sh", "hash-checked PDFs"]),
             ("2", "Extract, clean", ["PyMuPDF text per page", "strip headers, footers", "fix ligatures"]),
             ("3", "Chunk", ["sentence-aware", "≤ 450 tokens", "never crosses a page"]),
             ("4", "Load", ["PostgreSQL", "1 transaction/document", "unchanged hash: skip"]),
             ("5", "Embed, index", ["OpenAI embeddings", "ChromaDB vectors", "only new / changed"])]
    for x, (num, title, body) in zip(xs, items, strict=True):
        step(p, x, 135, 168, 120, num, title, body, TEAL)
    for x in xs[:-1]:
        p.path(f"M{x + 168},195 H{x + 213}", INK)
    p.text(40, 310, "2  Answering a question", 16, 700, INK)
    row1 = [("0", "Clarify", ["pronoun-only question", "asked back, nothing", "searched or paid for"], SLATE),
            ("1", "Search", ["keyword, vector or hybrid", "multiple choice: stem +", "each option, 1 embed call"], TEAL),
            ("2", "Generate", ["strict JSON: answer,", "used sources, exact", "quotes, chosen option"], AMBER),
            ("3", "Check citations", ["every [S#] label must", "match a supplied", "passage"], AMBER),
            ("4", "Check quotes", ["words must occur, in", "order, on the cited", "page (done in code)"], AMBER)]
    for x, (num, title, body, c) in zip(xs, row1, strict=True):
        step(p, x, 327, 168, 120, num, title, body, c)
    for x in xs[:-1]:
        p.path(f"M{x + 168},387 H{x + 213}", INK)
    p.path("M976,447 V472 H124 V497", INK)
    row2 = [("5", "Support check", ["independent second", "model call: do the", "passages support it?"], AMBER),
            ("6", "Decide", ["all gates pass: answer", "any fails: fixed", "\"not enough information\""], BLUE),
            ("7", "Log", ["question, answer,", "passages, cited flags", "one transaction"], TEAL),
            ("8", "Show", ["plain text answer", "exact quotes + pages", "verification, latency"], SLATE)]
    for x, (num, title, body, c) in zip(xs[:4], row2, strict=True):
        step(p, x, 497, 168, 120, num, title, body, c)
    for x in xs[:3]:
        p.path(f"M{x + 168},557 H{x + 213}", INK)
    p.rect(892, 497, 168, 300, CARD, LINE)
    p.text(906, 522, "Why an answer is", 13, 700, INK)
    p.text(906, 540, "withheld", 13, 700, INK)
    p.lines(906, 566, ["no_passages", "needs_clarification", "model_insufficient", "no_valid_citation", "no_verified_quote", "verification_failed", "invalid_choice"], 11, 18, MUTED, font=MONO)
    p.rect(40, 645, 810, 152, CARD, LINE)
    p.text(56, 672, "What these flows guarantee", 14, 700, INK)
    p.lines(56, 698, ["•  An answer is shown only if its quotes exist on the cited page and an independent check agrees.",
                      "•  Re-running ingestion never duplicates chunks or vectors (unique keys, content hashes, text hashes).",
                      "•  A failed document load rolls back completely and leaves earlier data untouched.",
                      "•  Passage text is untrusted data: escaped in prompts, never rendered as markdown.",
                      "•  Clients differ only in presentation; they all use the same services."], 12.5, 20, MUTED)
    return p


# ----------------------------------------------------------------------------------------------- ERD helpers
ROW, HEAD, TW = 24, 30, 260


def table(p, x, y, name, rows, accent=BLUE):
    h = HEAD + ROW * len(rows)
    p.rect(x, y, TW, h, CARD, LINE, rx=8)
    p.add(f'<path d="M{x},{y + 8} a8,8 0 0 1 8,-8 h{TW - 16} a8,8 0 0 1 8,8 v{HEAD - 8} h-{TW} z" fill="{accent}"/>')
    p.text(x + 12, y + 20, name, 14, 700, "#FFFFFF", font=MONO)
    for i, (col, typ, flags) in enumerate(rows):
        ry = y + HEAD + i * ROW
        if i:
            p.line(x, ry, x + TW, ry, "#E6E1D5", 1)
        bx = x + 8
        for flag in flags:
            color = {"PK": AMBER, "FK": TEAL, "UQ": BLUE, "CK": "#7A5C99"}.get(flag, MUTED)
            p.rect(bx, ry + 5, 22, 14, color, None, rx=3)
            p.text(bx + 11, ry + 16, flag, 8.5, 700, "#FFFFFF", "middle")
            bx += 25
        p.text(x + 8 + 25 * 2 + 4, ry + 17, col, 12.5, 600 if "PK" in flags else 400, INK, font=MONO)
        p.text(x + TW - 8, ry + 17, typ, 11, 400, MUTED, "end")


def one_end(p, px, py, dx, dy):
    """Two ticks ('exactly one') at the parent end; (dx,dy) is the unit vector along the line, away from the parent."""
    nx, ny = -dy, dx
    for t in (12, 18):
        cx, cy = px + dx * t, py + dy * t
        p.line(cx + nx * 7, cy + ny * 7, cx - nx * 7, cy - ny * 7, INK, 2)


def many_end(p, cx, cy, dx, dy):
    """Crow's foot at the child end; (dx,dy) is the unit vector along the line, away from the child."""
    nx, ny = -dy, dx
    bx, by = cx + dx * 15, cy + dy * 15
    for s in (-1, 0, 1):
        p.line(bx, by, cx + nx * 9 * s, cy + ny * 9 * s, INK, 2)


def relation(p, parent, child, label, label_xy):
    (px, py), (cx, cy) = parent, child
    p.line(px, py, cx, cy, INK, 2)
    length = max(abs(cx - px), abs(cy - py))
    dx, dy = (cx - px) / length, (cy - py) / length
    one_end(p, px, py, dx, dy)
    many_end(p, cx, cy, -dx, -dy)
    p.text(label_xy[0], label_xy[1], label, 10.5, 600, MUTED, "middle")


def erd(n, total):
    p = Page("Entity-relationship diagram (physical)", "PostgreSQL tables, keys and relationships. Crow's foot: one (two ticks) to many (three prongs)", n, total)
    table(p, 70, 110, "topics", [("topic_id", "serial", ["PK"]), ("topic_code", "text", ["UQ"]), ("title", "text", []), ("category", "text", [])])
    table(p, 420, 110, "document_topics", [("document_id", "int", ["PK", "FK"]), ("topic_id", "int", ["PK", "FK"])])
    table(p, 770, 110, "documents", [("document_id", "serial", ["PK"]), ("title", "text", []), ("category", "text", ["CK"]), ("file_path", "text", ["UQ"]), ("version", "text", []), ("content_hash", "char(64)", []), ("ingested_at", "timestamptz", [])])
    table(p, 70, 400, "questions", [("question_id", "serial", ["PK"]), ("question_text", "text", []), ("answer_text", "text", []), ("asked_at", "timestamptz", []), ("response_ms", "int", [])])
    table(p, 420, 400, "retrieval_results", [("question_id", "int", ["PK", "FK"]), ("chunk_id", "int", ["PK", "FK"]), ("retrieval_method", "text", ["PK", "CK"]), ("rank", "int (> 0)", []), ("score", "float", []), ("cited", "boolean", [])])
    table(p, 770, 400, "document_chunks", [("chunk_id", "serial", ["PK"]), ("document_id", "int", ["FK"]), ("chunk_index", "int (>= 0)", []), ("page_number", "int", []), ("section_label", "text", []), ("text", "text", []), ("vector_id", "text", ["UQ"]), ("text_tsv", "tsvector (gen.)", [])])
    table(p, 70, 600, "evaluation_results", [("evaluation_id", "serial", ["PK"]), ("question_id", "int", ["FK"]), ("method", "text", ["CK"]), ("relevance_grade", "smallint 0-2", []), ("correctness_grade", "text", ["CK"]), ("citation_grade", "smallint 0-2", []), ("notes", "text", [])], AMBER)
    relation(p, (330, 150), (420, 150), "RESTRICT", (375, 140))
    relation(p, (770, 150), (680, 150), "CASCADE", (725, 140))
    relation(p, (900, 308), (900, 400), "CASCADE", (940, 360))
    relation(p, (770, 470), (680, 470), "CASCADE", (725, 460))
    relation(p, (330, 470), (420, 470), "CASCADE", (375, 460))
    relation(p, (200, 550), (200, 600), "CASCADE", (240, 580))
    p.rect(770, 700, 260, 76, "#FFFFFF", BLUE, dash="6 4")
    p.text(900, 726, "ChromaDB vector", 14, 700, BLUE, "middle")
    p.text(900, 746, "id = document_chunks.vector_id", 12, 400, MUTED, "middle", font=MONO)
    p.text(900, 763, "(not a table; 1 : 1 with a chunk)", 11, 400, MUTED, "middle")
    p.path("M900,622 V700", BLUE, dash="6 4", sw=2)
    p.text(70, 336, "UNIQUE (document_id, chunk_index) on document_chunks", 11, 400, MUTED, font=MONO)
    p.text(70, 354, "UNIQUE (question_id, method) on evaluation_results", 11, 400, MUTED, font=MONO)
    p.rect(420, 626, 300, 168, CARD, LINE)
    p.text(434, 650, "Legend", 13, 700, INK)
    for i, (flag, label, color) in enumerate((("PK", "primary key (composite if several)", AMBER), ("FK", "foreign key", TEAL), ("UQ", "unique constraint", BLUE), ("CK", "CHECK constraint on the column", "#7A5C99"))):
        p.rect(434, 662 + i * 21, 22, 14, color, None, rx=3)
        p.text(445, 673 + i * 21, flag, 8.5, 700, "#FFFFFF", "middle")
        p.text(464, 674 + i * 21, label, 12, 400, MUTED)
    one_end(p, 440, 756, 1, 0)
    p.line(440, 756, 478, 756, INK, 2)
    many_end(p, 478, 756, -1, 0)
    p.text(492, 760, "one to many", 12, 400, MUTED)
    p.text(434, 782, "Labels show ON DELETE behavior of the foreign key", 10.5, 400, MUTED)
    return p


# ----------------------------------------------------------------------------------------------- conceptual ERD
def entity(p, x, y, w, h, name, attrs, external=False):
    p.rect(x, y, w, h, "#FFFFFF" if external else CARD, BLUE if external else INK, rx=8, dash="6 4" if external else None, sw=2)
    p.text(x + w / 2, y + 28, name, 16, 700, INK, "middle")
    p.lines(x + w / 2, y + 50, attrs, 11.5, 15, MUTED, "middle")


def diamond(p, cx, cy, label):
    p.add(f'<polygon points="{cx},{cy - 38} {cx + 62},{cy} {cx},{cy + 38} {cx - 62},{cy}" fill="{CARD}" stroke="{TEAL}" stroke-width="2"/>')
    parts = label.split("\n")
    for i, s in enumerate(parts):
        p.text(cx, cy + 4 + (i - (len(parts) - 1) / 2) * 14, s, 11.5, 700, TEAL, "middle")


def conceptual(n, total):
    p = Page("Entity-relationship diagram (conceptual)", "What the data means, without column details. 1 = one, N or M = many", n, total)
    entity(p, 50, 170, 180, 84, "TOPIC", ["exam domain", "e.g. Security and", "Compliance"])
    entity(p, 430, 170, 180, 84, "DOCUMENT", ["one AWS PDF", "title, category,", "version, hash"])
    entity(p, 810, 170, 180, 84, "CHUNK", ["one passage on one page", "text, page, section", "vector id"])
    diamond(p, 330, 212, "covers")
    diamond(p, 710, 212, "is split\ninto")
    p.line(230, 212, 268, 212, INK, 2)
    p.line(392, 212, 430, 212, INK, 2)
    p.line(610, 212, 648, 212, INK, 2)
    p.line(772, 212, 810, 212, INK, 2)
    for x, y, s in ((244, 204, "M"), (406, 204, "N"), (624, 204, "1"), (786, 204, "N")):
        p.text(x, y, s, 14, 700, INK, "middle")
    entity(p, 880, 440, 180, 84, "VECTOR", ["ChromaDB embedding", "stored outside", "PostgreSQL"], external=True)
    diamond(p, 970, 345, "embedded\nas")
    p.line(970, 254, 970, 307, INK, 2)
    p.line(970, 383, 970, 440, INK, 2)
    p.text(982, 280, "1", 14, 700, INK)
    p.text(982, 425, "1", 14, 700, INK)
    entity(p, 430, 560, 180, 84, "QUESTION", ["asked of the system", "text, answer, latency"])
    diamond(p, 830, 600, "retrieves")
    p.line(830, 254, 830, 562, INK, 2)
    p.text(842, 282, "M", 14, 700, INK)
    p.line(610, 602, 768, 602, INK, 2)
    p.text(740, 592, "N", 14, 700, INK, "middle")
    p.rect(700, 660, 260, 92, CARD, TEAL, rx=8, dash="5 4")
    p.text(830, 682, "relationship attributes", 12, 700, TEAL, "middle")
    p.lines(830, 702, ["method (keyword, vector, hybrid)", "rank · score", "cited (used in the answer?)"], 11.5, 16, MUTED, "middle")
    p.line(830, 638, 830, 660, TEAL, 1.5, "4 3")
    entity(p, 50, 560, 180, 84, "EVALUATION", ["grades for one question", "and one method"])
    diamond(p, 320, 602, "graded\nin")
    p.line(230, 602, 258, 602, INK, 2)
    p.line(382, 602, 430, 602, INK, 2)
    p.text(244, 592, "N", 14, 700, INK, "middle")
    p.text(406, 592, "1", 14, 700, INK, "middle")
    p.rect(50, 690, 560, 92, CARD, LINE)
    p.text(64, 714, "Reading it", 13, 700, INK)
    p.lines(64, 734, ["A document has many chunks; a chunk belongs to one document. A document can cover several exam topics",
                      "and a topic is covered by several documents (a many-to-many link). Each question retrieves several chunks and a",
                      "chunk can answer several questions; the retrieval relationship carries method, rank, score and cited."], 11.5, 16, MUTED)
    return p


# ----------------------------------------------------------------------------------------------- reference page (HTML)
def reference_html():
    rows = [
        ("documents", "document_id", "none", "file_path; category CHECK (6 values)", "unique index on file_path"),
        ("document_chunks", "chunk_id", "document_id → documents (CASCADE)", "vector_id; (document_id, chunk_index); chunk_index ≥ 0; page_number > 0; text not empty", "idx_chunks_document; GIN idx_chunks_tsv on generated text_tsv"),
        ("topics", "topic_id", "none", "topic_code", "unique index on topic_code"),
        ("document_topics", "(document_id, topic_id)", "document_id → documents (CASCADE); topic_id → topics (RESTRICT)", "composite primary key", "idx_document_topics_topic"),
        ("questions", "question_id", "none", "question_text not empty; response_ms ≥ 0", "primary key"),
        ("retrieval_results", "(question_id, chunk_id, retrieval_method)", "question_id → questions (CASCADE); chunk_id → document_chunks (CASCADE)", "retrieval_method in (keyword, vector, hybrid); rank > 0", "idx_retrieval_chunk"),
        ("evaluation_results", "evaluation_id", "question_id → questions (CASCADE)", "(question_id, method); method in (keyword, vector, hybrid); relevance and citation grade 0-2; correctness in (correct, partially_correct, incorrect)", "unique index on (question_id, method)"),
    ]
    body = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in rows)
    return f"""<div class="page ref"><h1>Constraints and indexes</h1>
<p class="sub">Everything the schema enforces, from database/sql/01_schema.sql and 02_indexes.sql</p>
<table><tr><th>Table</th><th>Primary key</th><th>Foreign keys (ON DELETE)</th><th>Unique and CHECK constraints</th><th>Indexes</th></tr>{body}</table>
<h2>Normalization (third normal form)</h2>
<p>Every non-key attribute depends only on its table's key. Exam topics are stored once and linked through <code>document_topics</code>, so there are no repeating groups. Two deliberate exceptions: <code>text_tsv</code> is a generated column derived from <code>text</code> (kept for full-text speed) and <code>questions.response_ms</code> stores a measured value.</p>
<h2>Why two stores</h2>
<p>Vectors live only in ChromaDB and metadata only in PostgreSQL; <code>document_chunks.vector_id</code> (unique) is the link. A citation resolves from vector id to chunk to document, page and section, and re-indexing cannot create duplicates because <code>UNIQUE (document_id, chunk_index)</code> and the unique vector id reject them.</p>
<div class="foot"><span>TrainWise AI · CS 547 Advanced Database Systems · Group 2</span><span>5 / 5</span></div></div>"""


CSS = f"""
@page {{ size: 11in 8.5in; margin: 0; }}
html, body {{ margin: 0; padding: 0; background: #fff; }}
.page {{ width: 11in; height: 8.5in; overflow: hidden; page-break-after: always; break-after: page; position: relative; }}
.page svg {{ width: 11in; height: 8.5in; display: block; }}
.ref {{ background: {PAPER}; font-family: {SANS}; color: {INK}; box-sizing: border-box; padding: 0.4in 0.4in 0; }}
.ref h1 {{ font-size: 28px; margin: 0; }} .ref h2 {{ font-size: 16px; margin: 20px 0 4px; }}
.ref .sub {{ color: {MUTED}; font-size: 14px; margin: 4px 0 14px; padding-bottom: 12px; border-bottom: 1px solid {LINE}; }}
.ref p {{ font-size: 13px; line-height: 1.5; margin: 0; color: #3B4654; }}
.ref table {{ border-collapse: collapse; width: 100%; font-size: 11.5px; }}
.ref th {{ background: {SLATE}; color: #fff; text-align: left; padding: 7px 8px; }}
.ref td {{ padding: 7px 8px; border-bottom: 1px solid #DDD8CD; vertical-align: top; background: {CARD}; }}
.ref tr td:first-child {{ font-family: {MONO}; font-weight: 700; }}
.ref code {{ font-family: {MONO}; font-size: 12px; }}
.foot {{ position: absolute; left: 0.4in; right: 0.4in; bottom: 14px; display: flex; justify-content: space-between; font-size: 11px; color: {MUTED}; }}
"""


def main():
    total = 5
    pages = [architecture(1, total), flows(2, total), erd(3, total), conceptual(4, total)]
    names = ["architecture", "request-flows", "erd-physical", "erd-conceptual"]
    for page, name in zip(pages, names, strict=True):
        (OUT / f"page-{name}.svg").write_text(page.svg())
    body = "".join(f'<div class="page">{pg.svg()}</div>' for pg in pages) + reference_html()
    doc = OUT / "trainwise-diagrams.html"
    doc.write_text(f'<!doctype html><html><head><meta charset="utf-8"><title>TrainWise AI diagrams</title><style>{CSS}</style></head><body>{body}</body></html>')
    pdf = OUT / "trainwise-diagrams.pdf"
    cmd = [CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", doc.as_uri()]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if not pdf.exists():
        sys.exit(f"Chrome did not produce a PDF:\n{result.stderr[-500:]}")
    print(f"wrote {pdf} and {len(pages)} SVG pages")


if __name__ == "__main__":
    main()
