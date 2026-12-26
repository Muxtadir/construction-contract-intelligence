"""Download public guides to a private cache. Publish bibliographic records only."""

from pathlib import Path
import re, hashlib, httpx, datetime, concurrent.futures, fitz, json

root = Path(__file__).resolve().parents[1]
cache = root / "datasets/public"
cache.mkdir(parents=True, exist_ok=True)
codes = """013300 013526 014500 014520 017800 017823 017419 013200 013216 013113 014200 015000 015723 017700 012000 012900 024100 024113 031000 032000 033000 033053 033100 034100 035300 040120 042000 051200 052100 053100 054000 055000 055213 061000 064100 071113 071326 071416 072100 072113 074113 075113 075216 075323 076000 079200 081113 081416 083113 083323 084113 085113 087100 088000 092900 093000 095100 096500 096813 099000 102113 104400 142100 211313 211316 220000 221113 224000 230500 230593 230700 230923 233000 233113 236400 237300 260500 260519 260526 260533 262416 262726 265100 271000 283111 311000 312000 312316 312319 313116 321216 321313 329200 331100 333000 334000 013216.00-20 013216.00-10 014500.00-10 014500.00-20 230923.00-20 260000.00-20 328400 329300 323113 312323 321723 321613 321123 321215 321320 024200 033013 034500 033713 035413 051213 053000 055100 062000 073113 074213 075423 078400 081433 092216 096723 098400 099600 102800 123200 211100 212000 213000 230523 230548 232000 232113 232300 233400 235200 238100 261200 262413 263213 264113 265600 270526 281000 312513 316200 330500 335000""".split()


def fetch(code):
    num = " ".join([code[:2], code[2:4], code[4:]]).replace("-", " ")
    url = "https://www.wbdg.org/FFC/DOD/UFGS/UFGS%20" + num.replace(" ", "%20") + ".pdf"
    path = cache / (code + ".pdf")
    try:
        if not path.exists():
            response = httpx.get(url, timeout=30)
            response.raise_for_status()
            if response.content.startswith(b"%PDF"):
                path.write_bytes(response.content)
        with fitz.open(path) as doc:
            head = doc[0].get_text()
            date = re.search(r"UFGS[^\n]*?\(([^)]+)\)", head)
            title = re.search(r"\nSECTION [\d .]+\s*\n([^\n]+)", head)
            div = re.search(r"DIVISION \d+ - ([^\n]+)", head)
            return dict(
                id=code,
                title=title[1].strip() if title else "UFGS " + num,
                publisher="USACE / NAVFAC / AFCEC",
                url=url,
                date=date[1] if date else "See source",
                revision=next(
                    (s.strip() for s in head.splitlines() if "Change " in s),
                    "See issue date",
                ),
                retrieved=str(datetime.date.fromtimestamp(path.stat().st_mtime)),
                category="Guide specification",
                discipline=div[1] if div else "Division " + code[:2],
                pages=len(doc),
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                reuse="Public reference only",
                redistribute="No permission assumed",
                demo="Metadata and links only",
                limitations="Unselected alternatives, layout and tables require review",
            )
    except Exception as err:
        print(code, type(err).__name__, flush=True)


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        records = list(filter(None, pool.map(fetch, codes)))
    print(len(records), sum(x["pages"] for x in records))
    (cache / "records.json").write_text(json.dumps(records))
