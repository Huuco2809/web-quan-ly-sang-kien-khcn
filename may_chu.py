# -*- coding: utf-8 -*-
"""Máy chủ cục bộ: chỉ nghe tại 127.0.0.1, không gửi dữ liệu ra ngoài.  Chạy: python may_chu.py"""
import base64
import io
import json
import os
import re
import sqlite3
import sys
import threading
import traceback
import urllib.parse
import urllib.request
import webbrowser
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import csdl
import dieu_hanh
import quan_tri
import doc_don
import so_khop
import tieu_chi

GOC = os.path.dirname(os.path.abspath(__file__))
CONG = int(os.environ.get("SKKHCN_CONG", "8765"))
SAO = os.path.join(os.path.dirname(os.path.dirname(csdl.TEP)), "sao_luu") if os.environ.get("SKKHCN_DB") else os.path.join(GOC, "sao_luu")
KIEU = {".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml"}
khoa_ghi, khoa_cm = threading.RLock(), threading.RLock()
_cm = {"tv": None, "hs": None, "phien": 0, "hs_phien": -1}


Loi = dieu_hanh.Loi


# ---------------------------------------------------------------- so khớp
def _nd(r):
    return " ".join(r[k] or "" for k in ("thuc_trang", "noi_dung"))


def chi_muc():
    with khoa_cm:
        c = csdl.mo()
        try:
            if _cm["tv"] is None:
                _cm["tv"] = so_khop.ChiMuc([(r["id"], r["ten"], r["noi_dung"] or "") for r in c.execute("SELECT id,ten,noi_dung FROM thu_vien")])
            if _cm["hs_phien"] != _cm["phien"]:
                p = _cm["phien"]
                _cm["hs"] = so_khop.ChiMuc([(r["id"], r["ten"], _nd(r)) for r in c.execute("SELECT id,ten,thuc_trang,noi_dung FROM ho_so WHERE da_xoa=0")], nen=_cm["tv"])
                _cm["hs_phien"] = p
            return _cm["hs"], _cm["tv"]
        finally:
            c.close()


def _tach(s):
    return {so_khop.bo_dau(x).strip() for x in re.split(r"[\n,;]", s or "") if len(x.strip()) > 4}


def tim_trung(c, h, bo_id=None, moc=None, sl=8):
    ten = str(h.get("ten") or "").strip()
    if len(ten) < 5:
        raise Loi("Cần nhập tên giải pháp (từ 5 ký tự) để kiểm tra trùng lặp.")
    hs, tv = chi_muc()
    nd, tg = _nd({k: h.get(k) for k in ("thuc_trang", "noi_dung")}), _tach(h.get("tac_gia"))
    ds = {r["id"]: r for r in danh_sach(c)}
    ra = {"cty": [], "gc1": [], "evn": [], "chi_ten": len(nd.strip()) < 40}
    for x in hs.tim(ten, nd, sl, loc=lambda k: k != bo_id and k in ds):
        r = ds[x["khoa"]]
        ra["cty"].append({**x, "id": r["id"], "ma": r["ma"], "ten": r["ten"], "nam": r["nam"], "loai": r["loai"], "tac_gia": r["tac_gia"], "tt": r["tt"], "khong_cn": r["khong_cn"],
                          "cung_tg": bool(tg & _tach(r["tac_gia"])), "ngay_som": r["ngay_som"], "chi_nam": bool(r["ngay_som"] and r.get("chi_nam")), "sau_moc": bool(moc and r["ngay_som"] and r["ngay_som"] >= moc)})
    g1 = {r[0] for r in c.execute("SELECT id FROM thu_vien WHERE trong_genco1=1")}
    for nhom, loc in (("gc1", lambda k: k in g1), ("evn", lambda k: k not in g1)):
        for x in tv.tim(ten, nd, sl, loc=loc):
            r = dict(c.execute("SELECT * FROM thu_vien WHERE id=?", (x["khoa"],)).fetchone())
            r["noi_dung"] = (r["noi_dung"] or "")[:1500]
            ra[nhom].append({**x, **r, "ma": f"Thư viện {r['bo']}", "khong_cn": (r["ket_qua"] or "").strip() == "Không"})
    return ra


