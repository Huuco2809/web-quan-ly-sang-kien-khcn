# -*- coding: utf-8 -*-
"""Sổ điều hành: nhiệm vụ, dịch vụ, mốc hạn, kinh phí, thưởng ý tưởng, thù lao sáng kiến, đợt họp.

Hạn chỉ tính khi có ngày gốc. Hạn ghi "Dự thảo lần 06" chưa có hiệu lực, dùng để theo dõi nội bộ.
Mọi số tiền là đồng, chưa gồm thuế GTGT, trừ cột ghi rõ thuế.
"""
import json
import re
from datetime import date, datetime, timedelta

from tieu_chi import cong_thang, doc_ngay

Q418, Q37, DT = "QĐ 418", "Quy chế 37", "Dự thảo lần 06"
BAO_TRUOC = 14          # số ngày báo trước khi đến hạn
# Điểm nối cho quan_tri.py
KHONG_HS, CAN_SO, CHA, DA_QUA = {"dh_hop"}, set(), {}, {}
MOC_THEM, CT_THEM, KIEM_THEM, XOA_THEM, HOP_THEM = [], [], [], [], []


class Loi(Exception):
    pass


LUOC_DO = """
CREATE TABLE IF NOT EXISTS dh(ho_so_id INTEGER PRIMARY KEY REFERENCES ho_so(id), cap TEXT, trang_thai TEXT, quy_dinh TEXT, phong TEXT, chu_nhiem TEXT,
  van_ban_giao TEXT, ngay_giao TEXT, bat_dau TEXT, ket_thuc TEXT, san_pham TEXT, nguon_von TEXT, gia_tri_giao INTEGER, kinh_phi_duyet INTEGER, gia_tri_qt INTEGER,
  muc_cap TEXT, tran_dau REAL, tran_tong REAL, giai_trinh_vuot TEXT, vuong_mac TEXT, noi_xu_ly TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS dh_moc(id INTEGER PRIMARY KEY, ho_so_id INTEGER NOT NULL REFERENCES ho_so(id), ma TEXT, ten TEXT, chu_tri TEXT, han_tay TEXT, ngay_xong TEXT,
  van_ban TEXT, khac_phuc TEXT, bo_qua INTEGER DEFAULT 0, ghi_chu TEXT, sua_luc TEXT, UNIQUE(ho_so_id, ma));
CREATE TABLE IF NOT EXISTS dh_hop_dong(id INTEGER PRIMARY KEY, ho_so_id INTEGER NOT NULL REFERENCES ho_so(id), goi TEXT, nha_thau TEXT, so_hd TEXT, ngay_ky TEXT, gia_tri INTEGER,
  thue INTEGER, ngay_het TEXT, co_nguon TEXT, ngay_thanh_ly TEXT, thanh_toan TEXT, ghi_chu TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS dh_cap_von(id INTEGER PRIMARY KEY, ho_so_id INTEGER NOT NULL REFERENCES ho_so(id), lan INTEGER, so_de_nghi INTEGER, ngay_can TEXT, ngay_lap TEXT, ngay_kt_nhan TEXT,
  ngay_trinh TEXT, ngay_duyet TEXT, ngay_chuyen TEXT, ngay_tc_nhan TEXT, ngay_gui TEXT, van_ban TEXT, ngay_don_doc TEXT, ngay_ve TEXT, so_cap INTEGER, khoi_luong TEXT, ghi_chu TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS dh_chi(id INTEGER PRIMARY KEY, ho_so_id INTEGER NOT NULL REFERENCES ho_so(id), loai TEXT, ngay TEXT, so_tien INTEGER, thue INTEGER, noi_dung TEXT, van_ban TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS dh_dieu_chinh(id INTEGER PRIMARY KEY, ho_so_id INTEGER NOT NULL REFERENCES ho_so(id), noi_dung TEXT, ngay_de_nghi TEXT, ket_thuc_cu TEXT, ket_thuc_moi TEXT, van_ban TEXT, ngay_duyet TEXT,
  ngoai_le TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS dh_tep(id INTEGER PRIMARY KEY, ho_so_id INTEGER NOT NULL REFERENCES ho_so(id), nhom TEXT, ten TEXT, trang_thai TEXT, so_ngay TEXT, duong_dan TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS dh_thuong(id INTEGER PRIMARY KEY, ho_so_id INTEGER NOT NULL UNIQUE REFERENCES ho_so(id), muc_tg INTEGER, muc_ht INTEGER, khong_thuong INTEGER DEFAULT 0, ngay_trinh TEXT, van_ban TEXT,
  ngay_qd TEXT, ngay_chi TEXT, ghi_chu TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS dh_thu_lao(id INTEGER PRIMARY KEY, ho_so_id INTEGER NOT NULL REFERENCES ho_so(id), ky TEXT NOT NULL, quy_dinh TEXT, trong_kh TEXT, lam_loi INTEGER, ty_le REAL, so_lan REAL, luong_cs INTEGER, tien_tg INTEGER, tien_ad INTEGER,
  noi_chi TEXT, ngay_xn TEXT, ngay_trinh TEXT, van_ban TEXT, ngay_chi TEXT, ghi_chu TEXT, sua_luc TEXT, UNIQUE(ho_so_id, ky));
CREATE TABLE IF NOT EXISTS dh_hop(id INTEGER PRIMARY KEY, loai TEXT, ngay_hop TEXT, ngay_moi TEXT, van_ban TEXT, ngay_bb TEXT, ghi_chu TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS dh_hop_hs(id INTEGER PRIMARY KEY, hop_id INTEGER NOT NULL REFERENCES dh_hop(id), ho_so_id INTEGER NOT NULL REFERENCES ho_so(id), ngay_xn TEXT, can_bo_sung TEXT, ngay_bo_sung TEXT, ngay_trinh TEXT,
  ghi_chu TEXT, sua_luc TEXT, UNIQUE(hop_id, ho_so_id));
CREATE INDEX IF NOT EXISTS i_dh_moc ON dh_moc(ho_so_id);
"""

CAP = {"gc1": "Nhiệm vụ cấp EVNGENCO1", "cty": "Nhiệm vụ cấp Đơn vị", "dv": "Dịch vụ độc lập", "dao_tao": "Đào tạo, bồi dưỡng", "cgcn": "Chuyển giao công nghệ"}
TRANG_THAI = {"xet_duyet": "Đăng ký, xét duyệt", "chuan_bi": "Chuẩn bị, lựa chọn nhà thầu", "thuc_hien": "Đang thực hiện", "nghiem_thu": "Nghiệm thu", "quyet_toan": "Quyết toán", "tam_dung": "Tạm dừng", "dung": "Đã dừng", "xong": "Hoàn thành"}
CK = {"": "Chưa rõ", "co": "Có", "khong": "Không"}
KY = {"1": "Năm thứ 1", "2": "Năm thứ 2", "3": "Năm thứ 3", "gop": "Trả 01 lần cho 03 năm", "chuyen_giao": "Do chuyển giao sáng kiến"}
KHUNG = {"418": ("QĐ 418, khoản 2 Điều 47", 7, 15, {"cty": (1, 3), "gc1": (5, 10)}), "37": ("Quy chế 37, khoản 2 Điều 50", 7, 10, {"cty": (1, 5), "gc1": (5, 15)})}      # tỷ lệ %, số lần mức lương cơ sở mỗi năm
LOAI_HOP = {"yt": "Xét ý tưởng", "cn": "Xét công nhận sáng kiến", "nv": "Xét nhiệm vụ"}
PHONG = ["P. KTAT", "P. KHVT", "P. TCKT", "P. HCLĐ", "PXVH", "PXSC"]

