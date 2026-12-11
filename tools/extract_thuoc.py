"""
Trích bảng "cây + bệnh -> thuốc được đăng ký" từ Danh mục thuốc BVTV chính thức.

Cách chạy (cần pdfplumber):
    python tools/extract_thuoc.py data/sources/TT75_2025_phu_luc_1.pdf \
        data/sources/TT28_2026_phu_luc.pdf data

Kết quả: data/thuoc_dang_ky.json (cho backend) và data/thuoc_dang_ky.md (để đọc).
"""

import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import pdfplumber

TOMATO, POTATO, PEPPER = ("cà chua",), ("khoai tây",), ("ớt", "ớt chuông")
BACTERIAL = ("đốm lá vi khuẩn", "đốm vi khuẩn")
EARLY = ("đốm vòng", "cháy sớm", "cháy lá sớm")
LATE = ("mốc sương", "sương mai")

# nhãn mô hình: (tên tiếng Việt, cây, tên dịch hại trong Danh mục, vai trò của thuốc)
TARGETS = {
    "Pepper,_bell___Bacterial_spot": ("Ớt chuông - Đốm lá vi khuẩn", PEPPER, BACTERIAL, "tri_benh"),
    "Potato___Early_blight": ("Khoai tây - Cháy lá sớm", POTATO, EARLY, "tri_benh"),
    "Potato___Late_blight": ("Khoai tây - Mốc sương", POTATO, LATE, "tri_benh"),
    "Tomato___Bacterial_spot": ("Cà chua - Đốm lá vi khuẩn", TOMATO, BACTERIAL, "tri_benh"),
    "Tomato___Early_blight": ("Cà chua - Cháy lá sớm", TOMATO, EARLY, "tri_benh"),
    "Tomato___Late_blight": ("Cà chua - Sương mai", TOMATO, LATE, "tri_benh"),
    "Tomato___Leaf_Mold": ("Cà chua - Mốc lá", TOMATO, ("mốc lá",), "tri_benh"),
    "Tomato___Septoria_leaf_spot": ("Cà chua - Đốm lá Septoria", TOMATO, ("septoria", "đốm lá septoria"), "tri_benh"),
    "Tomato___Spider_mites Two-spotted_spider_mite": (
        "Cà chua - Nhện đỏ", TOMATO, ("nhện đỏ", "nhện đỏ hai chấm"), "tri_benh"),
    "Tomato___Target_Spot": ("Cà chua - Đốm mắt cua", TOMATO, ("đốm mắt cua", "đốm mục tiêu"), "tri_benh"),
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": (
        "Cà chua - Virus xoăn vàng lá", TOMATO, ("bọ phấn", "bọ phấn trắng"), "tru_con_trung_truyen_benh"),
    "Tomato___Tomato_mosaic_virus": ("Cà chua - Virus khảm lá", TOMATO, (), "khong_co_thuoc"),
}

# Tiền tố dạng thuốc trong ô đối tượng, ví dụ "75WP:" hoặc "75WP, 500SC:"
FORM = r"\d[\d. ]*\s?[A-Z][A-Z ]{0,3}"
FORM_PREFIX = re.compile(rf"(?:^|\n|;)\s*((?:{FORM})(?:\s*,\s*{FORM})*)\s*:")


def clean(text):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text or "")).strip()


def ingredient_marks(page, trade_left):
    """
    Cột "TT" và "Hoạt chất" nằm bên trái cột tên thuốc, nhiều trang không có đường kẻ
    nên không được nhận là bảng. Đọc thẳng theo toạ độ chữ.
    Trả về [(toạ độ dọc, các từ trên dòng)].
    """
    words = [w for w in page.extract_words() if w["x1"] <= trade_left + 1]
    lines = []
    for word in sorted(words, key=lambda w: w["top"]):
        # Số thứ tự có thể lệch vài điểm so với tên hoạt chất trên cùng dòng
        if lines and word["top"] - lines[-1][0]["top"] < 7:
            lines[-1].append(word)
        else:
            lines.append([word])
    marks = []
    for line in lines:
        line.sort(key=lambda w: w["x0"])
        marks.append((min(w["top"] for w in line), [w["text"] for w in line]))
    return marks


def unfinished(name):
    """Tên hoạt chất còn dở dang, phần sau nằm ở dòng/trang kế tiếp."""
    return name.endswith(("+", ",")) or name.count("(") > name.count(")")


