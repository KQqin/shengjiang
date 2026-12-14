import re, zipfile
from pathlib import Path

docx = next(f for f in Path(r"c:\Users\覃均昊\Desktop\1.0\造个新号").glob("*.docx") if f.stat().st_size > 100_000_000)
with zipfile.ZipFile(docx) as z:
    rels = z.read("word/_rels/document.xml.rels").decode("utf-8")
    doc = z.read("word/document.xml").decode("utf-8")

pat = re.compile(r'Id="(rId\d+)"[^>]*Target="media/(image\d+\.(?:png|jpeg|jpg))"')
rid_map = {m.group(1): m.group(2) for m in pat.finditer(rels)}

seq = []
pending = ""
for p in doc.split("</w:p>"):
    texts = re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p)
    text = "".join(texts).strip()
    blips = re.findall(r'r:embed="(rId\d+)"', p)
    if text:
        pending = text
    for rid in blips:
        img = rid_map.get(rid)
        if img:
            seq.append((pending or text, img))
            pending = ""

print("total", len(seq))
for i, (t, img) in enumerate(seq[:5]):
    print("early", i, img, t[:50])
for i, (t, img) in enumerate(seq):
    if any(n in t for n in ["刘启耀", "张其德", "毛泽民", "何叔衡"]):
        print("name@", i, img, repr(t[:80]))

# images before first story
for i, (t, img) in enumerate(seq):
    if "第五次反" in t:
        print("liu story at", i, img)
        for j in range(max(0, i - 5), i):
            print("  before", j, seq[j][1], seq[j][0][:40])
        break
