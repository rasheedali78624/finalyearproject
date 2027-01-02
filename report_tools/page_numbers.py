"""Finds the page of every heading and caption in a PDF of the report and writes pages.json.
Usage: python page_numbers.py <report.pdf>   (needs pdftotext; run after build_report.py)"""
import json, re, subprocess, sys
marks = json.load(open("bookmarks.json"))
pages = subprocess.run(["pdftotext", "-layout", sys.argv[1], "-"], capture_output=True, text=True).stdout.split("\f")
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
N = [norm(p) for p in pages]
first = next(i for i, p in enumerate(pages) if re.search(r"CHAPTER 1:\s*INTRODUCTION", p) and "........" not in p)
abstract = next(i for i, p in enumerate(pages) if re.search(r"^\s*ABSTRACT\s*$", p, re.M))
roman = lambda n: ["", "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv", "xvi", "xvii", "xviii", "xix", "xx"][n]
out, at = {}, first
for m in marks:
    key = norm(m["t"])
    if m["front"]:
        i = next(i for i in range(abstract, first) if re.search(rf"^\s*{re.escape(m['t'])}\s*$", pages[i], re.M | re.I))
        out[m["bm"]] = roman(i - abstract + 3)
    elif m["bm"].startswith("_Ref"):
        hits = [i for i in range(first, len(pages)) if key in N[i]]
        assert hits, m
        out[m["bm"]] = str(hits[0] - first + 1)
    else:                      # headings come in order
        i = next(i for i in range(at, len(pages)) if re.search(r"(?:^|\n)\s*" + r"\s*".join(re.escape(c) for c in re.sub(r"\s", "", m["t"])) , pages[i], re.I))
        at = i
        out[m["bm"]] = str(i - first + 1)
json.dump(out, open("pages.json", "w"))
print("pages in all", len([p for p in pages if p.strip()]), "| front", first, "| body", len(pages) - 1 - first, "| found", len(out), "of", len(marks))