# (cột, nhãn, kiểu, độ rộng, lựa chọn hoặc gợi ý)
BANG = {
    "dh": ("Thông tin quản lý", [
        ("cap", "Loại", "chon", 3, CAP), ("trang_thai", "Trạng thái", "chon", 3, TRANG_THAI),
        ("quy_dinh", "Quy định áp dụng", "chon", 6, {"418": "QĐ 418 (Hội đồng xét duyệt lập từ 13/10/2026, hoặc dịch vụ mới)", "37": "Chuyển tiếp theo Quy chế 37 (Hội đồng lập trước 13/10/2026)"}),
        ("phong", "Phòng chủ trì nội dung", "goi_y", 3, PHONG), ("chu_nhiem", "Chủ nhiệm hoặc người phụ trách", "chu", 3, ""),
        ("van_ban_giao", "Văn bản giao", "dai", 4, "số, ngày, mục"), ("ngay_giao", "Ngày giao", "ngay", 2, ""),
        ("bat_dau", "Bắt đầu", "ngay", 3, ""), ("ket_thuc", "Thời hạn hoàn thành", "ngay", 3, "đang có hiệu lực"), ("san_pham", "Sản phẩm phải có", "dai", 6, ""),
        ("nguon_von", "Nguồn kinh phí", "chon", 3, {"quy": "Quỹ KHCN của EVNGENCO1", "cty": "Nguồn của Công ty (SXKD)", "khac": "Nguồn khác"}),
        ("gia_tri_giao", "Giá trị trong kế hoạch (đồng)", "tien", 3, ""), ("kinh_phi_duyet", "Kinh phí được duyệt (đồng)", "tien", 3, "bỏ trống thì lấy giá trị kế hoạch"),
        ("gia_tri_qt", "Giá trị quyết toán được duyệt (đồng)", "tien", 3, "nhập khi có quyết định"), ("muc_cap", "Mức tạm ứng", "chon", 3, {"quy": "40% lần đầu, 70% đến nghiệm thu (Điều 42 QĐ 418)", "van_ban": "Theo văn bản giao", "khong": "Không áp dụng trần"}),
        ("tran_dau", "Trần lần đầu %", "so", 3, "khi theo văn bản giao"), ("tran_tong", "Trần tổng đến nghiệm thu %", "so", 3, "khi theo văn bản giao"),
        ("giai_trinh_vuot", "Căn cứ xử lý phần vượt kế hoạch", "dai", 6, "chấp thuận, chuyển tiếp năm sau"), ("vuong_mac", "Vướng mắc", "dai", 4, ""), ("noi_xu_ly", "Nơi xử lý", "chu", 2, "")]),
    "dh_moc": ("Mốc", [("ten", "Tên mốc", "chu", 4, ""), ("chu_tri", "Chủ trì", "goi_y", 2, PHONG), ("han_tay", "Hạn nhập tay hoặc ngày dự kiến", "ngay", 3, "thay hạn tính tự động"), ("ngay_xong", "Ngày hoàn thành", "ngay", 3, ""),
        ("van_ban", "Số văn bản", "chu", 6, ""), ("khac_phuc", "Biện pháp, người khắc phục khi chậm", "dai", 6, ""), ("bo_qua", "Không áp dụng mốc này", "tich", 6, ""), ("ghi_chu", "Ghi chú", "dai", 6, "")]),
    "dh_hop_dong": ("Hợp đồng", [("goi", "Gói thầu", "dai", 6, ""), ("nha_thau", "Nhà thầu", "chu", 3, ""), ("so_hd", "Số hợp đồng", "chu", 3, ""), ("ngay_ky", "Ngày ký", "ngay", 2, ""), ("gia_tri", "Giá trị trước thuế (đồng)", "tien", 2, ""),
        ("thue", "Thuế GTGT (đồng)", "tien", 2, ""), ("ngay_het", "Ngày hết hạn thực hiện", "ngay", 2, ""), ("co_nguon", "Đã xác định nguồn trước khi ký", "chon", 2, CK), ("ngay_thanh_ly", "Ngày thanh lý", "ngay", 2, ""), ("thanh_toan", "Nghĩa vụ, thời điểm thanh toán", "dai", 6, "đưa vào phiếu BM-HD-KT-08-12"), ("ghi_chu", "Ghi chú", "dai", 6, "")]),
    "dh_cap_von": ("Lần cấp vốn", [("lan", "Lần", "nguyen", 2, ""), ("so_de_nghi", "Số đề nghị (đồng)", "tien", 2, ""), ("ngay_can", "Ngày cần vốn", "ngay", 2, ""), ("ngay_lap", "Lập xong dự trù", "ngay", 2, ""), ("ngay_kt_nhan", "P. KTAT nhận đủ hồ sơ", "ngay", 2, ""),
        ("ngay_trinh", "P. KTAT trình", "ngay", 2, ""), ("ngay_duyet", "Giám đốc duyệt", "ngay", 2, ""), ("ngay_chuyen", "Chuyển P. TCKT", "ngay", 2, ""), ("ngay_tc_nhan", "P. TCKT nhận đủ hồ sơ", "ngay", 2, ""), ("ngay_gui", "Gửi văn bản đề nghị", "ngay", 2, ""),
        ("van_ban", "Số văn bản", "chu", 2, ""), ("ngay_don_doc", "Ngày đôn đốc", "ngay", 2, ""), ("ngay_ve", "Ngày vốn về", "ngay", 3, ""), ("so_cap", "Số được cấp (đồng)", "tien", 3, "chỉ nhập khi vốn đã về"),
        ("khoi_luong", "Khối lượng đã làm, kỳ tới", "dai", 6, "đưa vào phiếu BM-HD-KT-08-12"), ("ghi_chu", "Ghi chú", "dai", 6, "")]),
    "dh_chi": ("Khoản chi", [("loai", "Loại", "chon", 2, {"chi": "Chi, thanh toán", "tam_ung": "Tạm ứng nhà thầu, cá nhân", "hoan": "Hoàn trả, thu hồi"}), ("ngay", "Ngày", "ngay", 2, ""), ("so_tien", "Số tiền trước thuế (đồng)", "tien", 2, ""), ("thue", "Thuế GTGT (đồng)", "tien", 2, ""),
        ("noi_dung", "Nội dung", "chu", 4, ""), ("van_ban", "Chứng từ, xác nhận của P. TCKT", "chu", 6, "")]),
    "dh_dieu_chinh": ("Điều chỉnh, gia hạn", [("noi_dung", "Nội dung điều chỉnh", "dai", 6, ""), ("ngay_de_nghi", "Ngày đề nghị", "ngay", 2, ""), ("ket_thuc_cu", "Thời hạn cũ", "ngay", 2, ""), ("ket_thuc_moi", "Thời hạn mới", "ngay", 2, "để trống nếu không gia hạn"),
        ("van_ban", "Văn bản chấp thuận", "chu", 4, ""), ("ngay_duyet", "Ngày chấp thuận", "ngay", 2, ""), ("ngoai_le", "Căn cứ trường hợp đặc biệt", "dai", 6, "khi vượt giới hạn gia hạn")]),
    "dh_tep": ("Hồ sơ, tài liệu", [("nhom", "Nhóm", "chu", 2, ""), ("ten", "Tên tài liệu", "chu", 4, ""), ("trang_thai", "Tình trạng", "chon", 2, {"chua": "Chưa kiểm", "co": "Đã có", "thieu": "Còn thiếu", "bo": "Không cần"}), ("so_ngay", "Số, ngày", "chu", 4, ""), ("duong_dan", "Đường dẫn hồ sơ", "chu", 6, "")]),
    "dh_thuong": ("Thưởng ý tưởng", [("muc_tg", "Tác giả, đồng tác giả (đồng)", "tien", 3, ""), ("muc_ht", "Những người hỗ trợ (đồng)", "tien", 3, "không có thì để trống"), ("ngay_trinh", "Ngày trình", "ngay", 2, ""), ("ngay_qd", "Ngày quyết định", "ngay", 2, ""), ("ngay_chi", "Ngày chi", "ngay", 2, ""),
        ("van_ban", "Số quyết định", "chu", 6, ""), ("khong_thuong", "Không thuộc diện thưởng hoặc không cần theo dõi", "tich", 6, ""), ("ghi_chu", "Ghi chú", "dai", 6, "")]),
    "dh_thu_lao": ("Thù lao sáng kiến", [("ky", "Kỳ trả", "chon", 3, KY), ("noi_chi", "Nơi chi trả", "chon", 3, {"cty": "Công ty", "gc1": "EVNGENCO1"}), ("quy_dinh", "Khung thù lao áp dụng", "chon", 6, {"418": "QĐ 418: 7% đến 15%; cơ sở 01 đến 03 lần, EVNGENCO1 05 đến 10 lần mỗi năm", "37": "Quy chế 37 (Hội đồng lập trước 13/10/2026): 7% đến 10%; cơ sở 01 đến 05 lần, EVNGENCO1 05 đến 15 lần mỗi năm", "cu": "Quy định trước Quy chế 37, tự đối chiếu"}), ("trong_kh", "Đã có trong kế hoạch được giao", "chon", 6, CK), ("lam_loi", "Tiền làm lợi trực tiếp trong năm (đồng)", "tien", 3, "bỏ trống nếu không tính được"), ("ty_le", "Tỷ lệ Hội đồng đề xuất %", "so", 3, "khi tính được"),
        ("so_lan", "Số lần mức lương cơ sở", "so", 3, "khi không tính được"), ("luong_cs", "Mức lương cơ sở (đồng)", "tien", 3, "theo quy định tại thời điểm tính"), ("tien_tg", "Thù lao tác giả (đồng)", "tien", 3, ""), ("tien_ad", "Người tổ chức áp dụng lần đầu (đồng)", "tien", 3, ""),
        ("ngay_xn", "Ngày P. TCKT xác nhận", "ngay", 2, ""), ("ngay_trinh", "Ngày trình chi trả", "ngay", 2, ""), ("ngay_chi", "Ngày chi", "ngay", 2, ""), ("van_ban", "Số văn bản", "chu", 6, ""), ("ghi_chu", "Ghi chú", "dai", 6, "")]),
    "dh_hop": ("Đợt họp", [("loai", "Nội dung họp", "chon", 2, LOAI_HOP), ("ngay_hop", "Ngày họp", "ngay", 2, ""), ("ngay_moi", "Ngày gửi giấy mời", "ngay", 2, ""), ("van_ban", "Số biên bản", "chu", 4, ""), ("ngay_bb", "Ngày ban hành biên bản", "ngay", 2, ""), ("ghi_chu", "Ghi chú", "dai", 6, "")]),
    "dh_hop_hs": ("Hồ sơ trong đợt họp", [("ngay_xn", "Ngày xác nhận cơ sở tính tiền làm lợi", "ngay", 3, ""), ("can_bo_sung", "Phải bổ sung hồ sơ", "chon", 3, CK), ("ngay_bo_sung", "Ngày hồ sơ đầy đủ", "ngay", 3, ""), ("ngay_trinh", "Ngày trình quyết định công nhận", "ngay", 3, ""), ("ghi_chu", "Ghi chú", "dai", 6, "")]),
}
BAT_BUOC = {"dh": ["cap", "trang_thai", "quy_dinh"], "dh_hop_dong": ["goi"], "dh_cap_von": ["lan"], "dh_chi": ["loai", "ngay", "so_tien"], "dh_dieu_chinh": ["noi_dung"], "dh_tep": ["ten", "trang_thai"], "dh_thu_lao": ["ky"], "dh_hop": ["loai", "ngay_hop"], "dh_moc": ["ten"]}

# Mốc: mã, tên, chủ trì, ngày gốc (mã mốc hoặc #cột của dh; nhiều gốc cách nhau dấu | thì lấy gốc đầu tiên có ngày), số, đơn vị (lv/ngay), căn cứ
_XET_CTY = [
    ("nop", "Nhận đủ hồ sơ đăng ký", "Chủ nhiệm"), ("de_xuat_hd", "Kiểm tra hồ sơ, đề xuất thành phần Hội đồng", "P. KTAT", "nop", 5, "lv", f"{DT}, Điều 16"), ("lap_hd", "Trình ký quyết định thành lập Hội đồng", "P. HCLĐ", "de_xuat_hd", 3, "lv", f"{DT}, Điều 16"),
    ("moi_hop", "Gửi giấy mời họp kèm hồ sơ", "Thư ký Hội đồng", "hop", -2, "lv", f"{Q418}, khoản 2 Điều 13"), ("hop", "Họp Hội đồng xét duyệt", "Hội đồng"), ("bien_ban", "Phát hành biên bản xét duyệt", "Thư ký Hội đồng", "hop", 15, "lv", f"{Q418}, khoản 6 Điều 7"),
    ("hoan_thien", "Hoàn thiện thuyết minh, dự toán", "Chủ nhiệm", "bien_ban", 20, "lv", f"{Q418}, điểm e khoản 1 Điều 19"), ("nop_td", "P. KHVT nhận đủ hồ sơ dự toán", "Chủ nhiệm"), ("tham_dinh", "Thẩm định dự toán và biên bản thẩm định kinh phí", "P. KHVT; Tổ thẩm định kinh phí", "nop_td", 7, "lv", f"{DT}, Điều 16, 26"),
    ("hs_giao", "Nhận hồ sơ hoàn thiện theo biên bản Hội đồng và Tổ thẩm định", "P. KTAT"), ("giao", "Trình quyết định giao nhiệm vụ", "P. KTAT", "hs_giao", 10, "lv", f"{Q418}, điểm g khoản 1 Điều 19")]