# ---------------------------------------------------------------- dữ liệu
def danh_sach(c, xoa=0):
    xs = {}
    for x in c.execute("SELECT * FROM xet ORDER BY COALESCE(ngay,'0000'),id"):
        xs.setdefault(x["ho_so_id"], []).append(x)
    ra = []
    for r in c.execute("SELECT id,ma,loai,ten,nam,don_vi,tac_gia,ngay_nop_yt,ngay_ap_dung,ngay_nop_cn,tien_do,can_xac_minh FROM ho_so WHERE da_xoa=? ORDER BY nam DESC,id DESC", (xoa,)):
        d, l = dict(r), xs.get(r["id"], [])
        d["tt"] = {x["cap"]: x["ket_qua"] for x in l}
        d["vb"] = " | ".join(x["van_ban"] for x in l if x["van_ban"])
        d["ngay_som"] = min([z for z in [d["ngay_nop_yt"]] + [x["ngay"] for x in l] if z], default=None)
        d["chi_nam"] = not d["ngay_som"] and bool(d["nam"])
        d["ngay_som"] = d["ngay_som"] or (f"{d['nam']}-01-01" if d["nam"] else None)
        d["ngay_yt"] = max([x["ngay"] for x in l if x["cap"] == "yt" and x["ngay"]], default=None)
        d["khong_cn"] = "khong" in d["tt"].values()
        ra.append(d)
    return ra


def chi_tiet(c, i):
    r = c.execute("SELECT * FROM ho_so WHERE id=?", (i,)).fetchone()
    if not r:
        raise Loi("Không tìm thấy hồ sơ.")
    d = dict(r)
    d["xet"] = [dict(x) for x in c.execute("SELECT * FROM xet WHERE ho_so_id=? ORDER BY COALESCE(ngay,'9999'),id", (i,))]
    d["kiem_tra"] = [{**dict(x), "tra_loi": json.loads(x["tra_loi"] or "{}"), "trung": json.loads(x["trung"] or "{}"), "ket_luan": json.loads(x["ket_luan"] or "{}")}
                     for x in c.execute("SELECT * FROM kiem_tra WHERE ho_so_id=? ORDER BY id DESC", (i,))]
    d["co_so"] = bool(c.execute("SELECT 1 FROM dh WHERE ho_so_id=?", (i,)).fetchone())
    return d


def viec_can_lam(ds):
    nay, ra = date.today(), []
    for h in ds:
        t = h["tt"]
        if h["loai"] == "NH":
            continue
        them = lambda nhom, mo_ta: ra.append(dict(nhom=nhom, id=h["id"], ma=h["ma"], ten=h["ten"], mo_ta=mo_ta))
        if t.get("yt") == "cho_xet":
            them("yt", "Đơn ý tưởng nộp " + _vn(h["ngay_nop_yt"]))
        if h["loai"] == "SK" and h["ngay_nop_cn"] and not t.get("cty") and not t.get("gc1"):
            them("cn", "Đã nộp đơn công nhận " + _vn(h["ngay_nop_cn"]))
        if "cho_qd" in t.values():
            them("qd", "Hội đồng đã đề nghị công nhận, chờ quyết định")
        if t.get("gc1") == "cho_xet" or t.get("evn") == "cho_xet":
            them("g1", "Đã trình cấp trên, chờ kết quả")
        a = tieu_chi.doc_ngay(h["ngay_ap_dung"])
        if a and not h["ngay_nop_cn"] and not t.get("cty"):
            d3, d12 = tieu_chi.cong_thang(a, 3), tieu_chi.cong_thang(a, 12)
            if nay > d12:
                them("han", f"Quá 12 tháng áp dụng ({_vn(d12.isoformat())}), nộp đơn phải kèm giải trình")
            elif nay >= d3:
                them("han", f"Đã đủ 03 tháng áp dụng, nên nộp đơn trước {_vn(d12.isoformat())}")
        if h["loai"] == "SK" and t.get("yt") == "cong_nhan" and not t.get("cty") and not t.get("gc1") and not a and not h["ngay_nop_cn"] and h["ngay_yt"]:
            y = tieu_chi.doc_ngay(h["ngay_yt"])
            if y and h["nam"] and h["nam"] >= 2024 and nay > tieu_chi.cong_thang(y, 12):
                them("cham", f"Ý tưởng công nhận {_vn(h['ngay_yt'])}, trên 12 tháng chưa có đơn công nhận sáng kiến")
        if h["can_xac_minh"]:
            them("xm", h["can_xac_minh"])
    return ra


def _vn(s):
    d = tieu_chi.doc_ngay(s)
    return d.strftime("%d/%m/%Y") if d else "chưa rõ ngày"


