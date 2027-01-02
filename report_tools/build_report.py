"""Joins everything into ONE new research report. The submitted report and the chapter files are only read.

Usage: python build_report.py <submitted report.docx> <chapters 1-3.docx> <chapter 4.docx> <chapter 5.docx> <chapter 6.docx> <output.docx> [pages.json]
pages.json holds the page number of every heading and caption (made from a rendered copy by page_numbers.py).
abstracts.json (both abstracts and keywords) must be in the current folder.
In Word, Select All and then Fn+F9 refreshes every page number.
"""
import json, os, re, sys, zipfile
from xml.parsers import expat
from xml.sax.saxutils import escape, unescape

FRONT, C123, C4, C5, C6, OUT = sys.argv[1:7]
PAGES = json.load(open(sys.argv[7])) if len(sys.argv) > 7 else {}
YEAR = "2027"
TITLE = "Evaluating and Improving the Adversarial Robustness of Machine Learning-Based Intrusion Detection in MQTT IoT Networks"
TAJUK = ("Penilaian dan Penambahbaikan Keteguhan Adversarial bagi Pengesanan Pencerobohan Berasaskan Pembelajaran Mesin "
         "dalam Rangkaian IoT MQTT")

WORDS = json.load(open("abstracts.json", encoding="utf8"))      # kept beside the report, not in the public repository
ABSTRACT, KEYWORDS, ABSTRAK, KATA_KUNCI = (WORDS[k] for k in ("ABSTRACT", "KEYWORDS", "ABSTRAK", "KATA_KUNCI"))
assert len(ABSTRACT.split()) <= 500 and len(ABSTRAK.split()) <= 500

ABBREVIATIONS = {     # only those that the chapters use are printed
    "ACL": "Access Control List", "DBSCAN": "Density-Based Spatial Clustering of Applications with Noise",
    "DDoS": "Distributed Denial of Service", "DoS": "Denial of Service", "FPR": "False Positive Rate", "GPU": "Graphics Processing Unit",
    "IDS": "Intrusion Detection System", "IoT": "Internet of Things", "IP": "Internet Protocol", "ML": "Machine Learning", "MLP": "Multilayer Perceptron",
    "MQTT": "Message Queuing Telemetry Transport", "NIDS": "Network Intrusion Detection System", "QoS": "Quality of Service", "RF": "Random Forest",
    "SD": "Standard Deviation", "SSH": "Secure Shell", "SVM": "Support Vector Machine", "TCP": "Transmission Control Protocol",
    "TLS": "Transport Layer Security", "UDP": "User Datagram Protocol", "XAI": "Explainable Artificial Intelligence", "XGB": "XGBoost (Extreme Gradient Boosting)"}
SYMBOLS = [("Ω", "Constraint set of admissible adversarial perturbations"), ("x, x′", "Original and perturbed feature vector"),
           ("δ", "Perturbation applied to a feature vector"), ("f(x)", "Trained detection model")]

FONT = '<w:rFonts w:ascii="Times New Roman" w:eastAsia="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'


# ---------- reading ----------
def cut(raw):
    """Cut document.xml into its top-level pieces without changing them."""
    spans, state = [], [0, 0]
    px = expat.ParserCreate()

    def on(name, a):
        state[0] += 1
        if state[0] == 3:
            state[1] = px.CurrentByteIndex

    def off(name):
        if state[0] == 3:
            spans.append((state[1], px.CurrentByteIndex))
        state[0] -= 1
    px.StartElementHandler, px.EndElementHandler = on, off
    px.Parse(raw, True)
    out = []
    for a, b in spans:
        opening = raw.index(b">", a)
        e = opening + 1 if raw[opening - 1:opening] == b"/" else raw.index(b">", b) + 1
        out.append(raw[a:e].decode("utf8"))
    return raw[:spans[0][0]].decode("utf8"), out