_XET_GC1 = [
    ("gui", "Gửi EVNGENCO1 văn bản đăng ký chủ trì", "P. KTAT"), ("hop", "Hội đồng EVNGENCO1 họp xét duyệt", "EVNGENCO1"), ("bien_ban", "EVNGENCO1 ban hành biên bản xét duyệt", "EVNGENCO1"), ("hoan_thien", "Hoàn thiện, gửi lại thuyết minh, dự toán", "Chủ nhiệm", "bien_ban", 20, "lv", f"{Q418}, điểm e khoản 1 Điều 19"),
    ("giao", "EVNGENCO1 quyết định giao nhiệm vụ", "EVNGENCO1")]
_TH = [("ke_hoach", "Lập kế hoạch chi tiết", "Phòng chủ trì nội dung", "#ngay_giao", 10, "lv", f"{DT}, Điều 17")]
_NT_CTY = [
    ("nop_nt", "Nộp hồ sơ nghiệm thu", "Chủ nhiệm"), ("moi_nt", "Gửi giấy mời họp nghiệm thu", "Thư ký Hội đồng", "hop_nt", -2, "lv", f"{Q418}, khoản 2 Điều 13"), ("hop_nt", "Hội đồng họp, bỏ phiếu nghiệm thu", "Hội đồng"), ("bb_nt", "Phát hành biên bản nghiệm thu", "Thư ký Hội đồng", "hop_nt", 15, "lv", f"{Q418}, khoản 6 Điều 7"),
    ("hs_nt", "Nhận đủ hồ sơ hoàn thiện theo yêu cầu Hội đồng", "Chủ nhiệm"), ("cong_nhan", "Ban hành quyết định công nhận kết quả", "P. KTAT trình, Giám đốc quyết định", "hs_nt|hop_nt", 30, "lv", f"{Q418}, khoản 7 Điều 7")]
_NT_GC1 = [("nop_nt", "Gửi EVNGENCO1 hồ sơ nghiệm thu", "P. KTAT"), ("hop_nt", "Hội đồng EVNGENCO1 bỏ phiếu nghiệm thu", "EVNGENCO1"), ("cong_nhan", "EVNGENCO1 quyết định công nhận kết quả", "EVNGENCO1")]
_SAU = [
    ("luu_tru", "Hoàn thiện sản phẩm, nộp lưu trữ (từ mức Đạt)", "Chủ nhiệm", "hop_nt", 30, "lv", f"{Q418}, điểm a khoản 2 Điều 43"), ("ap_dung", "Trình phương án áp dụng kết quả", "P. KTAT", "cong_nhan", 30, "lv", f"{DT}, Điều 25"),
    ("nop_qt", "Gửi hồ sơ quyết toán", "Chủ nhiệm", "cong_nhan", 90, "lv", f"{Q418}, điểm b khoản 2 Điều 43"), ("du_qt", "Nhận đủ hồ sơ quyết toán", "P. TCKT"), ("xet_qt", "Xem xét hồ sơ, triển khai thủ tục quyết toán", "P. TCKT", "du_qt", 30, "lv", f"{Q418}, điểm c khoản 2 Điều 43"), ("duyet_qt", "Phê duyệt quyết toán", "Cấp có thẩm quyền")]
_DV = [
    ("phuong_an", "Lập phương án kỹ thuật, tiến độ", "Phòng chủ trì nội dung"), ("nop_td", "P. KHVT nhận đủ hồ sơ dự toán", "Phòng chủ trì nội dung"), ("tham_dinh", "Thẩm định dự toán", "P. KHVT", "nop_td", 7, "lv", f"{DT}, Điều 26"), ("duyet_pa", "Phê duyệt phương án, dự toán", "P. KTAT"),
    ("lcnt", "Phê duyệt kết quả lựa chọn nhà thầu", "Phòng chủ trì LCNT"), ("ky_hd", "Ký hợp đồng", "Phòng chủ trì LCNT"), ("nt_kt", "Nghiệm thu kỹ thuật", "P. KTAT"), ("duyet_nt", "Giám đốc phê duyệt kết quả nghiệm thu dịch vụ", "P. KTAT"), ("thanh_toan", "Thanh toán hợp đồng", "P. TCKT"), ("thanh_ly", "Thanh lý hợp đồng", "Phòng chủ trì LCNT"),
    ("nop_qt", "Gửi hồ sơ quyết toán (văn bản giao có hạn thì nhập tay)", "Phòng chủ trì nội dung", "duyet_nt", 90, "lv", f"{DT}, Điều 31, khi văn bản giao không quy định"), ("du_qt", "Nhận đủ hồ sơ quyết toán", "P. TCKT"), ("xet_qt", "Xem xét hồ sơ, triển khai thủ tục quyết toán", "P. TCKT", "du_qt", 30, "lv", f"{DT}, Điều 31"), ("duyet_qt", "Phê duyệt quyết toán", "P. TCKT trình, Giám đốc quyết định"),
    ("bao_cao", "Tổng hợp hồ sơ khoa học, báo cáo EVNGENCO1", "P. KTAT")]
MAU = {"cty": _XET_CTY + _TH + _NT_CTY + _SAU, "gc1": _XET_GC1 + _TH + _NT_GC1 + _SAU, "dv": _DV, "dao_tao": _DV, "cgcn": _DV}
# Quy chế 37: chỉ tự tính các hạn đã đối chiếu được trong văn bản, hạn khác nhập tay
MAU_37 = {"luu_tru": ("hop_nt", 30, "lv", f"{Q37}, điểm a khoản 2 Điều 46"), "nop_qt": ("hop_nt", 30, "lv", f"{Q37}, điểm a khoản 2 Điều 46"), "xet_qt": ("du_qt", 30, "lv", f"{Q37}, điểm b khoản 2 Điều 46")}

_T_CHUNG = [("Cấp vốn, thanh toán", "Dự trù kinh phí, phiếu BM-HD-KT-08-12"), ("Cấp vốn, thanh toán", "Văn bản đề nghị cấp vốn"), ("Cấp vốn, thanh toán", "Chứng từ cấp vốn, chi trả"), ("LCNT, hợp đồng", "Dự toán, thẩm định dự toán"), ("LCNT, hợp đồng", "Kế hoạch và kết quả lựa chọn nhà thầu"),
            ("LCNT, hợp đồng", "Hợp đồng, nghiệm thu, thanh lý"), ("Bàn giao, áp dụng, tài sản", "Biên bản bàn giao, danh mục tài sản, mẫu thử"), ("Bàn giao, áp dụng, tài sản", "Báo cáo kết quả áp dụng"), ("Quyết toán", "Bảng tổng hợp chi phí, chứng từ"), ("Quyết toán", "Quyết định phê duyệt quyết toán")]
_T_NV = [("Đăng ký, xét duyệt", x) for x in ("Văn bản đăng ký chủ trì", "Phiếu đề xuất đặt hàng", "Lý lịch khoa học của chủ nhiệm", "Thuyết minh kèm dự toán", "Quyết định lập Hội đồng, biên bản họp", "Biên bản thẩm định kinh phí", "Quyết định giao nhiệm vụ")] + \
        [("Thực hiện", "Kế hoạch chi tiết"), ("Thực hiện", "Báo cáo tiến độ")] + [("Nghiệm thu", x) for x in ("Báo cáo tổng hợp, báo cáo tóm tắt", "Sản phẩm", "Ý kiến phản biện, phiếu, biên bản nghiệm thu", "Quyết định công nhận kết quả")]
_T_DV = [("Dịch vụ độc lập", x) for x in ("Văn bản giao", "Phương án kỹ thuật", "Quyết định phê duyệt phương án, dự toán", "Kết quả thử nghiệm, kiểm định, chứng nhận hoặc sản phẩm", "Biên bản, phê duyệt nghiệm thu")]


# ------------------------------------------------------------ ngày
def le_mac_dinh():
    n = date.today().year
    return "\n".join(f"{y}-{x}" for y in range(min(n, 2026), max(n, 2026) + 3) for x in ("01-01", "04-30", "05-01", "09-02"))


def ngay_le(c):
    r = c.execute("SELECT gia_tri FROM thong_tin WHERE khoa='ngay_le'").fetchone()
    return {d for d in map(doc_ngay, (r[0] if r else le_mac_dinh()).split()) if d}


def cong_lv(d, n, le):
    """Cộng (trừ) n ngày làm việc, không tính ngày d; bỏ thứ Bảy, Chủ nhật và ngày lễ đã khai."""
    b = 1 if n > 0 else -1
    while n:
        d += timedelta(days=b)
        if d.weekday() < 5 and d not in le:
            n -= b
    return d


def tinh(d, n, dv, le):
    return cong_lv(d, n, le) if dv == "lv" else d + timedelta(days=n)


def tinh_trang(han, xong, nay):
    if xong:
        return "xong_tre" if han and xong > han else "xong"
    if not han:
        return "khong_han"
    return "qua" if han < nay else "sap" if (han - nay).days <= BAO_TRUOC else "con"


def _iso(d):
    return d.isoformat() if d else None


def _vn(d):
    d = doc_ngay(d) if isinstance(d, str) else d
    return d.strftime("%d/%m/%Y") if d else "chưa rõ ngày"


def _tien(n):
    return f"{n:,}".replace(",", ".")


