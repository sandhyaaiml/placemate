"""Eligibility rules and resume parsing."""
import io, re, sys, zipfile, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent / "lib"))

def reasons(s, c):
    r = []
    if s["cgpa"] < c["cgpa"]:          r.append(f"CGPA {s['cgpa']:g} is below {c['cgpa']:g}")
    if s["backlogs"] > c["backlogs"]:  r.append(f"{s['backlogs']:g} active backlog(s), allowed {c['backlogs']:g}")
    if s["year"] != c["year"]:         r.append(f"Passing year {s['year']:g}, required {c['year']:g}")
    if s["tenth"] < c["tenth"]:        r.append(f"10th {s['tenth']:g}% is below {c['tenth']:g}%")
    if s["inter"] < c["inter"]:        r.append(f"Inter {s['inter']:g}% is below {c['inter']:g}%")
    return r

def check(students, company):
    ok, no = [], []
    for s in students:
        r = reasons(s, company)
        (no if r else ok).append({**s, "reasons": r})
    return {"eligible": ok, "not_eligible": no}

def extract_text(data, name):
    ext = name.lower().rsplit(".", 1)[-1]
    if ext == "pdf":
        from pypdf import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages[:10])
    if ext == "docx":
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if z.getinfo("word/document.xml").file_size > 5_000_000:
                raise ValueError("Document too large")
            xml = z.read("word/document.xml").decode("utf8", "ignore")
        return re.sub(r"<[^>]+>", "", xml.replace("</w:p>", "\n"))
    if ext == "txt":
        return data.decode("utf8", "ignore")
    raise ValueError("Please upload a PDF, DOCX or TXT file")

SKILLS = ["Python","Java","C++","JavaScript","HTML","CSS","React","Node","SQL","MongoDB","DSA","ML","Git","AWS","Docker","Django","Flask"]

def parse_resume(text):
    """Only values actually found are returned; missing ones stay None."""
    def num(pat, hi):
        m = re.search(pat, text, re.I)
        return float(m.group(1)) if m and float(m.group(1)) <= hi else None
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    name = next((l for l in lines[:6] if re.fullmatch(r"[A-Za-z][A-Za-z .]{2,40}", l)
                 and l.lower() not in ("resume", "curriculum vitae", "cv")), None)
    years = [int(y) for y in re.findall(r"\b(20[2-3]\d)\b", text)]
    back = num(r"backlogs?\s*[:\-]?\s*(\d+)", 30)
    if back is None and re.search(r"\b(no|zero|nil)\s+(active\s+)?backlogs?", text, re.I):
        back = 0
    pct = r"[^\n%]{0,80}?(\d{2,3}(?:\.\d+)?)\s*%"
    return {
        "name": name.title() if name else None,
        "cgpa": num(r"(?:CGPA|GPA)\s*[:\-]?\s*(\d{1,2}(?:\.\d+)?)", 10),
        "backlogs": back,
        "year": max(years) if years else None,
        "tenth": num(r"(?:\b10th\b|\bSSC\b|\bClass\s*X\b)" + pct, 100),
        "inter": num(r"(?:\bInter(?:mediate)?\b|\b12th\b|\bClass\s*XII\b)" + pct, 100),
        "skills": ", ".join(k for k in SKILLS
                            if re.search(r"(?<![A-Za-z])" + re.escape(k) + r"(?![A-Za-z+])", text, re.I)),
    }