def text(x):
    return unescape("".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", x)))


def load(path):
    z = zipfile.ZipFile(path)
    head, pieces = cut(z.read("word/document.xml"))
    return z, head, pieces


if FRONT.endswith(".json"):
    front = json.load(open(FRONT))
else:
    front = load(FRONT)[2][:111]
base, head, c123 = load(C123)
sect = c123.pop()
assert sect.startswith("<w:sectPr")
i = next(k for k, p in enumerate(c123) if text(p).strip() == "REFERENCES")
references = [p for p in c123[i + 1:] if text(p).strip()]
chapters, media, added_rels = c123[:i], {}, []
for n, path in ((4, C4), (5, C5), (6, C6)):
    z, _, ps = load(path)
    stop = [k for k, p in enumerate(ps) if text(p).strip().startswith("REFERENCES USED IN THIS CHAPTER")]
    ps = ps[:stop[0]] if stop else [p for p in ps if not p.startswith("<w:sectPr")]
    chapters += ps
    for m in z.namelist():
        if m.startswith("word/media/"):
            media[m] = z.read(m)
    added_rels.extend(re.findall(rf'<Relationship Id="rIdCh{n}[^>]*/>', z.read("word/_rels/document.xml.rels").decode("utf8")))


# ---------- small pieces ----------
def run(t, bold=False, small=False, size=None):
    return (f'<w:r><w:rPr>{FONT}{"<w:b/><w:bCs/>" if bold else ""}{"<w:smallCaps/>" if small else ""}'
            + (f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>' if size else "") + f'</w:rPr><w:t xml:space="preserve">{escape(t)}</w:t></w:r>')


def field(code, shown):
    f = lambda k: f'<w:r><w:rPr>{FONT}</w:rPr><w:fldChar w:fldCharType="{k}"/></w:r>'
    return f("begin") + f'<w:r><w:rPr>{FONT}</w:rPr><w:instrText xml:space="preserve"> {code} </w:instrText></w:r>' + f("separate") + run(shown) + f("end")


TAB = "<w:r><w:tab/></w:r>"
marks, entries = [0], []      # entries: (kind, level, number, words, bookmark)


def mark(name, xml):
    marks[0] += 1
    return f'<w:bookmarkStart w:id="{5000 + marks[0]}" w:name="{name}"/>{xml}<w:bookmarkEnd w:id="{5000 + marks[0]}"/>'


def front_heading(t, new_page=True, listed=True):
    name = f"_Toc8{len(entries):06d}"
    entries.append(("h", 1 if listed else 0, "", t.upper(), name))
    return ('<w:p><w:pPr><w:keepNext/>' + ("<w:pageBreakBefore/>" if new_page else "") + '<w:ind w:firstLine="0"/><w:jc w:val="center"/>'
            + ('<w:outlineLvl w:val="0"/>' if listed else "") + "</w:pPr>" + mark(name, run(t.upper(), bold=True)) + "</w:p>")


def plain(t, ppr=""):
    return f"<w:p><w:pPr>{ppr}</w:pPr>{run(t)}</w:p>"


def title_line(t, new_page):
    return ('<w:p><w:pPr><w:keepNext/>' + ("<w:pageBreakBefore/>" if new_page else "")
            + f'<w:spacing w:line="360" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="center"/></w:pPr>{run(t.upper(), bold=True)}</w:p>')


def break_before(p):
    assert p.startswith("<w:p")
    return re.sub(r"<w:pPr>", "<w:pPr><w:pageBreakBefore/>", p, count=1) if "<w:pPr>" in p else re.sub(r"^(<w:p(?: [^>]*)?>)", r"\1<w:pPr><w:pageBreakBefore/></w:pPr>", p)


# ---------- cover, title page, declarations ----------
T = [text(p) for p in front]
assert T[16].strip() == "2026" and T[7].startswith("RESEARCH REPORT SUBMITTED") and T[17] == "UNIVERSITI MALAYA"
front[16] = front[16].replace(">2026<", f">{YEAR}<")
assert YEAR in front[16]
title_page = front[0:17]
cover = list(title_page)
cover[7] = '<w:p><w:pPr><w:ind w:firstLine="0"/></w:pPr></w:p>'
declarations = []
for k in range(17, 61):
    p = front[k]
    if k in (32, 36, 55):           # the old signatures: this report must be signed again
        p = '<w:p><w:pPr><w:spacing w:before="360" w:after="0" w:line="360" w:lineRule="auto"/><w:ind w:firstLine="0"/></w:pPr></w:p>'
    elif k == 57:
        p = re.sub(r"<w:r(?: [^>]*)?>(?:(?!</w:r>).)*?<mc:AlternateContent>.*?</mc:AlternateContent>.*?</w:r>", "", p, flags=re.S)
    elif k in (33, 37, 56, 58):     # the old dates
        p = re.sub(r"\s*\d\d/\d\d/?\d{4}", "", p)
    p = re.sub(r'<w:pgNumType w:start="2"/>', '<w:pgNumType w:fmt="lowerRoman" w:start="2"/>', p)
    assert "r:embed" not in p and not re.search(r"\d\d/\d\d/?2026", text(p)), k
    declarations.append(p)
assert T[18].startswith("ORIGINAL LITERARY") and T[42].startswith("PERAKUAN")
declarations[0] = break_before(declarations[0])
pre = cover + [break_before(title_page[0])] + title_page[1:] + declarations

# ---------- layout of chapters 1 to 3 brought into line with chapters 4 to 6 ----------
W = 8504 * 635


def tidy(p):
    if p.startswith("<w:tbl>") or p.startswith("<w:tbl "):
        rows = len(re.findall(r"<w:tr[ >]", p))
        seen = [0]

        def cell(m):            # single spacing, no indent, words to the left, as in chapters 4 to 6
            q = m.group(0)
            q = re.sub(r"<w:(?:spacing|ind|jc) [^>]*/>(?=(?:(?!</w:pPr>).)*</w:pPr>)", "", q, flags=re.S)
            new = '<w:spacing w:before="20" w:after="20" w:line="240" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="left"/>'
            if "<w:pPr>" not in q:
                return re.sub(r"^(<w:p(?: [^>]*)?>)", lambda k: k.group(1) + "<w:pPr>" + new + "</w:pPr>", q)
            e = q.index("</w:pPr>")
            r = q.find("<w:rPr>", 0, e)
            return q[:r] + new + q[r:] if r > 0 else q[:e] + new + q[e:]
        p = re.sub(r"<w:p[ >].*?</w:p>", cell, p, flags=re.S)
        p = re.sub(r'<w:(sz|szCs) w:val="1[5-8]"/>', r'<w:\1 w:val="19"/>', p)      # 9.5 pt, as in chapters 4 to 6

        def row(m):
            return m.group(1) + ("<w:trPr><w:cantSplit/></w:trPr>" if m.group(2) != "<w:trPr>" else "<w:trPr><w:cantSplit/>")
        return re.sub(r"(<w:tr(?: [^>]*)?>)(<w:trPr>)?", row, p) if "<w:tblPrEx>" not in p and "<w:cantSplit" not in p else p
    if "<w:drawing" in p:       # a picture is centred and no wider than the text
        ext = re.search(r'<wp:extent cx="(\d+)" cy="(\d+)"/>', p)
        cx, cy = map(int, ext.groups())
        if cx > W:
            p = p.replace(f'cx="{cx}" cy="{cy}"', f'cx="{W}" cy="{int(cy * W / cx)}"')
        p = re.sub(r"<w:(?:ind|jc) [^>]*/>", "", p)
        new = '<w:ind w:firstLine="0"/><w:jc w:val="center"/>'
        e = p.index("</w:pPr>")
        r = p.find("<w:rPr>", 0, e)
        p = p[:r] + new + p[r:] if r > 0 else p[:e] + new + p[e:]
    elif re.match(r"(Figure|Table) \d\.\d: ", text(p)):
        p = re.sub(r"<w:ind [^>]*/>", "", p)
        p = re.sub(r"(<w:jc )", r'<w:ind w:firstLine="0"/>\1', p, count=1)
    return p


last_old = next(k for k, p in enumerate(chapters) if 'w:val="Heading1"' in p and text(p).strip().upper() == "IMPLEMENTATION")
chapters[:last_old] = [tidy(p) for p in chapters[:last_old] if not ('w:type="page"' in p and not text(p).strip() and "<w:drawing" not in p)]

# ---------- chapters: bookmarks for headings and captions ----------
counters = [0, 0, 0]
bookmark_old = re.compile(r'<w:bookmarkStart [^>]*w:name="_Toc[^"]*"[^>]*/>')
body_ids, figures, tables = [], [], []
chapter_entries = []
for k, p in enumerate(chapters):
    h = re.search(r'<w:pStyle w:val="Heading([123])"/>', p)
    words = re.sub(r"\s+", " ", text(p)).strip()
    if h and words:
        lv = int(h.group(1))
        counters[lv - 1] += 1
        counters[lv:] = [0] * (3 - lv)
        number = f"CHAPTER {counters[0]}:" if lv == 1 else ".".join(map(str, counters[:lv]))
        name = f"_Toc9{k:06d}"
        for m in bookmark_old.findall(p):
            n = re.search(r'w:id="(\d+)"', m).group(1)
            p = p.replace(m, "").replace(f'<w:bookmarkEnd w:id="{n}"/>', "")
        e = p.index("</w:pPr>") + 8
        p = p[:e] + mark(name, p[e:-6]) + "</w:p>"
        chapter_entries.append(("h", lv, number, words, name))
    cap = re.match(r"(Figure|Table) (\d)\.(\d+): ", words)
    if cap and p.startswith("<w:p") and "<w:jc" in p:
        name = f"_Ref9{k:06d}"
        e = p.index("</w:pPr>") + 8
        p = p[:e] + mark(name, p[e:-6]) + "</w:p>"
        (figures if cap.group(1) == "Figure" else tables).append((cap.group(0)[:-2], words, name))
        if cap.group(1) == "Table" and "<w:keepNext/>" not in p:
            p = p.replace("<w:pPr>", "<w:pPr><w:keepNext/>", 1)
    if p.startswith("<w:tbl>") or p.startswith("<w:tbl "):      # repeat the title row on the next page
        if "<w:tblHeader" not in p:
            row = re.search(r"<w:tr(?: [^>]*)?>", p)
            rest = p[row.end():]
            if rest.startswith("<w:trPr>"):
                p = p[:row.end()] + rest.replace("</w:trPr>", "<w:tblHeader/></w:trPr>", 1)
            else:
                ex = re.match(r"<w:tblPrEx>.*?</w:tblPrEx>", rest, re.S)
                at = row.end() + (ex.end() if ex else 0)
                p = p[:at] + "<w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>" + p[at:]
    # "Section 5.7" inside a sentence becomes "section 5.7", as in the other chapters
    p = re.sub(r"(?<=[a-z,(] )Section(?= \d)", "section", p)
    chapters[k] = p
for k in range(len(chapters) - 1):        # a picture stays with its title below
    if "<w:drawing" in chapters[k] and "<w:keepNext/>" not in chapters[k]:
        chapters[k] = chapters[k].replace("<w:pPr>", "<w:pPr><w:keepNext/>", 1) if "<w:pPr>" in chapters[k] else chapters[k]
assert counters[0] == 6, counters

# ---------- checks on the text ----------
full = "\n".join(text(p) for p in chapters)
for kind, lst in (("Figure", figures), ("Table", tables)):
    have = [a.split()[1] for a, _, _ in lst]
    assert len(have) == len(set(have)), have
    for c in range(1, 7):
        mine = [int(h.split(".")[1]) for h in have if h.startswith(f"{c}.")]
        assert mine == list(range(1, len(mine) + 1)), (kind, c, mine)
    used = set(re.findall(rf"{kind}s? (\d\.\d+)", full)) | (set(re.findall(r"(?:and|to) (\d\.\d+)", full)) & set(have))
    assert used <= set(have), (kind, used - set(have))
    print(kind, len(have), "never mentioned in the text:", [h for h in have if len(re.findall(rf"(?<![\d.]){re.escape(h)}(?!\d)", full)) < 2])
sections = {e[2] for e in chapter_entries}
missing = {s for s in re.findall(r"[Ss]ections? (\d\.\d+(?:\.\d+)?)", full)} - sections
assert not missing, ("sections that do not exist", missing)
ref_texts = [text(p).strip() for p in references]
order = lambda p: re.sub(r"[^a-z ]", "", text(p).strip().lower().translate(str.maketrans("áéíóúñ", "aeioun")))
references.sort(key=order)          # APA order: hyphens and accents do not count
ref_texts = [text(p).strip() for p in references]
keys = {(re.match(r"([^,]+),", r).group(1), re.search(r"\((\d{4})\)", r).group(1)) for r in ref_texts}
cited = set()
name = r"[A-ZÁÉÍÓÚ][\w’'\-]+(?:[ \-][A-ZÁÉÍÓÚ][\w’'\-]+)*"
for m in re.finditer(rf"({name})(?: et al\.|(?: and| &) {name})?,? \(?(20\d\d)\)?", full):
    cited.add((m.group(1), m.group(2)))
known = {(k, y) for k, y in cited if any(a == k or a.startswith(k) or k.endswith(a) for a, b in keys if b == y)}
print("citations without an entry (must be only ordinary words):", sorted(cited - known))
unused = [r[:40] for r in ref_texts if not re.search(rf"{re.escape(re.match(r'([^,]+),', r).group(1))}[^()]{{0,40}}\(?{re.search(r'\((\d{4})\)', r).group(1)}", full)]
assert not unused, ("entries never cited", unused)
print("references", len(ref_texts), "words in chapters", len(full.split()), "abstract", len(ABSTRACT.split()), "abstrak", len(ABSTRAK.split()))

# ---------- front matter ----------
acknowledgement = [p for p in front[71:75]]
assert text(acknowledgement[0]).startswith("I would like to express")
used_abbr = [(a, w) for a, w in sorted(ABBREVIATIONS.items(), key=lambda t: t[0].lower()) if re.search(rf"(?<![A-Za-z\-]){re.escape(a)}s?(?![A-Za-z])", full)]
print("abbreviations left out because no chapter uses them:", sorted(set(ABBREVIATIONS) - {a for a, _ in used_abbr}))
A = [title_line(TITLE, False), front_heading("Abstract", False), plain(ABSTRACT), plain(KEYWORDS),
     title_line(TAJUK, True), front_heading("Abstrak", False), plain(ABSTRAK), plain(KATA_KUNCI), front_heading("Acknowledgements")] + acknowledgement
toc_heading = front_heading("Table of Contents")
lof_heading = front_heading("List of Figures")
lot_heading = front_heading("List of Tables")
abb_heading = front_heading("List of Symbols and Abbreviations")
ref_heading = front_heading("References")
ref_entry = entries.pop()
contents = entries + chapter_entries + [ref_entry]


if PAGES:
    assert {e[4] for e in contents} | {e[2] for e in figures + tables} == set(PAGES), "pages.json belongs to another version: make it again"


def page(name):
    return str(PAGES.get(name, "0"))


toc = []
for n, (_, lv, number, words, bm) in enumerate(contents):
    left = run(number) + TAB + run(words) if number else run(words)
    tabs = {1: 1680, 2: 960, 3: 1500}[lv]
    start = ""
    if n == 0:
        f = lambda k: f'<w:r><w:rPr>{FONT}</w:rPr><w:fldChar w:fldCharType="{k}"/></w:r>'
        start = f("begin") + r'<w:r><w:instrText xml:space="preserve"> TOC \o "1-3" \h \z \u </w:instrText></w:r>' + f("separate")
    toc.append(f'<w:p><w:pPr><w:pStyle w:val="TOC{lv}"/><w:tabs>{f'<w:tab w:val="left" w:pos="{tabs}"/>' if number else ""}<w:tab w:val="right" w:leader="dot" w:pos="8495"/></w:tabs></w:pPr>{start}'
               f'<w:hyperlink w:anchor="{bm}" w:history="1">{left}{TAB}{field(f"PAGEREF {bm} " + chr(92) + "h", page(bm))}</w:hyperlink></w:p>')
toc.append(f'<w:p><w:pPr><w:ind w:firstLine="0"/></w:pPr><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>')


def listing(items):
    return [f'<w:p><w:pPr><w:tabs><w:tab w:val="right" w:leader="dot" w:pos="8495"/></w:tabs><w:spacing w:after="160" w:line="276" w:lineRule="auto"/>'
            f'<w:ind w:left="1080" w:right="720" w:hanging="1080"/><w:jc w:val="left"/></w:pPr>{run(w)}{TAB}{field(f"PAGEREF {bm} " + chr(92) + "h", page(bm))}</w:p>' for _, w, bm in items]


def symbol(a, w):
    return ('<w:p><w:pPr><w:tabs><w:tab w:val="left" w:pos="1872"/></w:tabs><w:spacing w:after="120" w:line="276" w:lineRule="auto"/><w:ind w:left="2000" w:hanging="2000"/><w:jc w:val="left"/></w:pPr>'
            + run(a) + TAB + run(": " + w) + "</w:p>")


end_front = ('<w:p><w:pPr><w:ind w:firstLine="0"/><w:sectPr><w:headerReference w:type="default" r:id="rId21"/><w:footerReference w:type="default" r:id="rId22"/>'
             '<w:pgSz w:w="11907" w:h="16840"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="2268" w:header="720" w:footer="567" w:gutter="0"/>'
             '<w:pgNumType w:fmt="lowerRoman" w:start="3"/><w:cols w:space="720"/></w:sectPr></w:pPr></w:p>')
A += [toc_heading] + toc + [lof_heading] + listing(figures) + [lot_heading] + listing(tables) + [abb_heading]
A += [symbol(a, w) for a, w in used_abbr + SYMBOLS] + [end_front]
references = [re.sub(r"<w:jc [^>]*/>", '<w:jc w:val="left"/>', p) for p in references]
for p in references:
    assert '<w:jc w:val="left"/>' in p or "<w:jc" not in p
references = [p if "<w:jc" in p else re.sub(r"(<w:ind [^>]*/>)", r'\1<w:jc w:val="left"/>', p, count=1) for p in references]
everything = pre + A + chapters + [ref_heading] + references + [sect]
xml = head + "".join(everything) + "</w:body></w:document>"
n = [0]


def unique(m):
    n[0] += 1
    return f'<wp:docPr id="{n[0]}"'


xml = re.sub(r'<wp:docPr id="\d+"', unique, xml)
ids = re.findall(r'<w:bookmarkStart [^>]*w:id="(\d+)"', xml)
if len(ids) != len(set(ids)):
    raise SystemExit("bookmark numbers repeat")
names = re.findall(r'<w:bookmarkStart [^>]*w:name="([^"]+)"', xml)
assert len(names) == len(set(names)), "bookmark names repeat"

# ---------- writing ----------
TOCSTYLE = {1: 0, 2: 240, 3: 480}
assert not os.path.exists(OUT) or "P2_Research_Report" in OUT or OUT.startswith("full"), "refusing to overwrite an unrelated file"
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as o:
    for item in base.infolist():
        data = base.read(item.filename)
        if item.filename == "word/document.xml":
            data = xml.encode("utf8")
        elif item.filename == "word/_rels/document.xml.rels":
            s = data.decode("utf8")
            s = s.replace("</Relationships>", "".join(added_rels) + "</Relationships>")
            have = set(re.findall(r'Id="([^"]+)"', s))
            need = set(re.findall(r'r:(?:id|embed)="([^"]+)"', xml))
            if FRONT.endswith(".json"):       # test copy: the two empty footers are not in it
                xml = re.sub(r'<w:footerReference [^>]*r:id="(?:rId13|rId14)"/>', "", xml)
                need -= {"rId13", "rId14"}
            assert need <= have, need - have
            data = s.encode("utf8")
        elif item.filename == "word/styles.xml":
            s = data.decode("utf8")
            for lv, left in TOCSTYLE.items():
                a = s.index(f'w:styleId="TOC{lv}"')
                b = s.index("</w:pPr>", a)
                c = s.index("<w:pPr>", a)
                s = s[:c] + ('<w:pPr><w:tabs><w:tab w:val="right" w:leader="dot" w:pos="8495"/></w:tabs><w:spacing w:after="60" w:line="276" w:lineRule="auto"/>'
                             f'<w:ind w:left="{left}" w:firstLine="0"/><w:jc w:val="left"/>') + s[b:]
            data = s.encode("utf8")
        elif item.filename == "word/numbering.xml":       # "CHAPTER 1: INTRODUCTION" with a space after the colon
            s = data.decode("utf8")
            assert s.count('<w:lvlText w:val="CHAPTER %1:"/>') >= 1
            s = re.sub(r'(?:<w:suff w:val="\w+"/>)?<w:lvlText w:val="CHAPTER %1:"/>', '<w:suff w:val="space"/><w:lvlText w:val="CHAPTER %1:"/>', s)
            data = s.encode("utf8")
        o.writestr(item.filename, data)
    assert not set(media) & set(base.namelist())
    for m, d in media.items():
        o.writestr(m, d)
if FRONT.endswith(".json"):                   # write again with the two references removed
    os.rename(OUT, OUT + ".tmp")
    with zipfile.ZipFile(OUT + ".tmp") as a, zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as b:
        for i in a.infolist():
            b.writestr(i.filename, xml.encode("utf8") if i.filename == "word/document.xml" else a.read(i.filename))
    os.remove(OUT + ".tmp")
json.dump([{"bm": bm, "t": (num + " " + w).strip(), "front": lv0} for (_, _, num, w, bm), lv0 in
           [(e, 1) for e in entries] + [(e, 0) for e in chapter_entries + [ref_entry]]]
          + [{"bm": bm, "t": w, "front": 0} for _, w, bm in figures + tables], open("bookmarks.json", "w"))
print("written", OUT, "| headings", len(chapter_entries), "| figures", len(figures), "| tables", len(tables), "| page numbers known", len(PAGES))