# ------------------------------------------------------------ mốc
def moc_cua(dh, rows, le, nay):
    """Trả danh sách mốc theo thứ tự mẫu, kèm hạn tính được."""
    r = {x["ma"]: x for x in rows if x["ma"]}
    mau = {m[0]: m for m in MAU[dh["cap"]]}
    ra = []

    def goc(ma, am):
        if ma.startswith("#"):
            return doc_ngay(dh.get(ma[1:]))
        x = r.get(ma)
        if not x or x["bo_qua"]:
            return None
        return doc_ngay(x["ngay_xong"]) or (doc_ngay(x["han_tay"]) if am else None)
    for x in sorted(rows, key=lambda x: (list(mau).index(x["ma"]) if x["ma"] in mau else 999, x["han_tay"] or "9999", x["id"])):
        d, m = dict(x), mau.get(x["ma"])
        han, cc, cho = doc_ngay(x["han_tay"]), "Hạn nhập tay" if x["han_tay"] else "", ""
        qt = m[3:] if m and len(m) > 3 else None
        if dh["quy_dinh"] == "37" and m:
            qt = MAU_37.get(x["ma"])
        if qt and not han:
            g = next((k for k in (goc(z, qt[1] < 0) for z in qt[0].split("|")) if k), None)
            cc = qt[3]
            if g:
                han = tinh(g, qt[1], qt[2], le)
                if x["ma"] == "cong_nhan" and "hs_nt" in r and not r["hs_nt"]["ngay_xong"] and not r["hs_nt"]["bo_qua"]:
                    cc += "; đang tính từ ngày họp, Hội đồng yêu cầu hoàn thiện thì nhập ngày nhận đủ hồ sơ"
            else:
                z = qt[0].split("|")[-1]
                cho = "ngày giao nhiệm vụ" if z == "#ngay_giao" else mau[z][1][0].lower() + mau[z][1][1:] if not mau[z][1].startswith(("EVN", "P. ")) else mau[z][1]
        elif dh["quy_dinh"] == "37" and m and len(m) > 3 and not han:
            cc = "Hồ sơ theo Quy chế 37, nhập hạn tay"
        d.update(han=_iso(han), can_cu=cc, cho=cho, tt="bo" if x["bo_qua"] else "cho" if cho and not x["ngay_xong"] else tinh_trang(han, doc_ngay(x["ngay_xong"]), nay))
        ra.append(d)
    if dh["trang_thai"] == "thuc_hien":          # báo cáo quý: trước ngày 20 tháng cuối quý
        q = (nay.month - 1) // 3 + 1
        tu = doc_ngay(dh["bat_dau"]) or doc_ngay(dh["ngay_giao"])
        for y, k in ((nay.year, q), (nay.year - (q == 1), (q - 2) % 4 + 1)):       # quý này; quý trước nếu còn nợ báo cáo
            for ma, ng, ten, ct, cc in (("bcq", 19, "Báo cáo tiến độ quý {} (trước ngày 20)", "Chủ nhiệm, phòng chủ trì nội dung", "Điều 17"), ("bct", 24, "Tổng hợp, trình báo cáo quý {} (trước ngày 25)", "P. KTAT", "Phụ lục II, mục 7b")):
                ma, han = f"{ma}-{y}-{k}", date(y, k * 3, ng)
                if ma not in r and (tu <= han if tu else (y, k) == (nay.year, q)):
                    ra.append(dict(id=None, ho_so_id=dh["ho_so_id"], ma=ma, ten=ten.format(f"{k}/{y}"), chu_tri=ct, han_tay=_iso(han), han=_iso(han), can_cu=f"{DT}, {cc}", cho="", ngay_xong=None, van_ban=None, khac_phuc=None, bo_qua=0,
                                   ghi_chu=None, sua_luc=None, tt=tinh_trang(han, None, nay)))
    return ra


def moc_von(dh, v, le, nay):
    """Các hạn của một lần cấp vốn (Điều 29 dự thảo). Trả [(tên, chủ trì, hạn, ngày xong)]."""
    g = lambda k: doc_ngay(v[k])
    ra = []
    if g("ngay_can"):
        ra.append(("Lập xong dự trù kinh phí", "Phòng chủ trì nội dung", g("ngay_can") - timedelta(days=30), g("ngay_lap") or g("ngay_kt_nhan")))
    if g("ngay_kt_nhan"):
        ra.append(("Trình phê duyệt nhu cầu tạm ứng", "P. KTAT", cong_lv(g("ngay_kt_nhan"), 3, le), g("ngay_trinh")))
    if g("ngay_duyet"):
        ra.append(("Chuyển hồ sơ cho P. TCKT", "P. KTAT", cong_lv(g("ngay_duyet"), 1, le), g("ngay_chuyen") or g("ngay_tc_nhan")))
    if dh["nguon_von"] == "quy":
        if g("ngay_tc_nhan"):
            ra.append(("Gửi văn bản đề nghị cấp vốn", "P. TCKT", cong_lv(g("ngay_tc_nhan"), 5, le), g("ngay_gui")))
        if g("ngay_gui"):
            ra.append(("Đôn đốc khi vốn chưa về", "P. TCKT", cong_lv(g("ngay_gui"), 10, le), min(filter(None, (g("ngay_don_doc"), g("ngay_ve"))), default=None)))
    return [dict(ten=f"Cấp vốn lần {v['lan']}: {t}", chu_tri=c, han=_iso(h), ngay_xong=_iso(x), can_cu=f"{DT}, Điều 29", tt=tinh_trang(h, x, nay)) for t, c, h, x in ra]


def tong_hop(dh, ct, nay):
    """Số tổng và cảnh báo của một hồ sơ."""
    t = lambda b, k: sum(x[k] or 0 for x in ct[b])
    cap = t("dh_cap_von", "so_cap")
    chi = sum((x["so_tien"] or 0) * (-1 if x["loai"] == "hoan" else 1) for x in ct["dh_chi"])
    hd, giao = t("dh_hop_dong", "gia_tri"), dh["gia_tri_giao"]
    duyet = dh["kinh_phi_duyet"] or giao
    cb = []
    ngay_moc = {m["ma"]: m["ngay_xong"] for m in ct["dh_moc"] if m["ma"] and m["ngay_xong"]}
    nt = next((ngay_moc[k] for k in ("hop_nt", "duyet_nt", "cong_nhan") if k in ngay_moc), None)      # ngày nghiệm thu
    ten_kp = "kinh phí được duyệt" if dh["kinh_phi_duyet"] else "giá trị kế hoạch (chưa nhập kinh phí được duyệt)"
    if dh["muc_cap"] == "quy" and dh["cap"] in ("dv", "dao_tao", "cgcn"):
        ten_kp += ", mức tham chiếu"
    von = sorted(ct["dh_cap_von"], key=lambda v: (v["lan"] or 0, v["id"]))
    dau, tong = (40, 70) if dh["muc_cap"] == "quy" else (dh["tran_dau"], dh["tran_tong"]) if dh["muc_cap"] == "van_ban" else (None, None)
    if duyet and dh["muc_cap"] in ("quy", "van_ban"):
        luy = 0
        for i, v in enumerate(von):
            s = v["so_cap"] if v["so_cap"] is not None else v["so_de_nghi"] or 0
            n = v["ngay_gui"] or v["ngay_ve"]
            if nt and not n:
                cb.append(f"Lần cấp vốn {v['lan']} chưa có ngày gửi, ngày vốn về nên chưa rõ trước hay sau nghiệm thu, chưa tính vào trần.")
                continue
            if nt and n > nt:                     # sau nghiệm thu: không tính vào trần, nhưng phải có quyết toán trước
                if ngay_moc.get("duyet_qt", "9999") > n:
                    cb.append(f"Lần cấp vốn {v['lan']} sau nghiệm thu: phần còn lại đề nghị sau khi phê duyệt quyết toán (Dự thảo lần 06, khoản 2 Điều 28).")
                continue
            luy += s
            if i == 0 and dau and round(s * 100 - duyet * dau, 3) > 0:
                cb.append(f"Lần cấp vốn đầu {_tien(s)} đồng vượt {dau:g}% {ten_kp} (tối đa {_tien(int(duyet * dau / 100))} đồng).")
        if tong and round(luy * 100 - duyet * tong, 3) > 0:
            cb.append(f"Tổng đã cấp và đề nghị (kể cả chưa gửi) {_tien(luy)} đồng vượt {tong:g}% {ten_kp} trước khi nghiệm thu (tối đa {_tien(int(duyet * tong / 100))} đồng).")
    if dh["muc_cap"] == "van_ban" and not dau and von:
        cb.append("Chưa nhập trần tạm ứng theo văn bản giao; văn bản không nêu thì phải xác định mức trước khi đề nghị (Dự thảo lần 06, khoản 2 Điều 20, khoản 2 Điều 28).")
    if von and dh["muc_cap"] == "quy" and dh["cap"] in ("dv", "dao_tao", "cgcn"):
        cb.append("Trần 40%, 70% đang dùng chỉ để tham chiếu. Dịch vụ độc lập theo mức cấp vốn tại văn bản giao; văn bản không nêu thì P. TCKT, P. KTAT xác định mức trước khi đề nghị (Dự thảo lần 06, khoản 2 Điều 28).")
    if von and not dh["muc_cap"]:
        cb.append("Chưa chọn mức tạm ứng áp dụng nên chưa kiểm được trần.")
    if von and not duyet:
        cb.append("Chưa có kinh phí được duyệt nên không kiểm được trần tạm ứng.")
    if giao and max(hd, dh["kinh_phi_duyet"] or 0) > giao:
        g = (dh["giai_trinh_vuot"] or "").strip()
        cb.append(f"{'Tổng giá trị hợp đồng, gói thầu' if hd >= (dh['kinh_phi_duyet'] or 0) else 'Kinh phí được duyệt'} {_tien(max(hd, dh['kinh_phi_duyet'] or 0))} đồng vượt giá trị kế hoạch {_tien(giao)} đồng. " + ("Chưa ký tiếp hợp đồng khi giá trị chưa nằm trong kế hoạch hoặc điều chỉnh chưa được EVNGENCO1 chấp thuận (Dự thảo lần 06, khoản 3 Điều 15)." + (f" Căn cứ đã ghi: {g}" if g else "")))
    if chi > cap and dh["nguon_von"] == "quy" and chi:
        cb.append(f"Đã chi {_tien(chi)} đồng, nhiều hơn số vốn đã về {_tien(cap)} đồng: kiểm tra quyết định dùng tạm nguồn khác (Dự thảo lần 06, khoản 3 Điều 29).")
    qt = dh["gia_tri_qt"]
    if qt is not None and cap > qt:
        cb.append(f"Số vốn đã cấp nhiều hơn giá trị quyết toán {_tien(cap - qt)} đồng: P. TCKT hoàn trả và lưu chứng từ (Dự thảo lần 06, khoản 3 Điều 31).")
    if duyet and cap > duyet:
        cb.append("Số vốn đã cấp lớn hơn kinh phí được duyệt.")
    for h in ct["dh_hop_dong"]:
        if h["ngay_ky"] and h["co_nguon"] != "co":
            cb.append(f"Hợp đồng {h['so_hd'] or h['goi']}: chưa xác nhận đã có nguồn kinh phí trước khi ký.")
        if h["ngay_het"] and not h["ngay_thanh_ly"] and doc_ngay(h["ngay_het"]) < nay:
            cb.append(f"Hợp đồng {h['so_hd'] or h['goi']} hết hạn thực hiện {_vn(h['ngay_het'])}, chưa thanh lý.")
    kt, bd = doc_ngay(dh["ket_thuc"]), doc_ngay(dh["bat_dau"])
    if kt and dh["trang_thai"] in ("chuan_bi", "thuc_hien"):
        if kt < nay:
            cb.append(f"Đã quá thời hạn hoàn thành {_vn(kt)}." + (" Chậm trên 30 ngày: ghi biện pháp và người thực hiện vào ô Vướng mắc (Dự thảo lần 06, khoản 2 Điều 17)." if (nay - kt).days > 30 and not (dh["vuong_mac"] or "").strip() else ""))
        elif (kt - nay).days <= 30:
            cb.append(f"Còn {(kt - nay).days} ngày đến thời hạn hoàn thành {_vn(kt)}: nếu cần gia hạn phải đề nghị bằng văn bản trước ngày này.")
    gh = sorted([x for x in ct["dh_dieu_chinh"] if x["ket_thuc_moi"] and x["ket_thuc_cu"]], key=lambda x: x["ket_thuc_cu"])
    if gh:
        dau_kt = doc_ngay(gh[0]["ket_thuc_cu"])
        duyet_gh = [doc_ngay(x["ket_thuc_moi"]) for x in gh if x["van_ban"] and x["ngay_duyet"]]

        def vuot(cuoi):
            return "18 tháng" if cuoi > cong_thang(dau_kt, 18) else "tiến độ ban đầu" if bd and (cuoi - dau_kt) > (dau_kt - bd) else ""
        da = vuot(max(duyet_gh)) if duyet_gh else ""
        ly = da or vuot(max(doc_ngay(x["ket_thuc_moi"]) for x in gh))
        if ly:
            nl = next((x["ngoai_le"] for x in reversed(gh) if (x["ngoai_le"] or "").strip()), "")
            cb.append(("" if da else "Nếu đề nghị đang chờ được chấp thuận: ") + f"Thời gian gia hạn cộng lại vượt {ly} (QĐ 418, khoản 3 Điều 21). " + (f"Căn cứ đặc biệt đã ghi: {nl}" if nl else "Chỉ thực hiện khi người có thẩm quyền quyết định trường hợp đặc biệt."))
        for x in gh:
            if x["ngay_de_nghi"] and x["ngay_de_nghi"] > x["ket_thuc_cu"]:
                cb.append(f"Đề nghị gia hạn ngày {_vn(x['ngay_de_nghi'])} nộp sau khi hết thời hạn cũ {_vn(x['ket_thuc_cu'])}.")
        if duyet_gh and kt and kt < max(duyet_gh):
            cb.append("Đã có gia hạn được chấp thuận nhưng “Thời hạn hoàn thành” chưa cập nhật.")
    for m in ct["dh_moc"]:
        if m["tt"] == "qua" and not (m["ma"] or "").startswith("bc") and (nay - doc_ngay(m["han"])).days > 30 and not (m["khac_phuc"] or "").strip():
            cb.append(f"“{m['ten']}” chậm trên 30 ngày, chưa ghi biện pháp và người khắc phục.")
    co = lambda b, k: any(x[k] is not None for x in ct[b])        # chưa ghi dòng nào thì để trống, không hiện số 0
    return dict(da_cap=cap if co("dh_cap_von", "so_cap") else None, da_chi=chi if ct["dh_chi"] else None, hop_dong=hd if co("dh_hop_dong", "gia_tri") else None, duyet=duyet, canh_bao=cb)


