# -*- coding: utf-8 -*-
"""Cơ sở dữ liệu SQLite: lược đồ và các hàm dùng chung."""
import os
import sqlite3

import dieu_hanh
import quan_tri

GOC = os.path.dirname(os.path.abspath(__file__))
TEP = os.environ.get("SKKHCN_DB") or os.path.join(GOC, "du_lieu", "sangkien.db")

LUOC_DO = """
CREATE TABLE IF NOT EXISTS ho_so(
  id INTEGER PRIMARY KEY, ma TEXT UNIQUE, loai TEXT NOT NULL, ten TEXT NOT NULL, nam INTEGER,
  don_vi TEXT, tac_gia TEXT, ty_le TEXT, tham_gia TEXT,
  thuc_trang TEXT, noi_dung TEXT, doi_tuong TEXT, loi_ich TEXT,
  ngay_nop_yt TEXT, ngay_ap_dung TEXT, ngay_nop_cn TEXT,
  tien_do TEXT, ghi_chu TEXT, can_xac_minh TEXT, nguon TEXT,
  da_xoa INTEGER DEFAULT 0, tao_luc TEXT DEFAULT (datetime('now','localtime')), sua_luc TEXT);
CREATE TABLE IF NOT EXISTS xet(
  id INTEGER PRIMARY KEY, ho_so_id INTEGER NOT NULL REFERENCES ho_so(id), cap TEXT NOT NULL, ket_qua TEXT NOT NULL,
  ngay TEXT, van_ban TEXT, y_kien TEXT, nguon TEXT);
CREATE TABLE IF NOT EXISTS thu_vien(
  id INTEGER PRIMARY KEY, bo TEXT NOT NULL, ten TEXT NOT NULL, don_vi TEXT, tac_gia TEXT, nam TEXT, cap TEXT,
  ket_qua TEXT, van_ban TEXT, noi_dung TEXT, trong_genco1 INTEGER DEFAULT 0, nguon TEXT);
CREATE TABLE IF NOT EXISTS kiem_tra(
  id INTEGER PRIMARY KEY, ho_so_id INTEGER NOT NULL REFERENCES ho_so(id), loai TEXT NOT NULL,
  tra_loi TEXT, ket_luan TEXT, trung TEXT, nguoi TEXT, luc TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE IF NOT EXISTS nhat_ky(
  id INTEGER PRIMARY KEY, luc TEXT DEFAULT (datetime('now','localtime')), viec TEXT, ho_so_id INTEGER, chi_tiet TEXT);
CREATE TABLE IF NOT EXISTS thong_tin(khoa TEXT PRIMARY KEY, gia_tri TEXT);
CREATE INDEX IF NOT EXISTS i_xet ON xet(ho_so_id);
CREATE INDEX IF NOT EXISTS i_kt ON kiem_tra(ho_so_id);
"""
COT = ["loai", "ten", "nam", "don_vi", "tac_gia", "ty_le", "tham_gia", "thuc_trang", "noi_dung", "doi_tuong", "loi_ich",
       "ngay_nop_yt", "ngay_ap_dung", "ngay_nop_cn", "tien_do", "ghi_chu", "can_xac_minh", "nguon"]
LOAI = {"SK": "Ý tưởng, sáng kiến", "DM": "Đổi mới sáng tạo / CCHC", "NV": "Đề tài, nhiệm vụ KHCN", "DV": "Dịch vụ KHCN", "NH": "Góp ý Ngày hội ý tưởng"}
CAP = {"yt": "Xét ý tưởng", "cty": "Cấp Công ty", "gc1": "Cấp EVNGENCO1", "evn": "Cấp EVN"}
KET_QUA = {
    "cong_nhan": "Công nhận", "cong_nhan_dmst": "Công nhận ý tưởng ĐMST/CCHC", "khong": "Không công nhận",
    "xet_lai": "Yêu cầu làm rõ, xét lại", "cho_qd": "Hội đồng đề nghị công nhận, chờ quyết định",
    "cho_xet": "Đã trình, chờ xét", "chua_ro": "Đã xét, chưa rõ kết quả", "ghi_nhan": "Ghi nhận, thưởng ý tưởng",
    "khong_thuong": "Không thưởng ý tưởng",
}


def mo(tep=None):
    tep = tep or TEP
    os.makedirs(os.path.dirname(tep), exist_ok=True)
    c = sqlite3.connect(tep, timeout=15)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.executescript(LUOC_DO + dieu_hanh.LUOC_DO + quan_tri.LUOC_DO)
    quan_tri.nang_cap(c)
    return c