def ghi(c, viec, i=None, ct=""):
    c.execute("INSERT INTO nhat_ky(viec,ho_so_id,chi_tiet) VALUES(?,?,?)", (viec, i, ct))


def _ngay_hop_le(v, ten):
    if v in (None, ""):
        return None
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", str(v)) or not tieu_chi.doc_ngay(v):
        raise Loi(f"{ten} không hợp lệ.")
    return v


def luu_ho_so(c, d):
    ten = " ".join(str(d.get("ten") or "").split())
    if len(ten) < 5:
        raise Loi("Tên giải pháp phải từ 5 ký tự.")
    if d.get("loai") not in csdl.LOAI:
        raise Loi("Chưa chọn loại hồ sơ.")
    nam = tieu_chi.nguyen(d.get("nam")) or date.today().year
    if not 2000 <= nam <= 2100:
        raise Loi("Năm không hợp lệ.")
    v = {k: (str(d[k]).strip() or None) if d.get(k) is not None else None for k in csdl.COT}
    v.update(ten=ten, nam=nam)
    for k, t in (("ngay_nop_yt", "Ngày nộp đơn ý tưởng"), ("ngay_ap_dung", "Ngày bắt đầu áp dụng"), ("ngay_nop_cn", "Ngày nộp đơn công nhận")):
        v[k] = _ngay_hop_le(d.get(k), t)
    if d.get("id"):
        cu = c.execute("SELECT * FROM ho_so WHERE id=?", (d["id"],)).fetchone()
        if not cu:
            raise Loi("Không tìm thấy hồ sơ.")
        if d.get("sua_luc_cu", cu["sua_luc"]) != cu["sua_luc"]:
            raise Loi("Hồ sơ vừa được sửa ở cửa sổ khác. Mở lại hồ sơ rồi sửa tiếp.")
        if v["loai"] != cu["loai"] and c.execute("SELECT 1 FROM dh WHERE ho_so_id=?", (d["id"],)).fetchone():
            raise Loi("Hồ sơ đang có trong sổ điều hành nên không đổi loại được.")
        doi = [k for k in csdl.COT if k in d and (cu[k] or None) != (v[k] or None)]
        if doi:
            c.execute(f"UPDATE ho_so SET {','.join(k + '=?' for k in doi)}, sua_luc=? WHERE id=?", [v[k] for k in doi] + [datetime.now().isoformat(sep=" "), d["id"]])
            ghi(c, "Sửa hồ sơ", d["id"], json.dumps({k: [cu[k], v[k]] for k in doi}, ensure_ascii=False))
        i = d["id"]
    else:
        dau = f"{v['loai']}-{nam}-"
        n = max([int(r[0].rsplit("-", 1)[1]) for r in c.execute("SELECT ma FROM ho_so WHERE ma LIKE ?", (dau + "%",))], default=0) + 1
        v["nguon"] = v["nguon"] or "Nhập trên trang web"
        v["don_vi"] = v["don_vi"] or "Công ty Thủy điện Đồng Nai"
        i = c.execute(f"INSERT INTO ho_so(ma,{','.join(csdl.COT)}) VALUES(?{',?' * len(csdl.COT)})", [f"{dau}{n:03d}"] + [v[k] for k in csdl.COT]).lastrowid
        if d.get("cho_xet"):
            c.execute("INSERT INTO xet(ho_so_id,cap,ket_qua,nguon) VALUES(?,?,?,?)", (i, "gc1" if v["loai"] == "NV" else "yt", "cho_xet", "Nhập trên trang web"))
        ghi(c, "Thêm hồ sơ", i, ten)
    _cm["phien"] += 1
    return i


