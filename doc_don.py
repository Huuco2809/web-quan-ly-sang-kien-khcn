# -*- coding: utf-8 -*-
"""Đọc đơn đăng ký (.docx, .pdf có lớp chữ) và tách sơ bộ thành các mục để người dùng kiểm tra lại."""
import io
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata

THUA = re.compile(r"^\s*(Địa chỉ: ?254.*|Email: ?contact.*|Điện thoại: ?0263.*|BM-HD-KT.*|\d{1,3}|\d{0,2}/\d{1,2}/20\d\d)\s*$")


def _docx(du_lieu):
    import docx
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    d = docx.Document(io.BytesIO(du_lieu))
    ra = []
    for e in d.element.body:
        if e.tag.endswith("}p"):
            ra.append(Paragraph(e, d).text)
        elif e.tag.endswith("}tbl"):
            for r in Table(e, d).rows:
                o = []
                for c in r.cells:
                    t = " ".join(c.text.split())
                    if not o or o[-1] != t:
                        o.append(t)
                ra.append("  ".join(o))
    return "\n".join(ra)


def _pdf(du_lieu):
    ct = shutil.which("pdftotext") or next((p for p in (
        r"C:\Program Files\Git\mingw64\bin\pdftotext.exe", r"C:\msys64\ucrt64\bin\pdftotext.exe",
        r"C:\msys64\mingw64\bin\pdftotext.exe") if os.path.exists(p)), None)
    if not ct:
        raise ValueError("Máy này chưa có công cụ đọc PDF. Hãy mở tệp, bôi đen nội dung rồi dán vào ô bên dưới.")
    f = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
    try:
        f.write(du_lieu)
        f.close()
        x = subprocess.run([ct, "-enc", "UTF-8", "-layout", f.name, "-"], capture_output=True, timeout=60)
        return x.stdout.decode("utf-8", "ignore")
    finally:
        os.unlink(f.name)


def doc_tep(ten, du_lieu):
    duoi = ten.lower().rsplit(".", 1)[-1]
    if duoi == "docx":
        s = _docx(du_lieu)
    elif duoi == "pdf":
        s = _pdf(du_lieu)
    elif duoi == "txt":
        s = du_lieu.decode("utf-8-sig", "ignore")
    else:
        raise ValueError("Chỉ đọc được tệp .docx, .pdf (có lớp chữ) và .txt. Tệp .doc cũ: hãy lưu lại thành .docx.")
    s = unicodedata.normalize("NFC", s).replace("\f", "\n").replace("\r", "")
    if len(re.sub(r"\s", "", s)) < 80:
        raise ValueError("Tệp không có lớp chữ (bản quét). Hãy nhập tay hoặc dán nội dung.")
    return s


_MOC = [
    ("thuc_trang", r"(tình trạng|hiện trạng|thực trạng)"),
    ("noi_dung", r"(nội dung (của )?(ý tưởng |sáng kiến |giải pháp)|nội dung giải pháp|mô tả chi tiết bản chất)"),
    ("doi_tuong", r"(khả năng (và quy mô )?áp dụng|phạm vi áp dụng|đối tượng áp dụng|khả năng và quy mô)"),
    ("loi_ich", r"((đánh giá )?hiệu quả,? ?(lợi ích|thực tế|mang lại|dự kiến)|lợi ích (dự kiến|mang lại|thu được)|hiệu quả$)"),
    ("_bo", r"(danh sách những người|những người (đã )?tham gia|danh sách người|cam đoan|cam kết|tài liệu kèm|hồ sơ kèm)"),
]
_DAU = r"^\s*(?:[-+•●▪\uf000-\uf0ff]\s*)?(?:[A-EIVX]{1,4}[.)]|\d(?:\.\d)*[.)]?)?\s*"


def tach_don(s):
    s = re.sub("[\x00-\x08\x0b\x0c\x0e-\x1f\u200b\ufeff]", "", s)
    dong = [l for l in s.split("\n") if l.strip() and not THUA.match(l)]
    ra = {k: "" for k in ("ten", "thuc_trang", "noi_dung", "doi_tuong", "loi_ich", "ngay_nop", "tac_gia", "ty_le")}
    toan = "\n".join(dong)
    m = re.search(r"(?:tạo ra sáng kiến|ĐĂNG KÝ SÁNG KIẾN|đăng ký sáng kiến|tên (?:giải pháp|sáng kiến|ý tưởng))[^\n:]{0,40}:?\s*\n?((?:.+\n){1,5})", toan, re.I)
    if m:
        t = re.split(r"\n\s*(?:[IVXA-E\d]{1,4}[.)]\s*)?(?:MÔ TẢ|Mô tả|Loại giải pháp|Lĩnh vực|\(có thể)", "\n" + m[1])[0]
        ra["ten"] = " ".join(t.split()).strip(" “”\".:;-")
    m = re.search(r"ngày\s*(\d{1,2})\s*tháng\s*(\d{1,2})\s*năm\s*(20\d\d)", toan)
    if m:
        ra["ngay_nop"] = f"{m[3]}-{int(m[2]):02d}-{int(m[1]):02d}"
    # bảng tác giả: "1 Họ Tên ... 40%"
    ten, tl = [], []
    khoi = toan[:toan.find(ra["ten"][:25])] if ra["ten"] and toan.find(ra["ten"][:25]) > 0 else toan[:2500]
    chu = r"[A-ZĐÀ-Ỹ][a-zà-ỹđ]+"
    ds = khoi.split("\n")
    for i, l in enumerate(ds):
        m = re.match(rf"\s*\d{{1,2}}\s+({chu}(?: {chu}){{1,4}})", l)
        if m:
            ten.append(m[1])
            p = re.search(r"(\d{1,3}(?:[.,]\d+)?)\s*%?\s*$", l)
            if not p and i + 1 < len(ds) and not re.match(r"\s*\d{1,2}\s+[A-ZĐ]", ds[i + 1]):
                p = re.search(r"\s(\d{1,3}(?:[.,]\d+)?)\s*%?\s*$", ds[i + 1])   # ô bị ngắt xuống dòng dưới
            tl.append(p[1].replace(",", ".") if p else "")
    ra["tac_gia"] = "\n".join(ten)
    ra["ty_le"] = "\n".join(tl) if any(tl) else ""
    muc, bat = None, {k: [] for k, _ in _MOC}
    for l in dong:
        for k, r in _MOC:
            m = re.match(_DAU + r, l, re.I)
            if m and len(l.strip()) < 160:
                thu_tu = [x for x, _ in _MOC]
                # chỉ đi tới, không quay lui (tránh bắt nhầm câu văn trong nội dung)
                if muc is None or thu_tu.index(k) > thu_tu.index(muc):
                    muc = k
                    l = l.split(":", 1)[1] if ":" in l else ""
                break
        if muc and l.strip():
            bat[muc].append(" ".join(l.split()))
    for k in ("thuc_trang", "noi_dung", "doi_tuong", "loi_ich"):
        t = "\n".join(bat[k])
        ra[k] = re.sub(r"\(có thể\s+kèm theo.*?đang áp dụng\)\s*", "", t, flags=re.S).strip()
    return ra