def read_rows(path, source, first_page=1):
    """
    Đọc mọi dòng thuốc; gắn hoạt chất theo vị trí, nối dòng bị ngắt trang.

    Số cột pdfplumber nhận ra thay đổi theo trang (3, 5 hoặc nhiều hơn do ô gộp),
    nên bỏ các ô trống rồi đọc từ phải sang: đơn vị, đối tượng, tên thuốc.
    """
    # Mỗi phần tử của ingredients là một hoạt chất; tên được nối dần qua nhiều dòng
    rows, numbers, ingredients = [], [], [""]
    last_top = None
    with pdfplumber.open(path) as pdf:
        for page_no, page in enumerate(pdf.pages, 1):
            if page_no < first_page:
                continue
            page_rows = []
            for table in page.find_tables():
                for geometry, raw in zip(table.rows, table.extract()):
                    filled = [(c, box) for c, box in zip(raw, geometry.cells) if c and c.strip()]
                    cells = [c for c, _ in filled]
                    if not cells or any("TÊN THƯƠNG" in clean(c) for c in cells):
                        continue
                    if clean(cells[0]).rstrip(".").isdigit():
                        cells, filled = cells[1:], filled[1:]

                    # Phần còn lại của một dòng bị ngắt trang: chỉ có đối tượng
                    if len(cells) == 1:
                        if (page_rows or rows) and "/" in cells[0]:
                            (page_rows or rows)[-1]["usage"] += "\n" + cells[0]
                        continue
                    # ... hoặc đuôi tên thuốc (vd "1GR, 20WP") kèm đối tượng
                    if len(cells) == 2:
                        if (page_rows or rows) and re.fullmatch(r"[\d.%, A-Z]+", clean(cells[0])):
                            previous = (page_rows or rows)[-1]
                            previous["trade"] += " " + clean(cells[0])
                            previous["usage"] += "\n" + cells[1]
                        continue

                    trade, usage, applicant = cells[-3:]
                    box = filled[-3][1]
                    page_rows.append({"trade": clean(trade), "usage": usage, "applicant": clean(applicant),
                                      "source": source, "page": page_no, "top": box[1], "left": box[0]})
            if not page_rows:
                continue

            trade_left = sorted(r["left"] for r in page_rows)[len(page_rows) // 2]
            marks = ingredient_marks(page, trade_left)
            last_top = None
            for row in page_rows + [{"top": float("inf")}]:
                # Áp dụng mọi dòng hoạt chất nằm ngang hoặc phía trên dòng thuốc này
                while marks and marks[0][0] < row["top"] + 12:
                    top, words = marks.pop(0)
                    first = words[0].rstrip(".")
                    previous = numbers[-1] if numbers else 0
                    # Số thứ tự phải nối tiếp, nếu không thì là con số nằm trong tên hoạt chất
                    if first.isdigit() and len(words) > 1 and (0 < int(first) - previous <= 3 or int(first) == 1):
                        numbers.append(int(first))
                        ingredients.append(clean(" ".join(words[1:])))
                        last_top = top
                    elif (last_top is not None and top - last_top < 20) or unfinished(ingredients[-1]):
                        ingredients[-1] = clean(f"{ingredients[-1]} {' '.join(words)}")
                        last_top = top
                if "trade" in row:
                    row["active"] = len(ingredients) - 1
                    del row["top"], row["left"]
                    rows.append(row)

    for row in rows:
        row["active"] = ingredients[row["active"]]

    # Số thứ tự phải liên tục (hoặc quay về 1 khi sang nhóm thuốc mới)
    gaps = [(a, b) for a, b in zip(numbers, numbers[1:]) if b not in (a + 1, 1)]
    print(f"{source}: {len(rows)} dòng thuốc, {len(numbers)} hoạt chất, {len(gaps)} chỗ đứt số thứ tự {gaps[:10]}")
    return rows


def split_by_formulation(usage):
    """Tách ô đối tượng thành [(dạng thuốc hoặc "", nội dung)]."""
    matches = list(FORM_PREFIX.finditer(usage))
    if not matches:
        return [("", usage)]
    parts = []
    if usage[: matches[0].start()].strip():
        parts.append(("", usage[: matches[0].start()]))
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(usage)
        parts.append((match.group(1).replace(" ", ""), usage[match.end():end]))
    return parts


def crop_vocabulary(rows):
    """Tên cây = chuỗi đứng ngay sau dấu "/" ít nhất 2 lần trong toàn Danh mục."""
    seen = Counter()
    for row in rows:
        for crop in re.findall(r"/\s*([^,;/:]+)", clean(row["usage"]).lower()):
            seen[crop.strip(" .")] += 1
    return {crop for crop, n in seen.items() if n >= 2} | {"cà chua", "khoai tây", "ớt", "ớt chuông"}


def pairs(text, crops):
    """"a, b/ lúa, cam; c/ ớt" -> [(a, lúa), (b, lúa), (a, cam), (b, cam), (c, ớt)]"""
    found = []
    for clause in clean(text).lower().split(";"):
        pests, group_crops = [], []

        def flush():
            found.extend((p, c) for p in pests for c in group_crops)

        for token in (t.strip(" .") for t in clause.split(",")):
            if "/" in token:
                if group_crops:
                    flush()
                    pests, group_crops = [], []
                pest, crop = (s.strip(" .") for s in token.split("/", 1))
                pests.append(pest)
                group_crops.append(crop)
            elif group_crops and token in crops:
                group_crops.append(token)
            else:
                if group_crops:
                    flush()
                    pests, group_crops = [], []
                pests.append(token)
        flush()
    return found


def main(tt75, tt28, out_dir):
    # Trang 1-2 của TT 28 là mục đổi thông tin và rút thuốc, đăng ký mới bắt đầu từ trang 3
    rows = read_rows(tt75, "TT 75/2025/TT-BNNMT")
    rows += read_rows(tt28, "TT 28/2026/TT-BNNMT", first_page=3)
    crops = crop_vocabulary(rows)
    diseases = {
        label: {"ten": name, "vai_tro": role, "thuoc": []}
        for label, (name, _, _, role) in TARGETS.items()
    }
    for row in rows:
        for formulation, text in split_by_formulation(row["usage"]):
            found = pairs(text, crops)
            for label, (_, target_crops, target_pests, _) in TARGETS.items():
                hits = sorted({f"{p}/{c}" for p, c in found if p in target_pests and c in target_crops})
                if not hits:
                    continue
                diseases[label]["thuoc"].append({
                    "ten_thuong_pham": row["trade"],
                    "dang_thuoc_ap_dung": formulation,
                    "hoat_chat": row["active"],
                    "dang_ky_cho": hits,
                    "nguyen_van": clean(row["usage"]),
                    "don_vi_dang_ky": row["applicant"],
                    "nguon": f"{row['source']}, trang {row['page']} của phụ lục",
                })

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    meta = {
        "mo_ta": "Thuốc BVTV được đăng ký đúng cây và đúng dịch hại. Danh mục không quy định liều lượng.",
        "nguon": ["Thông tư 75/2025/TT-BNNMT (hiệu lực 10/02/2026), Phụ lục I",
                  "Thông tư 28/2026/TT-BNNMT (hiệu lực 15/08/2026), phụ lục"],
    }
    (out / "thuoc_dang_ky.json").write_text(
        json.dumps({"meta": meta, "benh": diseases}, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = ["# Thuốc được đăng ký theo Danh mục thuốc BVTV Việt Nam", "", meta["mo_ta"], ""]
    lines += [f"- {s}" for s in meta["nguon"]] + [""]
    for label, info in diseases.items():
        lines += [f"## {info['ten']} (`{label}`)", ""]
        if info["vai_tro"] == "tru_con_trung_truyen_benh":
            lines += ["Không có thuốc chữa virus. Các thuốc dưới đây trừ bọ phấn truyền bệnh.", ""]
        if not info["thuoc"]:
            lines += ["Không có thuốc nào đăng ký cho đúng cây và dịch hại này.", ""]
            continue
        lines += [f"{len(info['thuoc'])} thuốc.", "", "| Tên thương phẩm | Dạng | Hoạt chất | Nguồn |", "|---|---|---|---|"]
        lines += [
            f"| {t['ten_thuong_pham']} | {t['dang_thuoc_ap_dung']} | {t['hoat_chat']} | {t['nguon']} |"
            for t in info["thuoc"]
        ]
        lines.append("")
    (out / "thuoc_dang_ky.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"Đọc {len(rows)} dòng thuốc")
    for info in diseases.values():
        print(f"{len(info['thuoc']):4d}  {info['ten']}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