def luu_xet(c, d):
    if d.get("cap") not in csdl.CAP or d.get("ket_qua") not in csdl.KET_QUA:
        raise Loi("Chọn cấp xét và kết quả.")
    if not c.execute("SELECT 1 FROM ho_so WHERE id=?", (d.get("ho_so_id"),)).fetchone():
        raise Loi("Không tìm thấy hồ sơ.")
    vb = str(d.get("van_ban") or "").strip()
    ngay = _ngay_hop_le(d.get("ngay"), "Ngày xét")
    if d["ket_qua"] not in ("cho_xet", "chua_ro") and not (vb and ngay):
        raise Loi("Kết quả đã xét phải có số biên bản hoặc quyết định và ngày.")
    g = (d["cap"], d["ket_qua"], ngay, vb, str(d.get("y_kien") or "").strip(), "Nhập trên trang web")
    if d.get("id"):
        cu = c.execute("SELECT * FROM xet WHERE id=? AND ho_so_id=?", (d["id"], d["ho_so_id"])).fetchone()
        if not cu:
            raise Loi("Không tìm thấy lần xét.")
        c.execute("UPDATE xet SET cap=?,ket_qua=?,ngay=?,van_ban=?,y_kien=?,nguon=? WHERE id=?", g[:5] + (cu["nguon"] or g[5], d["id"]))
        ghi(c, "Sửa lần xét", d["ho_so_id"], json.dumps(dict(cu), ensure_ascii=False))
    else:
        # lần "chờ xét" cùng cấp được thay bằng kết quả mới
        c.execute("DELETE FROM xet WHERE ho_so_id=? AND cap=? AND ket_qua='cho_xet' AND ngay IS NULL", (d["ho_so_id"], d["cap"]))
        c.execute("INSERT INTO xet(cap,ket_qua,ngay,van_ban,y_kien,nguon,ho_so_id) VALUES(?,?,?,?,?,?,?)", g + (d["ho_so_id"],))
        ghi(c, "Thêm kết quả xét", d["ho_so_id"], json.dumps(g, ensure_ascii=False))


def sao_luu(nhan):
    os.makedirs(SAO, exist_ok=True)
    f = os.path.join(SAO, f"sangkien_{datetime.now():%Y%m%d_%H%M%S}_{nhan}.db")
    a, b = csdl.mo(), sqlite3.connect(f)
    with b:
        a.backup(b)
    b.close(); a.close()
    if nhan == "tudong":
        for x in sorted(x for x in os.listdir(SAO) if x.endswith("_tudong.db"))[:-20]:
            os.remove(os.path.join(SAO, x))
    return f