BANG_CON = ["dh_moc", "dh_hop_dong", "dh_cap_von", "dh_chi", "dh_dieu_chinh", "dh_tep"]


def _day_du(c, dh, le, nay):
    ct = {b: [dict(x) for x in c.execute(f"SELECT * FROM {b} WHERE ho_so_id=? ORDER BY id", (dh["ho_so_id"],))] for b in BANG_CON}
    ct["dh_moc"] = moc_cua(dh, ct["dh_moc"], le, nay)
    ct["von"] = [m for v in ct["dh_cap_von"] for m in moc_von(dh, v, le, nay)]
    ct.update(tong_hop(dh, ct, nay))
    for f in CT_THEM:
        f(c, dh, ct, nay)
    m = [x for x in ct["dh_moc"] + ct["von"] if x["tt"] in ("qua", "sap", "con")]
    ct["han_toi"] = min(m, key=lambda x: x["han"], default=None)
    return ct


def _dh(c, i=None):
    q = "SELECT d.*,h.ma,h.ten,h.nam,h.loai FROM dh d JOIN ho_so h ON h.id=d.ho_so_id WHERE h.da_xoa=0"
    return [dict(r) for r in c.execute(q + (" AND d.ho_so_id=?" if i else "") + " ORDER BY h.nam DESC,h.id DESC", (i,) if i else ())]


def chi_tiet(c, i, nay=None):
    nay = nay or date.today()
    r = _dh(c, i)
    if not r:
        raise Loi("Hồ sơ này chưa có trong sổ điều hành.")
    return {**r[0], **_day_du(c, r[0], ngay_le(c), nay)}


# ------------------------------------------------------------ thưởng, thù lao, họp
def ds_thuong(c):
    ghi = {r["ho_so_id"]: dict(r) for r in c.execute("SELECT * FROM dh_thuong")}
    kq = {}
    for r in c.execute("SELECT x.*,h.ma,h.ten,h.nam,h.tac_gia,h.tham_gia FROM xet x JOIN ho_so h ON h.id=x.ho_so_id WHERE h.da_xoa=0 AND x.cap='yt' AND h.loai<>'NH' ORDER BY COALESCE(x.ngay,'0000'),x.id"):
        kq[r["ho_so_id"]] = r
    ra = []
    for i, r in kq.items():
        g = ghi.get(i)
        if r["ket_qua"] not in ("cong_nhan", "cong_nhan_dmst") and not g:
            continue
        sk, cn = r["ket_qua"] == "cong_nhan", r["ket_qua"] in ("cong_nhan", "cong_nhan_dmst")
        moi = cn and bool(r["ngay"] and r["ngay"] >= "2026-11-27")      # mức theo QĐ 634/QĐ-TĐĐN, giữ nguyên ở dự thảo lần 06
        tt = "chua" if not g else "khong" if g["khong_thuong"] else "da_chi" if g["ngay_chi"] else "da_qd" if g["ngay_qd"] else "da_trinh" if g["ngay_trinh"] else "chua"
        ra.append(dict(id=i, ma=r["ma"], ten=r["ten"], nam=r["nam"], tac_gia=r["tac_gia"], ho_tro=r["tham_gia"], loai="sk" if sk else "dm" if cn else "khac", ngay=r["ngay"], van_ban_xet=r["van_ban"], goi_tg=(1000000 if sk else 500000) if moi else None,
                       goi_ht=(500000 if sk else 300000) if moi else None, ghi=g, tt=tt))
    return sorted(ra, key=lambda x: (x["ngay"] or "", x["id"]), reverse=True)


def khung_mac_dinh(ngay):
    """Theo ngày công nhận; hồ sơ công nhận sau 13/10/2026 nhưng Hội đồng lập trước ngày đó thì phải chọn tay, vì chưa có ngày lập Hội đồng."""
    return None if not ngay or ngay >= "2026-10-13" else "37" if ngay >= "2025-06-01" else "cu"


def kiem_thu_lao(x, noi, qd=None):
    """Cảnh báo khung của một kỳ; không tự quyết định mức."""
    cb, tg, tk = [], x["tien_tg"], None
    if x["ky"] == "chuyen_giao":
        return ["Thù lao chuyển giao bằng 20% lợi nhuận sau thuế của hợp đồng, P. TCKT xác định lợi nhuận (Dự thảo lần 06, khoản 5 Điều 24)."], None
    n = 3 if x["ky"] == "gop" else 1
    cc, t1, t2, lan = KHUNG.get(qd, ("", None, None, {}))
    if not cc:
        cb.append("Công nhận trước Quy chế 37: trang chưa có khung, đối chiếu quy định khi đó." if qd else "Chưa chọn khung thù lao áp dụng nên chưa kiểm được mức.")
    if x["lam_loi"] is not None and x["ky"] == "gop":
        cb.append("Trả 01 lần chỉ áp dụng khi không xác định được tiền làm lợi (" + ("Quy chế 37, khoản 2 Điều 49" if qd == "37" else "QĐ 418, khoản 2 Điều 46") + ").")
    if x["lam_loi"] is not None:
        if x["ty_le"] is not None:
            tk = round(x["lam_loi"] * x["ty_le"] / 100)
            if cc and not t1 <= x["ty_le"] <= t2:
                cb.append(f"Tỷ lệ {x['ty_le']:g}% nằm ngoài khung {t1}% đến {t2}% ({cc}).")
    elif x["so_lan"] is not None:
        a, b = lan.get(noi, (0, 0))
        if cc and not a * n <= x["so_lan"] <= b * n:
            cb.append(f"Số lần mức lương cơ sở {x['so_lan']:g} nằm ngoài khung {a * n} đến {b * n}{' cho 03 năm' if n == 3 else ' mỗi năm'} ({cc}).")
        if x["luong_cs"]:
            tk = round(x["so_lan"] * x["luong_cs"])
    if tk is not None and tg is not None and abs(tk - tg) > 1000:
        cb.append(f"Thù lao tác giả đã nhập khác số tính từ các ô: {_tien(tk)} đồng.")
    if tg and x["tien_ad"] and not .2 * tg - 1 <= x["tien_ad"] <= .3 * tg + 1:
        cb.append("Phần người tổ chức áp dụng lần đầu nằm ngoài khung 20% đến 30% thù lao tác giả (" + ("Quy chế 37, khoản 3 Điều 50" if qd == "37" else "Dự thảo lần 06, khoản 1 Điều 24") + ").")
    if (x["ngay_trinh"] or x["ngay_chi"]) and x["trong_kh"] != "co":
        cb.append("Chưa xác nhận thù lao đã có trong kế hoạch được giao; chỉ chi trả sau khi được giao kế hoạch (" + ("Quy chế 37, khoản 3 Điều 49" if qd == "37" else "QĐ 418, khoản 3 Điều 46") + ").")
    if x["ngay_chi"] and not x["ngay_xn"]:
        cb.append("Đã chi nhưng chưa ghi ngày P. TCKT xác nhận.")
    elif x["ngay_chi"] and x["ngay_xn"] > x["ngay_chi"]:
        cb.append("P. TCKT xác nhận sau ngày chi; phải xác nhận trước khi chi (Dự thảo lần 06, khoản 2 Điều 24).")
    return cb, tk


