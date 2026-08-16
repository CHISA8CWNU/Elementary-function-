import fitz, os, json

doc = fitz.open("elementary  function.pdf")
os.makedirs("figs", exist_ok=True)

GAP = 12.0  # points; merge drawings within this vertical gap into one figure
MARGIN = 4.0

mapping = {}  # page_number -> list of (x0,y0,x1,y1) bboxes in points

for pno in range(doc.page_count):
    page = doc[pno]
    drawings = page.get_drawings()
    if not drawings:
        continue
    # sort by top y
    rects = sorted([d["rect"] for d in drawings], key=lambda r: (r.y0, r.x0))
    clusters = []
    for r in rects:
        if not clusters:
            clusters.append([r])
            continue
        last = clusters[-1]
        # current cluster bbox
        cy0 = min(c.y0 for c in last); cy1 = max(c.y1 for c in last)
        # merge if vertical overlap or within GAP
        if r.y0 <= cy1 + GAP:
            last.append(r)
        else:
            clusters.append([r])
    # build bboxes, skip tiny clusters (likely stray marks)
    bboxes = []
    for cl in clusters:
        x0 = min(c.x0 for c in cl); y0 = min(c.y0 for c in cl)
        x1 = max(c.x1 for c in cl); y1 = max(c.y1 for c in cl)
        if (y1 - y0) < 6 and (x1 - x0) < 6:
            continue
        bboxes.append((x0, y0, x1, y1))
    if not bboxes:
        continue
    mapping[pno + 1] = bboxes
    # render each figure crop at 300 DPI
    zoom = 300 / 72.0
    mat = fitz.Matrix(zoom, zoom)
    for k, (x0, y0, x1, y1) in enumerate(bboxes, start=1):
        clip = fitz.Rect(x0 - MARGIN, y0 - MARGIN, x1 + MARGIN, y1 + MARGIN)
        pix = page.get_pixmap(matrix=mat, clip=clip)
        pix.save(f"figs/p{pno+1:02d}_f{k}.png")

with open("figs_map.json", "w", encoding="utf-8") as f:
    json.dump(mapping, f, ensure_ascii=False, indent=2)

total = sum(len(v) for v in mapping.values())
print(f"Pages with figures: {len(mapping)}")
print(f"Total figure crops: {total}")
for pg, b in mapping.items():
    print(f"  page {pg}: {len(b)} figures")