def ds_sao_luu():
    return [dict(ten=x, kb=os.path.getsize(os.path.join(SAO, x)) // 1024) for x in sorted(os.listdir(SAO), reverse=True) if x.endswith(".db")] if os.path.isdir(SAO) else []


def xuat_excel(c):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = Workbook()

    def trang(ten, cot, rong, dong):
        ws = wb.create_sheet(ten)
        ws.append(cot)
        for r in dong:
            ws.append([re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", x) if isinstance(x, str) else x for x in r])
        for hang in ws.iter_rows():
            for o in hang:
                o.alignment = Alignment(wrap_text=True, vertical="top")
                o.font = Font(name="Times New Roman", size=11, bold=o.row == 1, color="FFFFFF" if o.row == 1 else "000000")
                if o.row == 1:
                    o.fill = PatternFill("solid", fgColor="0B4F8A")
                elif isinstance(o.value, str):
                    o.data_type = "s"            # không để chuỗi bắt đầu bằng "=" thành công thức
        for i, w in enumerate(rong, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
    wb.remove(wb.active)
    kq = lambda t, k: csdl.KET_QUA.get(t.get(k), "")
    ct = {r["id"]: r for r in c.execute("SELECT * FROM ho_so")}
    trang("Hồ sơ", ["Mã", "Loại", "Tên", "Năm", "Tác giả", "Tỷ lệ %", "Ngày nộp ý tưởng", "Xét ý tưởng", "Ngày áp dụng", "Ngày nộp công nhận", "Cấp Công ty", "Cấp EVNGENCO1", "Cấp EVN", "Tiến độ", "Ghi chú", "Cần xác minh", "Nguồn"],
          [14, 18, 60, 7, 26, 9, 13, 22, 13, 13, 22, 22, 22, 26, 30, 30, 40],
          [[h["ma"], csdl.LOAI[h["loai"]], h["ten"], h["nam"], h["tac_gia"], ct[h["id"]]["ty_le"], h["ngay_nop_yt"], kq(h["tt"], "yt"), h["ngay_ap_dung"], h["ngay_nop_cn"], kq(h["tt"], "cty"), kq(h["tt"], "gc1"), kq(h["tt"], "evn"),
            h["tien_do"], ct[h["id"]]["ghi_chu"], h["can_xac_minh"], ct[h["id"]]["nguon"]] for h in danh_sach(c)])
    trang("Các lần xét", ["Mã", "Tên", "Cấp", "Kết quả", "Ngày", "Văn bản", "Ý kiến Hội đồng", "Nguồn"], [14, 50, 18, 26, 12, 36, 70, 40],
          [[r["ma"], r["ten"], csdl.CAP[r["cap"]], csdl.KET_QUA[r["ket_qua"]], r["ngay"], r["van_ban"], r["y_kien"], r["nguon"]] for r in c.execute("SELECT h.ma,h.ten,x.* FROM xet x JOIN ho_so h ON h.id=x.ho_so_id WHERE h.da_xoa=0 ORDER BY h.id,x.ngay")])
    trang("Phiếu kiểm tra", ["Mã", "Tên", "Loại kiểm tra", "Kết luận đề xuất", "Lúc"], [14, 60, 20, 50, 20],
          [[r["ma"], r["ten"], {"trien_khai": "Triển khai", "cong_nhan": "Công nhận", "nhiem_vu": "Nhiệm vụ KHCN"}[r["loai"]], json.loads(r["ket_luan"])["ket_luan"], r["luc"]] for r in c.execute("SELECT h.ma,h.ten,k.* FROM kiem_tra k JOIN ho_so h ON h.id=k.ho_so_id WHERE h.da_xoa=0 ORDER BY k.id DESC")])
    dieu_hanh.trang_excel(c, trang, danh_sach(c))
    quan_tri.trang_excel(c, trang)
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


# ---------------------------------------------------------------- HTTP
class XuLy(BaseHTTPRequestHandler):
    server_version = "SKKHCN"

    def log_message(self, *a):
        pass

    def tra(self, ma, du_lieu, kieu="application/json", them=()):
        b = du_lieu if isinstance(du_lieu, bytes) else json.dumps(du_lieu, ensure_ascii=False).encode()
        self.send_response(ma)
        self.send_header("Content-Type", kieu + ("; charset=utf-8" if kieu.startswith(("text", "application/json")) else ""))
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        for k, v in them:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)

    def hop_le(self):
        # chặn trang web khác gọi vào máy chủ cục bộ (DNS rebinding, CSRF)
        return self.headers.get("Host") in (f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}")

    def chay(self, ham):
        if not self.hop_le():
            return self.tra(403, {"loi": "Địa chỉ truy cập không hợp lệ."})
        c = csdl.mo()
        try:
            ham(c)
        except Loi as e:
            c.rollback()
            self.tra(400, {"loi": str(e)})
        except (ConnectionAbortedError, BrokenPipeError):
            pass
        except Exception:
            c.rollback()
            traceback.print_exc()
            self.tra(500, {"loi": "Có lỗi khi xử lý. Xem cửa sổ máy chủ để biết chi tiết."})
        finally:
            c.close()

    def do_GET(self):
        self.chay(self._get)

    def do_POST(self):
        self.chay(self._post)

    def _get(self, c):
        u = urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        p = u.path
        if p == "/api/ping":
            return self.tra(200, {"ung_dung": "SKKHCN"})
        if p == "/api/khoi_dong":
            return self.tra(200, dict(loai=csdl.LOAI, cap=csdl.CAP, ket_qua=csdl.KET_QUA, cau_hoi=tieu_chi.CAU_HOI, uu_tien=tieu_chi.UU_TIEN, dh=dict(bang=dieu_hanh.BANG, cap=dieu_hanh.CAP, trang_thai=dieu_hanh.TRANG_THAI, ky=dieu_hanh.KY, loai_hop=dieu_hanh.LOAI_HOP, bat_buoc=dieu_hanh.BAT_BUOC, nhom_kh=quan_tri.NHOM_KH)))
        if p == "/api/ho_so":
            ds = danh_sach(c)
            tv = {("gc1" if r[0] else "evn"): r[1] for r in c.execute("SELECT trong_genco1,count(*) FROM thu_vien GROUP BY 1")}
            nap = c.execute("SELECT gia_tri FROM thong_tin WHERE khoa='nap_luc'").fetchone()
            return self.tra(200, dict(ds=ds, viec=viec_can_lam(ds), moc=[m for m in dieu_hanh.tong_quan(c, ds)["moc"] if m["tt"] in ("qua", "sap")], thu_vien=tv, nap_luc=nap[0] if nap else None))
        if m := re.fullmatch(r"/api/ho_so/(\d+)", p):
            return self.tra(200, chi_tiet(c, int(m[1])))
        if p == "/api/dh":
            return self.tra(200, {**dieu_hanh.tong_quan(c, danh_sach(c)), "qt": quan_tri.tong_quan(c)})
        if m := re.fullmatch(r"/api/dh/(\d+)", p):
            return self.tra(200, dieu_hanh.chi_tiet(c, int(m[1])))
        if p == "/api/thu_vien":
            tu = [t for t in so_khop.bo_dau(q.get("q", "")).split() if t]
            ra = []
            for r in c.execute("SELECT * FROM thu_vien" + {"gc1": " WHERE trong_genco1=1", "evn": " WHERE trong_genco1=0"}.get(q.get("nhom"), "") + " ORDER BY nam DESC,id"):
                if not tu or all(t in so_khop.bo_dau(f"{r['ten']} {r['don_vi']} {r['tac_gia']} {r['nam']} {r['van_ban']}") for t in tu):
                    ra.append(r)
            t = max(tieu_chi.nguyen(q.get("trang")) or 1, 1)
            return self.tra(200, dict(tong=len(ra), ds=[dict(r) for r in ra[(t - 1) * 50:t * 50]]))
        if p == "/api/sao_luu":
            return self.tra(200, dict(ds=ds_sao_luu(), thu_muc=SAO, nhat_ky=[dict(r) for r in c.execute("SELECT n.*,h.ma FROM nhat_ky n LEFT JOIN ho_so h ON h.id=n.ho_so_id ORDER BY n.id DESC LIMIT 60")], da_xoa=danh_sach(c, 1)))
        if p == "/api/xuat.xlsx":
            return self.tra(200, xuat_excel(c), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", [("Content-Disposition", f'attachment; filename="SKKHCN_{date.today():%Y%m%d}.xlsx"')])
        if p == "/api/ke_hoach.xlsx":
            if not re.fullmatch(r"20[1-9]\d", q.get("nam", "")):
                raise Loi("Chọn năm kế hoạch.")
            return self.tra(200, quan_tri.bieu_ke_hoach(c, int(q["nam"])), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", [("Content-Disposition", f'attachment; filename="Dang_ky_KH_KHCN_{q["nam"]}.xlsx"')])
        f = os.path.normpath(os.path.join(GOC, "web", "index.html" if p == "/" else urllib.parse.unquote(p).lstrip("/")))
        duoi = os.path.splitext(f)[1]
        if f.startswith(os.path.join(GOC, "web") + os.sep) and os.path.isfile(f) and duoi in KIEU:
            with open(f, "rb") as t:
                return self.tra(200, t.read(), KIEU[duoi])
        self.tra(404, {"loi": "Không có trang này."})

    def _post(self, c):
        if self.headers.get("X-SKKHCN") != "1":
            return self.tra(403, {"loi": "Yêu cầu không hợp lệ."})
        n = int(self.headers.get("Content-Length") or 0)
        if n > 60_000_000:
            raise Loi("Tệp quá lớn (tối đa khoảng 40 MB).")
        try:
            d = json.loads(self.rfile.read(n) or b"{}")
            assert isinstance(d, dict)
        except (ValueError, AssertionError):
            raise Loi("Dữ liệu gửi lên không đúng định dạng.")
        p = self.path
        if p == "/api/doc_don":
            try:
                s = doc_don.doc_tep(str(d.get("ten") or ""), base64.b64decode(d.get("tep") or ""))
            except Exception as e:
                raise Loi(f"Không đọc được tệp: {e}")
            r = doc_don.tach_don(s)
            r["van_ban"] = s[:60000]
            r["it_chu"] = len(re.sub(r"\s", "", s)) < 300
            return self.tra(200, r)
        if p == "/api/trung":
            h = d.get("ho_so") or {}
            moc = min([x for x in (h.get("ngay_nop_cn"), h.get("ngay_ap_dung")) if x], default=None) if d.get("loai") == "cong_nhan" else None
            return self.tra(200, tim_trung(c, h, d.get("bo_id"), moc))
        if p == "/api/danh_gia":
            if d.get("loai") not in tieu_chi.CAU_HOI:
                raise Loi("Loại kiểm tra không hợp lệ.")
            return self.tra(200, tieu_chi.danh_gia(d["loai"], d.get("ho_so") or {}, d.get("tra_loi") or {}, d.get("trung") or [], bool(d.get("da_so"))))
        with khoa_ghi:
            if p == "/api/ho_so":
                i = luu_ho_so(c, d)
                c.commit()
                return self.tra(200, {"id": i})
            if p == "/api/dh/tao":
                i = d.get("ho_so_id") or luu_ho_so(c, {k: d.get(k) for k in ("loai", "ten", "nam")})
                dieu_hanh.luu(c, {**d, "bang": "dh", "ho_so_id": i}, ghi)
                c.commit()
                return self.tra(200, {"id": i})
            if p == "/api/dh/luu":
                i = dieu_hanh.luu(c, d, ghi)
                c.commit()
                return self.tra(200, {"id": i})
            if p == "/api/xet":
                luu_xet(c, d)
            elif p == "/api/xoa_xet":
                r = c.execute("SELECT * FROM xet WHERE id=?", (d.get("id"),)).fetchone()
                if r:
                    c.execute("DELETE FROM xet WHERE id=?", (r["id"],))
                    ghi(c, "Xóa lần xét", r["ho_so_id"], json.dumps(dict(r), ensure_ascii=False))
            elif p in ("/api/xoa", "/api/khoi_phuc"):
                c.execute("UPDATE ho_so SET da_xoa=? WHERE id=?", (int(p == "/api/xoa"), d.get("id")))
                ghi(c, "Đưa vào thùng rác" if p == "/api/xoa" else "Khôi phục", d.get("id"))
                _cm["phien"] += 1
            elif p == "/api/kiem_tra":
                if d.get("loai") not in tieu_chi.CAU_HOI:
                    raise Loi("Loại kiểm tra không hợp lệ.")
                h = chi_tiet(c, d.get("ho_so_id"))
                kl = tieu_chi.danh_gia(d["loai"], h, d.get("tra_loi") or {}, d.get("trung") or [], bool(d.get("da_so")))
                c.execute("INSERT INTO kiem_tra(ho_so_id,loai,tra_loi,ket_luan,trung) VALUES(?,?,?,?,?)", (h["id"], d["loai"], json.dumps(d.get("tra_loi") or {}, ensure_ascii=False), json.dumps(kl, ensure_ascii=False), json.dumps(d.get("trung") or [], ensure_ascii=False)))
                ghi(c, "Lưu phiếu kiểm tra", h["id"], kl["ket_luan"])
            elif p == "/api/dh/du_hop":
                quan_tri.luu_du(c, d, ghi)
            elif p == "/api/dh/them_muc":
                quan_tri.them_muc(c, d, ghi)
            elif p == "/api/dh/xoa":
                dieu_hanh.xoa(c, d, ghi)
            elif p == "/api/dh/ngay_le":
                dieu_hanh.luu_ngay_le(c, d.get("ngay_le"), ghi)
            elif p == "/api/sao_luu":
                f = sao_luu("thucong")
                return self.tra(200, {"tep": os.path.basename(f)})
            else:
                return self.tra(404, {"loi": "Không có chức năng này."})
            c.commit()
        self.tra(200, {"ok": True})


class MayChu(ThreadingHTTPServer):
    allow_reuse_address = False      # trên Windows, True cho phép hai tiến trình cùng chiếm một cổng
    daemon_threads = True


def main():
    dia_chi = f"http://127.0.0.1:{CONG}/"
    mo_trang = "--khong-mo" not in sys.argv
    try:
        may = MayChu(("127.0.0.1", CONG), XuLy)
    except OSError:
        try:
            if json.load(urllib.request.urlopen(dia_chi + "api/ping", timeout=3)).get("ung_dung") == "SKKHCN":
                print("Trang web đang chạy sẵn, mở lại trình duyệt.")
                if mo_trang:
                    webbrowser.open(dia_chi)
                return
        except Exception:
            pass
        print(f"Cổng {CONG} đang bị chương trình khác dùng. Đặt biến môi trường SKKHCN_CONG sang số khác rồi chạy lại.")
        input("Nhấn Enter để đóng.")
        return
    if os.path.exists(csdl.TEP) and not any(f"_{date.today():%Y%m%d}_"[1:-1] in x["ten"] and "tudong" in x["ten"] for x in ds_sao_luu()):
        sao_luu("tudong")
    threading.Thread(target=chi_muc, daemon=True).start()
    print(f"Trang quản lý sáng kiến, KHCN đang chạy tại {dia_chi}\nGiữ cửa sổ này mở khi sử dụng; đóng cửa sổ để tắt.")
    if mo_trang:
        webbrowser.open(dia_chi)
    try:
        may.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