def ds_thu_lao(c, nay=None):
    nay = nay or date.today()
    ghi, xs, ra = {}, {}, []
    for r in c.execute("SELECT * FROM dh_thu_lao ORDER BY ky"):
        ghi.setdefault(r["ho_so_id"], []).append(dict(r))
    for x in c.execute("SELECT * FROM xet WHERE cap<>'yt' ORDER BY COALESCE(ngay,'0000'),id"):
        xs.setdefault(x["ho_so_id"], {})[x["cap"]] = x
    for h in c.execute("SELECT id,ma,ten,nam,tac_gia,tham_gia FROM ho_so WHERE da_xoa=0 AND loai='SK' ORDER BY id DESC"):
        t = xs.get(h["id"], {})
        cn = lambda k: t.get(k) and t[k]["ket_qua"] == "cong_nhan"
        if not cn("cty") and not cn("gc1") and h["id"] not in ghi:
            continue
        cap = "gc1" if cn("gc1") else "cty"
        q, g = t.get(cap), ghi.get(h["id"], [])
        a = doc_ngay(q["ngay"]) if q else None
        cho_g1 = not cn("gc1") and bool(t.get("gc1")) and t["gc1"]["ket_qua"] in ("cho_xet", "cho_qd", "xet_lai")
        co, ky = {x["ky"]: x for x in g}, []
        for k in ("1", "2", "3"):
            if "gop" in co and k not in co:
                continue
            tu, den = (cong_thang(a, 12 * (int(k) - 1)), cong_thang(a, 12 * int(k)) - timedelta(days=1)) if a else (None, None)
            x = co.get(k)
            ky.append(dict(ky=k, tu=_iso(tu), den=_iso(den), ghi=x, tt="da_chi" if x and x["ngay_chi"] else "da_trinh" if x and x["ngay_trinh"] else "khong_ngay" if not a else "cho_nam" if den >= nay else "den_ky"))
        for k in ("gop", "chuyen_giao"):
            if k in co:
                x = co[k]
                ky.append(dict(ky=k, tu=None, den=None, ghi=x, tt="da_chi" if x["ngay_chi"] else "da_trinh" if x["ngay_trinh"] else "den_ky"))
        for k in ky:
            k["canh_bao"], k["tinh"] = kiem_thu_lao(k["ghi"], cap, k["ghi"]["quy_dinh"] or khung_mac_dinh(q["ngay"] if q else None)) if k["ghi"] else ([], None)
        het = cong_thang(a, 36) if a else None
        ra.append(dict(id=h["id"], ma=h["ma"], ten=h["ten"], tac_gia=h["tac_gia"], tham_gia=h["tham_gia"], cap=cap, ngay=q["ngay"] if q else None, van_ban=q["van_ban"] if q else None, cho_g1=cho_g1, khung=khung_mac_dinh(q["ngay"] if q else None), con_han=bool(het and het > nay), het=_iso(het), ky=ky,
                       da_ghi=bool(g)))
    return ra


def ds_hop(c, le, nay):
    ra = []
    kq = {}
    for x in c.execute("SELECT ho_so_id,ket_qua,ngay FROM xet WHERE cap='cty' ORDER BY COALESCE(ngay,'0000'),id"):
        kq.setdefault(x["ho_so_id"], []).append(x)
    for r in c.execute("SELECT * FROM dh_hop ORDER BY ngay_hop DESC,id DESC"):
        d = dict(r)
        hop, bb = doc_ngay(r["ngay_hop"]), doc_ngay(r["ngay_bb"])
        m = [("Gửi giấy mời kèm hồ sơ", "Thư ký Hội đồng", cong_lv(hop, -2, le), doc_ngay(r["ngay_moi"]), f"{Q418}, khoản 2 Điều 13")]
        if hop < nay and not r["ngay_moi"]:
            m = []                               # họp đã qua, không nhắc giấy mời
        if hop <= nay:
            m.append(("Phát hành biên bản", "Thư ký Hội đồng", cong_lv(hop, 15, le), bb, f"{Q418}, khoản 6 Điều 7"))
        d["moc"] = [dict(ten=t, chu_tri=ct, han=_iso(h), ngay_xong=_iso(x), can_cu=cc, tt=tinh_trang(h, x, nay)) for t, ct, h, x, cc in m]
        d["hs"] = []
        for s in c.execute("SELECT s.*,h.ma,h.ten FROM dh_hop_hs s JOIN ho_so h ON h.id=s.ho_so_id WHERE s.hop_id=? AND h.da_xoa=0 ORDER BY h.id", (r["id"],)):
            e = dict(s)
            k = next((x["ket_qua"] for x in reversed(kq.get(s["ho_so_id"], [])) if not x["ngay"] or x["ngay"] >= r["ngay_hop"]), None)      # chỉ lấy kết quả từ đợt họp này trở đi
            e["moc"], xong = [], k in ("cong_nhan", "khong")
            if r["loai"] == "cn" and not xong:
                if hop >= nay and not s["ngay_xn"]:
                    e["moc"].append(dict(ten="Xác nhận cơ sở tính tiền làm lợi trước họp", chu_tri="P. KTAT", han=r["ngay_hop"], ngay_xong=None, can_cu=f"{DT}, Điều 23", tt=tinh_trang(hop, None, nay)))
                if bb and s["can_bo_sung"] != "khong":
                    h = bb + timedelta(days=15)
                    e["moc"].append(dict(ten="Tác giả bổ sung hồ sơ" + (" (chưa ghi có phải bổ sung không)" if not s["can_bo_sung"] else ""), chu_tri="Tác giả", han=_iso(h), ngay_xong=s["ngay_bo_sung"], can_cu=f"{Q418}, khoản 8 Điều 38", tt=tinh_trang(h, doc_ngay(s["ngay_bo_sung"]), nay)))
                g = doc_ngay(s["ngay_bo_sung"]) or (bb if s["can_bo_sung"] == "khong" else None)
                if g:
                    h = cong_lv(g, 5, le)
                    e["moc"].append(dict(ten="Trình quyết định công nhận", chu_tri="P. KTAT", han=_iso(h), ngay_xong=s["ngay_trinh"], can_cu=f"{DT}, Điều 23", tt=tinh_trang(h, doc_ngay(s["ngay_trinh"]), nay)))
            e["ket_qua"] = k if r["loai"] == "cn" else None
            d["hs"].append(e)
        for f in HOP_THEM:
            f(c, d)
        ra.append(d)
    return ra


def goi_y_hop(ds, nay):
    yt = [h["ma"] for h in ds if h["loai"] != "NH" and h["tt"].get("yt") == "cho_xet"]
    cn = [h["ma"] for h in ds if h["loai"] == "SK" and h["ngay_nop_cn"] and not h["tt"].get("cty") and not h["tt"].get("gc1")]
    q = (nay.month - 1) // 3 + 1
    cuoi = date(nay.year + (q == 4), q * 3 % 12 + 1, 1) - timedelta(days=1)
    ra = []
    if yt:
        ra.append(f"Có {len(yt)} đơn ý tưởng chờ xét ({', '.join(yt)}): " + ("đủ từ 03 đơn, có thể họp đột xuất" if len(yt) >= 3 else "họp vào cuối quý") + f"; cuối quý là {_vn(cuoi)} (Dự thảo lần 06, Điều 22).")
    if cn:
        ra.append(f"Có {len(cn)} đơn công nhận chờ xét ({', '.join(cn)}): " + ("từ 02 đơn, họp khi đủ điều kiện" if len(cn) >= 2 else "01 đơn, họp vào cuối quý") + " (Dự thảo lần 06, Điều 23).")
    return ra


# ------------------------------------------------------------ tổng hợp cho giao diện
def tong_quan(c, ds, nay=None):
    nay, le = nay or date.today(), ngay_le(c)
    so, moc = [], []
    for d in _dh(c):
        ct = _day_du(c, d, le, nay)
        ht = ct["han_toi"]
        so.append({**d, **{k: ct[k] for k in ("da_cap", "da_chi", "hop_dong", "duyet", "canh_bao")}, "han_toi": ht and dict(ten=ht["ten"], han=ht["han"], tt=ht["tt"]), "thieu": sum(x["trang_thai"] == "thieu" for x in ct["dh_tep"]), "qua": sum(x["tt"] == "qua" for x in ct["dh_moc"] + ct["von"])})
        if d["trang_thai"] in ("tam_dung", "dung", "xong"):
            continue
        moc += [dict(id=d["ho_so_id"], ma=d["ma"], ten_hs=d["ten"], loai="so", **{k: m[k] for k in ("ten", "chu_tri", "han", "can_cu", "tt")}) for m in ct["dh_moc"] + ct["von"] if m["tt"] in ("qua", "sap", "con")]
    hop = ds_hop(c, le, nay)
    for h in hop:
        ten = f"{LOAI_HOP[h['loai']]} ngày {_vn(h['ngay_hop'])}"
        moc += [dict(id=h["id"], ma="Đợt họp", ten_hs=ten, loai="hop", **{k: m[k] for k in ("ten", "chu_tri", "han", "can_cu", "tt")}) for m in h["moc"] if m["tt"] in ("qua", "sap", "con")]
        moc += [dict(id=h["id"], ma=s["ma"], ten_hs=s["ten"], loai="hop", **{k: m[k] for k in ("ten", "chu_tri", "han", "can_cu", "tt")}) for s in h["hs"] for m in s["moc"] if m["tt"] in ("qua", "sap", "con")]
    for f in MOC_THEM:
        moc += f(c, le, nay)
    kt = {}
    for r in c.execute("SELECT ho_so_id,tra_loi FROM kiem_tra WHERE loai='cong_nhan' ORDER BY id"):
        kt[r["ho_so_id"]] = json.loads(r["tra_loi"] or "{}").get("xong_kt")
    for h in ds:                                  # đơn công nhận: kiểm tra yếu tố loại trừ trong 01 tháng
        if h["loai"] == "SK" and doc_ngay(h["ngay_nop_cn"]) and not h["tt"].get("cty") and not h["tt"].get("gc1") and not kt.get(h["id"]):
            han = cong_thang(doc_ngay(h["ngay_nop_cn"]), 1)
            moc.append(dict(id=h["id"], ma=h["ma"], ten_hs=h["ten"], loai="don", ten="Kiểm tra yếu tố loại trừ, trước khi lập Hội đồng", chu_tri="P. KTAT", han=_iso(han), can_cu=f"{Q418}, điểm b khoản 4 Điều 35", tt=tinh_trang(han, None, nay)))
    return dict(so=so, moc=sorted(moc, key=lambda x: x["han"]), thuong=ds_thuong(c), thu_lao=ds_thu_lao(c, nay), hop=hop, goi_y=goi_y_hop(ds, nay), ngay_le="\n".join(sorted(map(_iso, le))),
                chua_vao=[dict(id=h["id"], ma=h["ma"], ten=h["ten"], loai=h["loai"]) for h in ds if h["loai"] in ("NV", "DV") and h["id"] not in {x["ho_so_id"] for x in so}])


