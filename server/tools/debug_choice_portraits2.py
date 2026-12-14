import re, zipfile
from pathlib import Path

docx = next(f for f in Path(r"c:\Users\覃均昊\Desktop\1.0\造个新号").glob("*.docx") if f.stat().st_size > 100_000_000)
with zipfile.ZipFile(docx) as z:
    doc = z.read("word/document.xml").decode("utf-8")
    rels = z.read("word/_rels/document.xml.rels").decode("utf-8")

pat = re.compile(r'Id="(rId\d+)"[^>]*Target="media/(image\d+\.(?:png|jpeg|jpg))"')
rid_map = {m.group(1): m.group(2) for m in pat.finditer(rels)}

for name in ["刘启耀", "张其德", "毛泽民", "何叔衡", "选择你的扮演", "人物形象"]:
    idx = doc.find(name)
    print(name, "idx", idx)
    if idx >= 0:
        chunk = doc[idx : idx + 8000]
        blips = re.findall(r'r:embed="(rId\d+)"', chunk)
        print("  blips in 8k:", [rid_map.get(b) for b in blips[:5]])

# list all images referenced before first 第五次
idx0 = doc.find("第五次反")
pre = doc[:idx0]
blips = re.findall(r'r:embed="(rId\d+)"', pre)
print("images before liu story:", [rid_map.get(b) for b in blips])
