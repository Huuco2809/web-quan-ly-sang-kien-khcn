# -*- coding: utf-8 -*-
"""So khớp nội dung tiếng Việt để phát hiện giải pháp trùng / tương tự.

Cách làm: chuẩn hóa chữ (bỏ dấu, thống nhất từ viết tắt và từ đồng nghĩa trong ngành),
tách thành từ và cặp từ, cho trọng số theo độ hiếm (TF-IDF) rồi đo cosine.
Điểm số chỉ là gợi ý để người xét mở hồ sơ ra so sánh, không thay kết luận của Hội đồng.
"""
import math
import re
import unicodedata
from collections import Counter, defaultdict

NGUONG_CAO, NGUONG_VUA, NGUONG_THAP = 0.42, 0.24, 0.13  # hiệu chuẩn trên các cặp trùng đã biết của Công ty


def bo_dau(s):
    s = unicodedata.normalize("NFD", str(s or "").lower().replace("đ", "d").replace("Đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


# cụm từ (đã bỏ dấu) -> dạng thống nhất
_DN = {
    "dn3": "dong nai 3", "dn4": "dong nai 4", "nmtd": "nha may thuy dien", "nmd": "nha may dien",
    "mba": "may bien ap", "mbt": "may bien ap", "may bien the": "may bien ap", "bien the": "bien ap",
    "ac quy": "acquy", "accu": "acquy", "binh dien": "acquy", "battery": "acquy",
    "relay": "role", "ro le": "role", "rele": "role", "sensor": "cam bien", "dau do": "cam bien",
    "theo doi": "giam sat", "monitoring": "giam sat", "alarm": "canh bao", "bao dong": "canh bao",
    "cnn": "cua nhan nuoc", "oht": "o huong tren", "ohd": "o huong duoi", "ccdc": "cong cu dung cu",
    "vttb": "vat tu thiet bi", "bdsc": "bao duong sua chua", "scbd": "bao duong sua chua",
    "sua chua bao duong": "bao duong sua chua", "khlcnt": "ke hoach lua chon nha thau",
    "ttnt": "ai", "tri tue nhan tao": "ai", "tri tue nhan tao ai": "ai", "mnk": "may nen khi",
    "servo": "secvo", "se vo": "secvo", "sec vo": "secvo", "bxct": "banh xe cong tac",
    "web app": "phan mem", "webapp": "phan mem", "app": "phan mem", "trang web": "phan mem", "website": "phan mem",
    "chuong trinh web": "phan mem", "ung dung phan mem": "phan mem", "phan mem ung dung": "phan mem",
    "mb": "may bom", "tu dong hoa": "tu dong", "nuoc ro ri": "nuoc tham", "bom ro ri": "bom tieu tham",
    "tram phan phoi": "tram", "do dao truc": "dao truc", "ban sao so": "digital twin",
    "cbcnv": "nguoi lao dong", "nld": "nguoi lao dong", "gsm": "tin nhan", "sms": "tin nhan",
    "kiem dinh": "hieu chuan", "pccc": "phong chay chua chay", "nct": "nhom cong tac",
    "dieu khien trung tam": "trung tam dieu khien", "dktt": "trung tam dieu khien", "pdktt": "phong trung tam dieu khien",
}
DONG_NGHIA = {tuple(k.split()): v.split() for k, v in _DN.items()}
_DAI = max(map(len, DONG_NGHIA))

# từ không mang nội dung riêng của giải pháp
BO = set("""va cua cho tai cac cua la co khong duoc voi trong khi de tu den theo mot nhung nhu ve o tren duoi
ra vao se da dang bang boi thi ma nay do cung hoac nen phai con neu nham rat hon nhat giua qua lai the bi
1 2 3 4 h1 h2 stt so tinh trang hien hien nay viec nhat""".split())
# từ hành động / tên chung: hạ trọng số
CHUNG = set("""nha may thuy dien dong nai cong ty giai phap sang kien y tuong nghien cuu thiet ke che tao lap dat
cai tao nang cap xay dung ung dung thuc hien bo sung he thong thiet bi phuc vu cong tac su dung to nang cao
hieu qua don vi san xuat van hanh dam bao an toan tin cay""".split())


def tach(text):
    """-> [(dạng thống nhất, chữ gốc)]"""
    goc = re.findall(r"[^\W_]+", unicodedata.normalize("NFC", str(text or "")))
    tu = []
    for g in goc:                                   # H1ĐN4, ĐN3&4, 220kV: tách chữ số dính liền tên nhà máy
        m = re.fullmatch(r"(đn|dn|Đn|ĐN|DN|Dn)(\d)", g)
        tu.append((bo_dau(g), g) if not m else ("dn" + m[2], g))
    ra, i = [], 0
    while i < len(tu):
        for n in range(min(_DAI, len(tu) - i), 0, -1):
            khoa = tuple(t[0] for t in tu[i:i + n])
            if khoa in DONG_NGHIA:
                hien = " ".join(t[1] for t in tu[i:i + n])
                ra += [(x, hien) for x in DONG_NGHIA[khoa]]
                i += n
                break
        else:
            ra.append(tu[i])
            i += 1
    return ra


def dac_trung(text):
    """-> Counter đặc trưng (từ, cặp từ) và chữ gốc để hiển thị"""
    t = tach(text)
    dem, hien = Counter(), {}
    for i, (x, g) in enumerate(t):
        if x in BO or (len(x) == 1 and not x.isdigit()):
            continue
        dem[x] += 0.45                               # từ đơn tiếng Việt dễ nhầm nghĩa: trọng số thấp
        hien.setdefault(x, g)
        if i + 1 < len(t):
            y, h = t[i + 1]
            if y not in BO:
                c = x + " " + y
                w = 1.0 if not (x in CHUNG and y in CHUNG) else 0.12
                dem[c] += w
                hien.setdefault(c, g if g == h else g + " " + h)
    for x in list(dem):
        if x in CHUNG:
            dem[x] *= 0.2
    return dem, hien


class ChiMuc:
    """Chỉ mục trong bộ nhớ. Mỗi tài liệu: khóa, tên, nội dung."""

    def __init__(self, tai_lieu, nen=None):
        self.khoa, ten, nd = [], [], []
        for k, a, b in tai_lieu:
            self.khoa.append(k)
            ten.append(dac_trung(a)[0])
            nd.append(dac_trung(f"{a}. {b}" if b else a)[0])
        n = len(ten)
        df = Counter()
        for d in nd:
            df.update(d.keys())
        if nen:                                   # dùng chung độ hiếm của từ với chỉ mục nền
            df.update(nen.df)
            n += nen.n
        self.n, self.df = n, df
        self.idf = {t: math.log((n + 1) / (c + 0.5)) + 0.3 for t, c in df.items()}
        self.idf_moi = math.log(n + 1) + 0.6
        self.ten = self._chi_muc(ten)
        self.nd = self._chi_muc(nd)
        self.v_ten = ten

    def _vec(self, d):
        v = {t: (1 + math.log(c) if c > 1 else c) * self.idf.get(t, self.idf_moi) for t, c in d.items()}
        chuan = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {t: x / chuan for t, x in v.items()}

    def _chi_muc(self, ds):
        inv = defaultdict(list)
        for i, d in enumerate(ds):
            for t, w in self._vec(d).items():
                inv[t].append((i, w))
        return inv

    @staticmethod
    def _cos(inv, v):
        diem = defaultdict(float)
        for t, w in v.items():
            for i, x in inv.get(t, ()):
                diem[i] += w * x
        return diem

    def tim(self, ten, noi_dung="", toi_da=20, nguong=NGUONG_THAP, loc=None):
        d_ten, h1 = dac_trung(ten)
        d_nd, h2 = dac_trung(f"{ten}. {noi_dung}" if noi_dung else ten)
        v_ten, v_nd = self._vec(d_ten), self._vec(d_nd)
        a = self._cos(self.ten, v_ten)               # tên so với tên
        b = self._cos(self.nd, v_nd)                 # toàn văn so với toàn văn
        co_nd = bool(str(noi_dung or "").strip())
        kq = []
        for i in set(a) | set(b):
            x, y = a.get(i, 0.0), b.get(i, 0.0)
            # tên rất giống hoặc nội dung rất giống đều phải nổi lên
            s = max(x, 0.6 * x + 0.4 * y, (0.25 * x + 0.75 * y) if co_nd else 0)
            if s >= nguong and (loc is None or loc(self.khoa[i])):
                kq.append((s, x, y, i))
        kq.sort(reverse=True)
        ra = []
        hien = {**h2, **h1}
        for s, x, y, i in kq[:toi_da]:
            chung = [(v_ten.get(t, 0) * self.idf.get(t, 1), t) for t in d_ten if t in self.v_ten[i] and t not in CHUNG]
            tu = []
            for _, t in sorted(chung, key=lambda z: (-len(z[1].split()), -z[0])):
                g = hien.get(t, t)
                if all(p in CHUNG for p in t.split()) or any(g.lower() in u.lower() for u in tu):
                    continue
                tu.append(g)
            ra.append({"khoa": self.khoa[i], "diem": round(min(s, 1.0), 3), "diem_ten": round(min(x, 1.0), 3),
                       "diem_nd": round(min(y, 1.0), 3), "tu_chung": tu[:8], "muc": muc(s)})
        return ra


def muc(s):
    return "cao" if s >= NGUONG_CAO else "vua" if s >= NGUONG_VUA else "thap"


def giong_ten(a, b):
    """Độ giống hai tên, không cần chỉ mục (dùng khi ghép hồ sơ)."""
    x, y = dac_trung(a)[0], dac_trung(b)[0]
    tu = sum(min(x[t], y[t]) for t in x if t in y)
    return 2 * tu / ((sum(x.values()) + sum(y.values())) or 1)