# ------------------------------------------------------------ ghi
def _gia_tri(v, nhan, kieu, chon, c=None):
    v = str(v).strip() if v is not None else ""
    if kieu == "tich":
        return int(v in ("1", "on", "True", "true"))
    if not v:
        return None
    if kieu == "ngay":
        d = doc_ngay(v) if re.fullmatch(r"\d{4}-\d\d-\d\d", v) else None
        if not d or not 2000 <= d.year <= 2100:
            raise Loi(f"{nhan}: ngày không hợp lệ.")
        return v
    if kieu == "tien":
        s = re.sub(r"\s", "", v)
        if not re.fullmatch(r"\d+|\d{1,3}(\.\d{3})+|\d{1,3}(,\d{3})+", s) or len(re.sub(r"\D", "", s)) > 14:
            raise Loi(f"{nhan}: nhập số đồng nguyên, ví dụ 1.150.000.000.")
        return int(re.sub(r"\D", "", s))
    if kieu == "nguyen":
        if not re.fullmatch(r"[1-9]\d?", v):
            raise Loi(f"{nhan}: nhập số nguyên từ 1.")
        return int(v)
    if kieu == "nguyen0":
        if not re.fullmatch(r"\d{1,9}", v):
            raise Loi(f"{nhan}: lựa chọn không hợp lệ.")
        return int(v)
    if kieu == "dem":
        if not re.fullmatch(r"\d{1,3}", v):
            raise Loi(f"{nhan}: nhập số phiếu.")
        return int(v)
    if kieu == "nam":
        if not re.fullmatch(r"20[1-9]\d", v):
            raise Loi(f"{nhan}: nhập năm đủ 04 chữ số.")
        return int(v)
    if kieu == "hs":
        r = c.execute("SELECT id FROM ho_so WHERE ma=? AND da_xoa=0", (v.split(" ")[0].upper(),)).fetchone()
        if not r:
            raise Loi(f"{nhan}: không tìm thấy hồ sơ có mã {v[:40]}.")
        return r["id"]
    if kieu == "so":
        if not re.fullmatch(r"\d{1,3}([.,]\d{1,3})?", v):
            raise Loi(f"{nhan}: nhập số, ví dụ 7 hoặc 7,5.")
        return float(v.replace(",", "."))
    if kieu == "chon" and v not in chon:
        raise Loi(f"{nhan}: lựa chọn không hợp lệ.")
    if len(v) > 20000:
        raise Loi(f"{nhan}: nội dung quá dài.")
    return v


def _dong_bo_mau(c, i, cap):
    """Thêm mốc, danh mục hồ sơ theo loại; bỏ mốc mẫu chưa nhập gì của loại cũ."""
    ma = {m[0] for m in MAU[cap]}
    for r in c.execute("SELECT * FROM dh_moc WHERE ho_so_id=? AND ma IS NOT NULL AND ma NOT LIKE 'bc_-%'", (i,)).fetchall():
        if r["ma"] not in ma and not any(r[k] for k in ("han_tay", "ngay_xong", "van_ban", "khac_phuc", "ghi_chu", "bo_qua")):
            c.execute("DELETE FROM dh_moc WHERE id=?", (r["id"],))
    for m in MAU[cap]:
        c.execute("INSERT INTO dh_moc(ho_so_id,ma,ten,chu_tri) VALUES(?,?,?,?) ON CONFLICT(ho_so_id,ma) DO UPDATE SET ten=excluded.ten,chu_tri=COALESCE(dh_moc.chu_tri,excluded.chu_tri)", (i, m[0], m[1], m[2]))
    if not c.execute("SELECT 1 FROM dh_tep WHERE ho_so_id=?", (i,)).fetchone():
        c.executemany("INSERT INTO dh_tep(ho_so_id,nhom,ten,trang_thai) VALUES(?,?,?,'chua')", [(i, a, b) for a, b in (_T_NV if cap in ("cty", "gc1") else _T_DV) + _T_CHUNG])


def _kiem_thu_tu(v, cap, ten):
    """Các ngày phải theo thứ tự."""
    a = [(k, v.get(k)) for k in cap if v.get(k)]
    for (k1, x), (k2, y) in zip(a, a[1:]):
        if y < x:
            raise Loi(f"{ten[k2]} ({_vn(y)}) sớm hơn {ten[k1][0].lower() + ten[k1][1:] if not ten[k1].startswith('P.') else ten[k1]} ({_vn(x)}).")


def luu(c, d, ghi):
    b = d.get("bang")
    if b not in BANG:
        raise Loi("Loại dữ liệu không hợp lệ.")
    ten_b, cot = BANG[b]
    nhan = {k: n for k, n, *_ in cot}
    theo_hs = b not in KHONG_HS
    i = d.get("ho_so_id")
    if theo_hs:
        h = c.execute("SELECT * FROM ho_so WHERE id=? AND da_xoa=0", (i,)).fetchone()
        if not h:
            raise Loi("Không tìm thấy hồ sơ.")
        if b == "dh" and h["loai"] not in ("NV", "DV"):
            raise Loi("Chỉ nhiệm vụ hoặc dịch vụ mới đưa vào sổ điều hành.")
        if (b in BANG_CON or b in CAN_SO) and not c.execute("SELECT 1 FROM dh WHERE ho_so_id=?", (i,)).fetchone():
            raise Loi("Nhập thông tin quản lý của hồ sơ trước.")
    khoa = "ho_so_id" if b == "dh" else "id"
    kid = i if b == "dh" else d.get("id")
    cu = c.execute(f"SELECT * FROM {b} WHERE {khoa}=?", (kid,)).fetchone() if kid else None
    if kid and not cu and b != "dh":
        raise Loi("Dòng này không còn. Mở lại trang rồi nhập tiếp.")
    if cu and theo_hs and cu["ho_so_id"] != i:
        raise Loi("Dòng này thuộc hồ sơ khác.")
    if cu and "sua_luc_cu" in d and (d["sua_luc_cu"] or None) != cu["sua_luc"]:
        raise Loi("Dòng này vừa được sửa ở cửa sổ khác. Mở lại trang rồi sửa tiếp.")
    v = {k: _gia_tri(d.get(k), n, kieu, lc, c) for k, n, kieu, _, lc in cot if k in d or not cu}
    day = {**(dict(cu) if cu else {}), **v}
    for k in BAT_BUOC.get(b, []):
        if day.get(k) in (None, ""):
            raise Loi(f"Chưa nhập: {nhan[k]}.")
    nay = date.today().isoformat()
    for k in ("ngay_xong", "ngay_ve", "ngay_chi", "ngay_ky", "ngay_thanh_ly", "ngay_bb", "ngay_qd") + (("ngay",) if b == "dh_chi" else ()) + tuple(DA_QUA.get(b, "").split()):
        if v.get(k) and v[k] > nay:
            raise Loi(f"{nhan[k]} không được sau hôm nay; ngày dự kiến nhập ở ô khác hoặc ghi chú.")
    if b == "dh":
        _kiem_thu_tu(day, ["bat_dau", "ket_thuc"], nhan)
        if (h["loai"] == "NV") != (day["cap"] in ("gc1", "cty")):
            raise Loi("Loại trong sổ không khớp loại hồ sơ (nhiệm vụ hoặc dịch vụ).")
        for k in ("tran_dau", "tran_tong"):
            if day.get(k) is not None and not 0 < day[k] <= 100:
                raise Loi(f"{nhan[k]} phải trong khoảng 0 đến 100.")
    if b == "dh_cap_von":
        _kiem_thu_tu(day, ["ngay_lap", "ngay_kt_nhan", "ngay_trinh", "ngay_duyet", "ngay_chuyen", "ngay_tc_nhan", "ngay_gui", "ngay_ve"], nhan)
        if bool(day.get("ngay_ve")) != (day.get("so_cap") is not None):
            raise Loi("Ngày vốn về và số được cấp phải nhập cùng nhau.")
        if c.execute("SELECT 1 FROM dh_cap_von WHERE ho_so_id=? AND lan=? AND id<>?", (i, day["lan"], kid or 0)).fetchone():
            raise Loi(f"Đã có lần cấp vốn {day['lan']}.")
    if b == "dh_hop_dong":
        _kiem_thu_tu(day, ["ngay_ky", "ngay_thanh_ly"], nhan)
        if day.get("ngay_ky") and not (day.get("so_hd") and day.get("gia_tri")):
            raise Loi("Hợp đồng đã ký phải có số và giá trị.")
    if b == "dh_dieu_chinh":
        if day.get("ket_thuc_moi") and not day.get("ket_thuc_cu"):
            raise Loi("Gia hạn phải nhập cả thời hạn cũ và thời hạn mới.")
        _kiem_thu_tu(day, ["ket_thuc_cu", "ket_thuc_moi"], nhan)
    if b == "dh_thuong":
        _kiem_thu_tu(day, ["ngay_trinh", "ngay_qd", "ngay_chi"], nhan)
        if day.get("ngay_qd") and not (day.get("van_ban") and day.get("muc_tg")):
            raise Loi("Đã có quyết định thì phải nhập số quyết định và mức thưởng.")
        if day.get("ngay_chi") and not day.get("ngay_qd"):
            raise Loi("Chưa có ngày quyết định nên chưa ghi được ngày chi.")
        cu = cu or c.execute("SELECT * FROM dh_thuong WHERE ho_so_id=?", (i,)).fetchone()
        if cu and not kid:
            raise Loi("Hồ sơ này đã có dòng thưởng. Mở lại trang rồi sửa.")
    if b == "dh_thu_lao":
        if day.get("lam_loi") is not None and day.get("so_lan") is not None:
            raise Loi("Chỉ nhập một cách tính: tiền làm lợi hoặc số lần mức lương cơ sở.")
        if day.get("ngay_chi") and not day.get("tien_tg"):
            raise Loi("Đã chi thì phải nhập số thù lao tác giả.")
        _kiem_thu_tu(day, ["ngay_trinh", "ngay_chi"], nhan)
        khac = {r[0] for r in c.execute("SELECT ky FROM dh_thu_lao WHERE ho_so_id=? AND id<>?", (i, kid or 0))}
        if day["ky"] in khac:
            raise Loi(f"Đã có dòng {KY[day['ky']].lower()}.")
        if day["ky"] == "gop" and khac & {"1", "2", "3"} or day["ky"] in "123" and "gop" in khac:
            raise Loi("Không nhập đồng thời trả 01 lần và trả từng năm.")
    if b == "dh_hop":
        _kiem_thu_tu(day, ["ngay_moi", "ngay_hop", "ngay_bb"], nhan)
        if day.get("ngay_bb") and not day.get("van_ban"):
            raise Loi("Đã ban hành biên bản thì phải nhập số.")
    if b == "dh_hop_hs":
        _kiem_thu_tu(day, ["ngay_bo_sung", "ngay_trinh"], nhan)
    for f in KIEM_THEM:
        f(c, b, day, kid if cu else None, nhan, i)
    if b == "dh_moc" and not cu:
        ma = d.get("ma")
        if ma is not None and not re.fullmatch(r"bc[qt]-\d{4}-[1-4]", str(ma)):
            raise Loi("Mã mốc không hợp lệ.")
        v["ma"] = ma
    luc = datetime.now().isoformat(sep=" ")
    if cu:
        doi = [k for k in v if k in cu.keys() and (cu[k] if cu[k] != "" else None) != v[k] and not (cu[k] in (None, 0) and v[k] in (None, 0))]
        if doi:
            c.execute(f"UPDATE {b} SET {','.join(k + '=?' for k in doi)},sua_luc=? WHERE {khoa}=?", [v[k] for k in doi] + [luc, cu[khoa]])
            ghi(c, "Sửa " + ten_b[0].lower() + ten_b[1:], i if theo_hs else day.get("hs_id"), json.dumps({k: [cu[k], v[k]] for k in doi}, ensure_ascii=False))
        kid = cu[khoa]
    else:
        if theo_hs:
            v["ho_so_id"] = i
        if b in CHA:
            cot_cha, bang_cha = CHA[b]
            if not c.execute(f"SELECT 1 FROM {bang_cha} WHERE id=?", (d.get(cot_cha),)).fetchone():
                raise Loi("Không tìm thấy dòng gốc. Mở lại trang rồi nhập tiếp.")
            v[cot_cha] = d[cot_cha]
        if b == "dh_hop_hs":
            hop = c.execute("SELECT loai FROM dh_hop WHERE id=?", (d.get("hop_id"),)).fetchone()
            if not hop:
                raise Loi("Không tìm thấy đợt họp.")
            if c.execute("SELECT 1 FROM dh_hop_hs WHERE hop_id=? AND ho_so_id=?", (d["hop_id"], i)).fetchone():
                raise Loi("Hồ sơ đã có trong đợt họp này.")
            if (hop["loai"] in ("nv", "nt")) != (h["loai"] == "NV") or h["loai"] == "DV":
                raise Loi("Loại hồ sơ không khớp nội dung họp.")
            v["hop_id"] = d["hop_id"]
        v["sua_luc"] = luc
        kid2 = c.execute(f"INSERT INTO {b}({','.join(v)}) VALUES({','.join('?' * len(v))})", list(v.values())).lastrowid
        kid = i if b == "dh" else kid2
        ghi(c, "Thêm " + ten_b[0].lower() + ten_b[1:], i if theo_hs else v.get("hs_id"), json.dumps(v, ensure_ascii=False))
    if b == "dh":
        _dong_bo_mau(c, i, day["cap"])
    return kid


def xoa(c, d, ghi):
    b = d.get("bang")
    if b not in BANG or b == "dh":
        raise Loi("Không xóa được loại dữ liệu này.")
    r = c.execute(f"SELECT * FROM {b} WHERE id=?", (d.get("id"),)).fetchone()
    if not r:
        raise Loi("Dòng này không còn.")
    if b == "dh_moc" and r["ma"] and not r["ma"].startswith(("bcq-", "bct-")):
        raise Loi("Mốc theo quy trình không xóa; chọn “Không áp dụng mốc này” khi sửa.")
    kem = [x for f in XOA_THEM for x in f(c, b, r["id"])]
    if b == "dh_hop":
        kem += [dict(x) for x in c.execute("SELECT * FROM dh_hop_hs WHERE hop_id=?", (r["id"],))]
        c.execute("DELETE FROM dh_hop_hs WHERE hop_id=?", (r["id"],))
    c.execute(f"DELETE FROM {b} WHERE id=?", (r["id"],))
    ghi(c, "Xóa " + BANG[b][0][0].lower() + BANG[b][0][1:], next((r[k] for k in ("ho_so_id", "hs_id") if k in r.keys()), None), json.dumps({**dict(r), "kem": kem}, ensure_ascii=False))


def luu_ngay_le(c, s, ghi):
    ra = set()
    for x in str(s or "").split():
        m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", x)
        d = doc_ngay(f"{m[3]}-{int(m[2]):02d}-{int(m[1]):02d}" if m else x if re.fullmatch(r"\d{4}-\d\d-\d\d", x) else "")
        if not d:
            raise Loi(f"Ngày nghỉ không hợp lệ: {x}. Nhập dạng ngày/tháng/năm, mỗi dòng một ngày.")
        ra.add(d.isoformat())
    c.execute("INSERT INTO thong_tin(khoa,gia_tri) VALUES('ngay_le',?) ON CONFLICT(khoa) DO UPDATE SET gia_tri=excluded.gia_tri", ("\n".join(sorted(ra)),))
    ghi(c, "Sửa ngày nghỉ lễ", None, "\n".join(sorted(ra)))


# ------------------------------------------------------------ xuất Excel
def trang_excel(c, trang, ds):
    t = tong_quan(c, ds)
    cap = lambda x: "Quỹ KHCN" if x == "quy" else "Công ty" if x == "cty" else x and "Khác"
    trang("Sổ BM-HD-KT-08-13", ["TT", "Mã", "Tên, văn bản giao", "Phòng chủ trì", "Tiến độ", "Kinh phí duyệt", "Đã cấp", "Đã chi", "Vướng mắc, nơi xử lý", "Hạn tiếp theo", "Nguồn", "Cảnh báo"], [5, 14, 60, 16, 24, 17, 17, 17, 40, 36, 12, 60],
          [[n, d["ma"], d["ten"] + (f"\n{d['van_ban_giao']}" if d["van_ban_giao"] else ""), d["phong"], TRANG_THAI[d["trang_thai"]], d["duyet"], d["da_cap"], d["da_chi"], " – ".join(x for x in (d["vuong_mac"], d["noi_xu_ly"]) if x),
            f"{_vn(d['han_toi']['han'])}: {d['han_toi']['ten']}" if d["han_toi"] else "", cap(d["nguon_von"]), "\n".join(d["canh_bao"])] for n, d in enumerate(t["so"], 1)])
    trang("Mốc hạn", ["Mã", "Hồ sơ", "Mốc", "Chủ trì", "Hạn", "Tình trạng", "Căn cứ"], [14, 60, 44, 24, 13, 14, 34], [[m["ma"], m["ten_hs"], m["ten"], m["chu_tri"], _vn(m["han"]), {"qua": "Quá hạn", "sap": "Sắp đến", "con": "Còn hạn"}[m["tt"]], m["can_cu"]] for m in t["moc"]])
    trang("Hợp đồng, cấp vốn, chi", ["Mã", "Loại", "Nội dung", "Số văn bản", "Ngày", "Trước thuế", "Thuế GTGT", "Ghi chú"], [14, 16, 60, 30, 13, 18, 16, 40],
          [[d["ma"], "Hợp đồng", x["goi"], x["so_hd"], x["ngay_ky"] and _vn(x["ngay_ky"]), x["gia_tri"], x["thue"], x["ghi_chu"]] for d in t["so"] for x in c.execute("SELECT * FROM dh_hop_dong WHERE ho_so_id=?", (d["ho_so_id"],))] +
          [[d["ma"], "Vốn đã về" if x["so_cap"] is not None else "Đề nghị vốn", f"Lần {x['lan']}", x["van_ban"], _vn(x["ngay_ve"] or x["ngay_gui"]) if x["ngay_ve"] or x["ngay_gui"] else "", x["so_cap"] if x["so_cap"] is not None else x["so_de_nghi"], None, x["ghi_chu"]] for d in t["so"] for x in c.execute("SELECT * FROM dh_cap_von WHERE ho_so_id=? ORDER BY lan", (d["ho_so_id"],))] +
          [[d["ma"], {"chi": "Chi", "tam_ung": "Tạm ứng", "hoan": "Hoàn trả"}[x["loai"]], x["noi_dung"], x["van_ban"], _vn(x["ngay"]), x["so_tien"] * (-1 if x["loai"] == "hoan" else 1), x["thue"], ""] for d in t["so"] for x in c.execute("SELECT * FROM dh_chi WHERE ho_so_id=? ORDER BY ngay", (d["ho_so_id"],))])
    TT = {"chua": "Chưa ghi", "da_trinh": "Đã trình", "da_qd": "Có quyết định", "da_chi": "Đã chi", "khong": "Không theo dõi"}
    trang("Thưởng ý tưởng", ["Mã", "Tên", "Tác giả", "Loại", "Ngày xét", "Tình trạng", "Tác giả (đồng)", "Hỗ trợ (đồng)", "Quyết định", "Ngày chi"], [14, 60, 26, 16, 13, 16, 15, 15, 30, 13],
          [[x["ma"], x["ten"], x["tac_gia"], {"sk": "Sáng kiến", "dm": "ĐMST/CCHC"}.get(x["loai"], "Chưa được công nhận"), x["ngay"] and _vn(x["ngay"]), TT[x["tt"]]] + ([x["ghi"]["muc_tg"], x["ghi"]["muc_ht"], x["ghi"]["van_ban"], x["ghi"]["ngay_chi"] and _vn(x["ghi"]["ngay_chi"])] if x["ghi"] else [None] * 4) for x in t["thuong"]])
    TL = {"da_chi": "Đã chi", "da_trinh": "Đã trình", "cho_nam": "Chưa hết năm", "den_ky": "Chưa ghi chi trả", "khong_ngay": "Thiếu ngày công nhận"}
    trang("Thù lao", ["Mã", "Tên", "Tác giả", "Cấp công nhận", "Quyết định", "Kỳ", "Từ", "Đến", "Tình trạng", "Tiền làm lợi", "Thù lao tác giả", "Áp dụng lần đầu", "Ngày chi", "Lưu ý"], [14, 55, 26, 14, 30, 22, 13, 13, 18, 16, 16, 16, 13, 50],
          [[x["ma"], x["ten"], x["tac_gia"], "EVNGENCO1" if x["cap"] == "gc1" else "Công ty", x["van_ban"], KY[k["ky"]], k["tu"] and _vn(k["tu"]), k["den"] and _vn(k["den"]), TL[k["tt"]]] + ([k["ghi"]["lam_loi"], k["ghi"]["tien_tg"], k["ghi"]["tien_ad"], k["ghi"]["ngay_chi"] and _vn(k["ghi"]["ngay_chi"])] if k["ghi"] else [None] * 4) + ["\n".join(k["canh_bao"])]
           for x in t["thu_lao"] for k in x["ky"]])
