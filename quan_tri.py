# -*- coding: utf-8 -*-
"""Sổ điều hành, phần quản trị: kế hoạch năm, Hội đồng, nghiệm thu, dừng, tài sản, áp dụng, khen thưởng, báo cáo.

Trang chỉ tính và nhắc theo dữ liệu đã nhập; Hội đồng và người có thẩm quyền quyết định.
Bước chỉ có trong dự thảo lần 06 không nhắc hạn trước ngày 01/01/2027, vì khi đó chưa có dự thảo.
"""
import io
import re
import unicodedata
from datetime import date, timedelta

import dieu_hanh as D
from dieu_hanh import CK, DT, PHONG, Q418, Loi, _iso, _tien, _vn, cong_lv, tinh_trang
from tieu_chi import cong_thang, doc_ngay

TU_DT = date(2027, 1, 1)

LUOC_DO = """
CREATE TABLE IF NOT EXISTS qt_kh(id INTEGER PRIMARY KEY, nam INTEGER NOT NULL UNIQUE, ngay_dh TEXT, ngay_rs TEXT, ngay_dk TEXT, ngay_th TEXT, ngay_trinh TEXT, ngay_gui TEXT, vb_gui TEXT, ngay_giao TEXT, vb_giao TEXT, ngay_dm TEXT, vb_dm TEXT, ghi_chu TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS qt_kh_dong(id INTEGER PRIMARY KEY, nam INTEGER NOT NULL, nhom TEXT NOT NULL, ten TEXT NOT NULL, hs_id INTEGER REFERENCES ho_so(id), tinh_trang TEXT, phat_sinh TEXT, phong TEXT, chu_tri TEXT, nguon TEXT, kinh_phi INTEGER, kinh_phi_giao INTEGER,
  thoi_gian TEXT, can_thiet TEXT, san_pham TEXT, noi_ap_dung TEXT, von1 INTEGER, von2 INTEGER, von3 INTEGER, von4 INTEGER, tien_do_quy TEXT, trung_lap TEXT, rui_ro TEXT, vb_chap_thuan TEXT, ngay_chap_thuan TEXT, dat REAL, ket_qua TEXT, ghi_chu TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS qt_hd(id INTEGER PRIMARY KEY, loai TEXT, ten TEXT, van_ban TEXT, ngay_lap TEXT, ngay_het TEXT, xet_sk INTEGER DEFAULT 0, xet_nv INTEGER DEFAULT 0, xet_nt INTEGER DEFAULT 0, ghi_chu TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS qt_hd_tv(id INTEGER PRIMARY KEY, hd_id INTEGER NOT NULL REFERENCES qt_hd(id), chuc_vu TEXT, ho_ten TEXT, phong TEXT, vai TEXT, tc INTEGER DEFAULT 0, dt INTEGER DEFAULT 0, cd INTEGER DEFAULT 0, kn TEXT, ngay_thoi TEXT, ghi_chu TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS qt_du(id INTEGER PRIMARY KEY, hop_id INTEGER NOT NULL REFERENCES dh_hop(id), tv_id INTEGER NOT NULL REFERENCES qt_hd_tv(id), tt TEXT, kbp INTEGER DEFAULT 0, UNIQUE(hop_id, tv_id));
CREATE TABLE IF NOT EXISTS qt_nt(id INTEGER PRIMARY KEY, ho_so_id INTEGER NOT NULL UNIQUE REFERENCES ho_so(id), ngay_tt TEXT, ngay_gs TEXT, ngay_tc TEXT, ngay_lcnt TEXT, xep_loai TEXT, nguyen_nhan TEXT, giai_trinh TEXT, vb_kht TEXT, ngay_kht TEXT,
  ngay_nop_gc1 TEXT, vb_nop_gc1 TEXT, ngay_nop_ct TEXT, vb_nop_ct TEXT, ghi_chu TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS qt_pb(id INTEGER PRIMARY KEY, ho_so_id INTEGER NOT NULL REFERENCES ho_so(id), nguoi TEXT, don_vi TEXT, ung_dung INTEGER DEFAULT 0, ngay_giao TEXT, han TEXT, ngay_co TEXT, y_kien TEXT, ghi_chu TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS qt_dung(id INTEGER PRIMARY KEY, ho_so_id INTEGER NOT NULL REFERENCES ho_so(id), loai TEXT, truong_hop TEXT, ngay_bao TEXT, ngay_ngung TEXT, vb_de_nghi TEXT, nguyen_nhan TEXT, da_lam TEXT, chua_lam TEXT, phuong_an TEXT, ngay_nt TEXT, xu_ly_hd TEXT, hop_le INTEGER,
  thu_hoi INTEGER, ngay_thu TEXT, vb_qd TEXT, ngay_qd TEXT, ngay_tiep TEXT, ghi_chu TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS qt_ts(id INTEGER PRIMARY KEY, hs_id INTEGER REFERENCES ho_so(id), ten TEXT, loai TEXT, so_luong REAL, dvt TEXT, ky_hieu TEXT, gia_tri INTEGER, nguon TEXT, don_vi_ql TEXT, vi_tri TEXT, vb_bg TEXT, ngay_bg TEXT, tinh_trang TEXT, vb_tt TEXT, ngay_tc TEXT, so_the TEXT, ghi_chu TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS qt_ad(id INTEGER PRIMARY KEY, hs_id INTEGER NOT NULL UNIQUE REFERENCES ho_so(id), ap_dung TEXT, don_vi TEXT, pham_vi TEXT, vb_pa TEXT, bat_dau TEXT, ket_qua TEXT, ngay_dg TEXT, ly_do TEXT, nhan_rong TEXT, shtt TEXT, shtt_loai TEXT, so_don TEXT, ngay_nop TEXT, so_vb TEXT, ngay_cap TEXT, ngay_het TEXT,
  mbe TEXT, vb_mbe TEXT, ngay_cong_bo TEXT, noi_cong_bo TEXT, ghi_chu TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS qt_kt(id INTEGER PRIMARY KEY, ten TEXT, nam INTEGER, loai TEXT, cap TEXT, hs_id INTEGER REFERENCES ho_so(id), nguon TEXT, luong_cs INTEGER, trong_kh TEXT, vb_trinh TEXT, ngay_trinh TEXT, vb_qd TEXT, ngay_qd TEXT, ngay_chi TEXT, ghi_chu TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS qt_kt_ng(id INTEGER PRIMARY KEY, kt_id INTEGER NOT NULL REFERENCES qt_kt(id), ho_ten TEXT, phong TEXT, thanh_tich TEXT, muc INTEGER, ghi_chu TEXT, sua_luc TEXT);
CREATE TABLE IF NOT EXISTS qt_bc(id INTEGER PRIMARY KEY, loai TEXT, nam INTEGER, ky INTEGER, ten TEXT, han TEXT, ngay_gui TEXT, van_ban TEXT, noi_nhan TEXT, ghi_chu TEXT, sua_luc TEXT);
"""
THEM_COT = [("dh_hop", "hd_id", "INTEGER REFERENCES qt_hd(id)"), ("dh_hop", "quy_dinh", "TEXT"), ("dh_hop_hs", "phieu_1", "INTEGER"), ("dh_hop_hs", "phieu_2", "INTEGER"), ("dh_hop_hs", "phieu_3", "INTEGER")]

# nhóm kế hoạch: (mục trong Phụ lục III của QĐ 418, tên)
NHOM_KH = {"nv_gc1": ("1.1", "Nhiệm vụ cấp EVNGENCO1"), "nv_cty": ("1.2", "Nhiệm vụ cấp Đơn vị"), "ho_tro": ("1.3", "Nhu cầu cần EVNGENCO1 hỗ trợ"), "dv_shtt": ("2.1", "Dịch vụ sở hữu trí tuệ"), "dv_cg": ("2.2", "Dịch vụ chuyển giao công nghệ"), "dv_tc": ("2.3", "Dịch vụ tiêu chuẩn, đo lường, chất lượng"),
           "dv_tt": ("2.4", "Dịch vụ thông tin KHCNĐMST"), "dv_dt": ("2.5", "Đào tạo, hợp tác KHCNĐMST"), "dv_kh": ("2.6", "Hoạt động hỗ trợ khác"), "sk_gc1": ("3.1", "Sáng kiến cấp EVNGENCO1"), "sk_cty": ("3.2", "Sáng kiến cấp cơ sở"), "ql": ("4", "Quản lý hoạt động KHCNĐMST"), "cds": ("", "Chuyển đổi số, việc khác của Công ty")}
TT_KH = {"de_xuat": "Phòng đề xuất", "da_gui": "Đã đăng ký EVNGENCO1", "giao": "Đã được giao", "khong": "Không được chấp thuận", "xong": "Đã hoàn thành", "chuyen": "Chuyển sang năm sau", "dung": "Dừng"}
PS_KH = {"trong": "Trong kế hoạch đầu năm", "chuyen_tiep": "Chuyển tiếp từ năm trước", "bo_sung": "Bổ sung, điều chỉnh", "dot_xuat": "Đột xuất"}
NGUON = {"quy": "EVNGENCO1", "cty": "Đơn vị", "khac": "Nguồn khác"}
VAI = {"ct": "Chủ tịch", "pct": "Phó Chủ tịch", "tt": "Ủy viên thường trực", "uv": "Ủy viên", "pb": "Ủy viên phản biện", "tk": "Thư ký"}
LOAI_HD = {"hd": "Hội đồng KHCN", "td": "Tổ thẩm định kinh phí", "tv": "Tổ tư vấn, hỗ trợ"}
XL = {"xs": "Xuất sắc", "dat": "Đạt", "kd": "Không đạt"}
TH_DUNG = {"a": "a) Không còn nhu cầu", "b": "b) Yếu tố, bối cảnh mới phát sinh", "c": "c) Không đáp ứng tiến độ báo cáo, giao nộp", "d": "d) Hết hạn mà không nộp hồ sơ nghiệm thu", "e": "e) Đơn vị chủ trì không còn khả năng thực hiện", "f": "f) Bị đình chỉ theo yêu cầu của cơ quan có thẩm quyền"}
LOAI_TS = {"thiet_bi": "Thiết bị", "phan_mem": "Phần mềm", "mau": "Mẫu thử", "tai_lieu": "Tài liệu", "vat_tu": "Vật tư", "khac": "Khác"}
TT_TS = {"chua": "Chưa bàn giao", "chua_ro": "Chưa xác định", "dung": "Đang sử dụng", "kho": "Cất giữ, chưa dùng", "hong": "Hư hỏng", "pha_huy": "Bị phá hủy khi thử", "thanh_ly": "Đã thanh lý"}
SHTT = {"chua": "Chưa đánh giá", "khong": "Đã đánh giá, không đăng ký", "can": "Cần đăng ký", "da_nop": "Đã nộp đơn", "da_cap": "Đã được cấp"}
LOAI_KT = {"nv_xs": "Nhiệm vụ nghiệm thu loại Xuất sắc", "sk_nv": "Sáng kiến phát triển thành nhiệm vụ, sáng kiến cấp EVN", "mbe": "Sản phẩm Make by EVN", "chung": "Thành tích chung trong năm"}
TRAN_KT = {"nv_xs": {"evn": 20, "gc1": 15, "cty": 10}, "sk_nv": {"evn": 15, "gc1": 10, "cty": 5}, "mbe": {"evn": 20, "gc1": 20, "cty": 20}}
CAP3 = {"evn": "EVN", "gc1": "EVNGENCO1", "cty": "Đơn vị"}
LOAI_BC = {"quy": "Báo cáo quý", "nam": "Báo cáo ý tưởng, sáng kiến, ĐMST trong năm", "hop": "Họp rà soát hằng tháng", "kt": "Kiểm tra việc thực hiện Hướng dẫn", "khac": "Báo cáo khác"}

HS = "mã hồ sơ, gõ để tìm"
D.BANG.update({
    "qt_kh": ("Kế hoạch năm", [("nam", "Năm kế hoạch", "nam", 2, ""), ("ngay_dh", "Thông báo định hướng", "ngay", 2, ""), ("ngay_rs", "Rà soát việc chuyển tiếp", "ngay", 2, ""), ("ngay_dk", "Nhận đủ đăng ký của các phòng", "ngay", 2, ""), ("ngay_th", "Rà soát, tổng hợp xong", "ngay", 2, ""), ("ngay_trinh", "Trình Phó Giám đốc", "ngay", 2, ""),
        ("ngay_gui", "Gửi EVNGENCO1", "ngay", 2, ""), ("vb_gui", "Số văn bản gửi", "chu", 4, ""), ("ngay_giao", "EVNGENCO1 giao kế hoạch", "ngay", 2, ""), ("vb_giao", "Quyết định giao", "chu", 4, ""), ("ngay_dm", "Giao đầu mối trong Công ty", "ngay", 2, ""), ("vb_dm", "Văn bản giao đầu mối", "chu", 4, ""), ("ghi_chu", "Ghi chú", "dai", 6, "")]),
    "qt_kh_dong": ("Dòng kế hoạch", [("nam", "Năm", "nam", 1, ""), ("nhom", "Loại hoạt động", "chon", 3, {k: f"{m} {t}".strip() for k, (m, t) in NHOM_KH.items()}), ("hs_id", "Hồ sơ liên quan", "hs", 2, HS), ("ten", "Tên hoạt động", "dai", 6, ""), ("tinh_trang", "Tình trạng", "chon", 3, TT_KH), ("phat_sinh", "Nguồn gốc", "chon", 3, PS_KH),
        ("phong", "Phòng đề xuất, chủ trì", "goi_y", 2, PHONG), ("chu_tri", "Người chủ trì", "chu", 2, ""), ("thoi_gian", "Thời gian thực hiện", "chu", 2, "từ tháng/năm đến tháng/năm"), ("nguon", "Nguồn kinh phí", "chon", 2, NGUON), ("kinh_phi", "Kinh phí đề nghị (đồng)", "tien", 2, ""), ("kinh_phi_giao", "Kinh phí được giao (đồng)", "tien", 2, ""),
        ("can_thiet", "Sự cần thiết, căn cứ", "dai", 6, ""), ("san_pham", "Mục tiêu, sản phẩm, chỉ tiêu phải đạt", "dai", 6, ""), ("noi_ap_dung", "Nơi áp dụng, hiệu quả dự kiến", "dai", 6, ""), ("von1", "Vốn quý I (đồng)", "tien", 3, ""), ("von2", "Vốn quý II (đồng)", "tien", 3, ""), ("von3", "Vốn quý III (đồng)", "tien", 3, ""), ("von4", "Vốn quý IV (đồng)", "tien", 3, ""),
        ("tien_do_quy", "Tiến độ theo quý", "dai", 6, ""), ("trung_lap", "Kết quả rà trùng lặp", "dai", 3, ""), ("rui_ro", "Rủi ro an toàn, an toàn thông tin", "dai", 3, ""), ("vb_chap_thuan", "Văn bản chấp thuận bổ sung, đột xuất", "chu", 4, ""), ("ngay_chap_thuan", "Ngày chấp thuận", "ngay", 2, ""),
        ("dat", "Mức hoàn thành %", "so", 2, ""), ("ket_qua", "Kết quả thực hiện", "dai", 4, "ghi rõ ngày số liệu"), ("ghi_chu", "Ghi chú", "dai", 6, "")]),
    "qt_hd": ("Hội đồng, tổ", [("loai", "Loại", "chon", 2, LOAI_HD), ("ten", "Tên", "chu", 4, ""), ("van_ban", "Quyết định thành lập", "chu", 2, ""), ("ngay_lap", "Ngày quyết định", "ngay", 2, ""), ("ngay_het", "Ngày thôi hiệu lực", "ngay", 2, "khi có quyết định thay thế"),
        ("xet_sk", "Xét ý tưởng, sáng kiến", "tich", 2, ""), ("xet_nv", "Xét duyệt, tuyển chọn nhiệm vụ", "tich", 2, ""), ("xet_nt", "Nghiệm thu nhiệm vụ", "tich", 2, ""), ("ghi_chu", "Ghi chú", "dai", 6, "")]),
    "qt_hd_tv": ("Thành viên", [("chuc_vu", "Chức danh theo quyết định", "chu", 3, ""), ("ho_ten", "Họ và tên", "chu", 3, "để trống nếu chưa xác định"), ("phong", "Phòng, phân xưởng", "goi_y", 2, PHONG + ["Ban Giám đốc", "Công đoàn"]), ("vai", "Vai trò", "chon", 2, VAI), ("kn", "Có từ 05 năm kinh nghiệm", "chon", 2, CK),
        ("tc", "Chuyên môn tài chính - kế toán", "tich", 2, ""), ("dt", "Chuyên môn dự toán", "tich", 2, ""), ("cd", "Đại diện Công đoàn", "tich", 2, ""), ("ngay_thoi", "Thôi tham gia từ ngày", "ngay", 2, ""), ("ghi_chu", "Ghi chú", "chu", 4, "")]),
    "qt_nt": ("Nghiệm thu", [("ngay_tt", "Báo cáo thẩm tra của thư ký, thường trực", "ngay", 3, ""), ("ngay_gs", "Báo cáo giám sát của đơn vị ứng dụng", "ngay", 3, ""), ("ngay_tc", "P. TCKT xác nhận tạm ứng, chi phí", "ngay", 3, ""), ("ngay_lcnt", "Phòng chủ trì LCNT xác nhận hợp đồng", "ngay", 3, "không có gói thầu thì để trống"), ("xep_loai", "Hội đồng xếp loại", "chon", 2, XL),
        ("nguyen_nhan", "Nguyên nhân khi Không đạt", "chon", 2, {"cq": "Chủ quan", "kq": "Khách quan"}), ("ngay_kht", "Ngày quyết định không hoàn thành", "ngay", 2, ""), ("vb_kht", "Số quyết định không hoàn thành", "chu", 3, ""), ("giai_trinh", "Căn cứ xác định nguyên nhân", "dai", 6, ""),
        ("ngay_nop_gc1", "Giao nộp EVNGENCO1", "ngay", 2, ""), ("vb_nop_gc1", "Biên bản giao nộp EVNGENCO1", "chu", 4, ""), ("ngay_nop_ct", "Giao nộp lưu trữ Công ty", "ngay", 2, ""), ("vb_nop_ct", "Biên bản giao nộp lưu trữ Công ty", "chu", 4, ""), ("ghi_chu", "Ghi chú", "dai", 6, "")]),
    "qt_pb": ("Ý kiến phản biện", [("nguoi", "Người, tổ chức phản biện", "chu", 3, ""), ("don_vi", "Đơn vị", "chu", 3, ""), ("ung_dung", "Thuộc đơn vị ứng dụng kết quả", "tich", 6, ""), ("ngay_giao", "Ngày giao, mời", "ngay", 2, ""), ("han", "Hạn trả ý kiến", "ngay", 2, ""), ("ngay_co", "Ngày nhận ý kiến", "ngay", 2, ""),
        ("y_kien", "Kết luận phản biện", "chon", 3, {"dat": "Đạt, cho nghiệm thu", "sua": "Chỉnh sửa rồi nghiệm thu", "kd": "Không đạt"}), ("ghi_chu", "Ghi chú", "dai", 6, "")]),
    "qt_dung": ("Dừng, tạm dừng", [("loai", "Loại", "chon", 2, {"tam": "Tạm dừng", "dung": "Dừng"}), ("truong_hop", "Trường hợp dừng", "chon", 4, TH_DUNG), ("ngay_bao", "Ngày báo P. KTAT", "ngay", 2, ""), ("ngay_ngung", "Ngừng khoản chi mới từ", "ngay", 2, ""), ("vb_de_nghi", "Văn bản đề nghị", "chu", 2, ""), ("nguyen_nhan", "Đánh giá nguyên nhân", "dai", 6, ""),
        ("da_lam", "Phần đã làm", "dai", 3, ""), ("chua_lam", "Phần chưa làm", "dai", 3, ""), ("phuong_an", "Phương án xử lý", "dai", 6, "tiếp tục, giao đơn vị khác hoặc kết thúc"), ("ngay_nt", "Hội đồng xem xét phần đã làm", "ngay", 2, ""), ("hop_le", "Chi phí được xác định hợp lệ (đồng)", "tien", 2, ""), ("thu_hoi", "Kinh phí đã thu hồi (đồng)", "tien", 2, "không phải thu hồi thì nhập 0"),
        ("ngay_thu", "Ngày thu hồi xong", "ngay", 2, ""), ("xu_ly_hd", "Xử lý hợp đồng, vật tư", "dai", 4, ""), ("ngay_qd", "Ngày quyết định", "ngay", 2, ""), ("vb_qd", "Số quyết định", "chu", 2, ""), ("ngay_tiep", "Ngày thực hiện trở lại", "ngay", 2, "khi tạm dừng"), ("ghi_chu", "Ghi chú", "dai", 6, "")]),
    "qt_ts": ("Tài sản, sản phẩm", [("hs_id", "Hồ sơ hình thành", "hs", 2, HS), ("ten", "Tên tài sản, sản phẩm", "chu", 4, ""), ("loai", "Loại", "chon", 2, LOAI_TS), ("so_luong", "Số lượng", "so", 1, ""), ("dvt", "Đơn vị tính", "chu", 1, ""), ("ky_hieu", "Ký hiệu, số máy", "chu", 2, ""), ("gia_tri", "Giá trị trước thuế (đồng)", "tien", 2, ""), ("nguon", "Nguồn hình thành", "chon", 2, NGUON),
        ("don_vi_ql", "Đơn vị quản lý, sử dụng", "goi_y", 2, PHONG), ("vi_tri", "Nơi đặt", "chu", 2, ""), ("ngay_bg", "Ngày bàn giao", "ngay", 2, ""), ("vb_bg", "Biên bản bàn giao", "chu", 2, ""), ("tinh_trang", "Tình trạng", "chon", 2, TT_TS), ("vb_tt", "Biên bản tình trạng", "chu", 4, "khi hư hỏng, bị phá hủy, thanh lý"),
        ("ngay_tc", "P. TCKT xác định loại, nguồn, giá trị", "ngay", 3, ""), ("so_the", "Số thẻ tài sản hoặc cách theo dõi", "chu", 3, ""), ("ghi_chu", "Ghi chú", "dai", 6, "")]),
    "qt_ad": ("Áp dụng, sở hữu trí tuệ", [("hs_id", "Hồ sơ", "hs", 2, HS), ("ap_dung", "Áp dụng kết quả", "chon", 2, {"chua": "Chưa quyết định", "ke_hoach": "Có phương án, chưa áp dụng", "co": "Đang áp dụng", "khong": "Không áp dụng"}), ("bat_dau", "Áp dụng từ ngày", "ngay", 2, ""), ("don_vi", "Đơn vị áp dụng", "chu", 3, ""), ("pham_vi", "Phạm vi, thiết bị", "chu", 3, ""), ("vb_pa", "Phương án áp dụng", "chu", 6, "số, ngày; hạn theo dõi ở mục Mốc"),
        ("ket_qua", "Kết quả áp dụng", "dai", 4, ""), ("ngay_dg", "Ngày đánh giá", "ngay", 2, ""), ("ly_do", "Lý do không áp dụng", "dai", 3, ""), ("nhan_rong", "Khả năng nhân rộng, chuyển giao", "dai", 3, ""), ("shtt", "Đánh giá sở hữu trí tuệ", "chon", 3, SHTT), ("shtt_loai", "Hình thức", "chon", 3, {"qtg": "Quyền tác giả", "sc": "Sáng chế", "gphi": "Giải pháp hữu ích", "kd": "Kiểu dáng công nghiệp", "nh": "Nhãn hiệu", "bm": "Bí mật kinh doanh"}),
        ("so_don", "Số đơn", "chu", 2, ""), ("ngay_nop", "Ngày nộp đơn", "ngay", 2, ""), ("so_vb", "Số văn bằng, giấy chứng nhận", "chu", 2, ""), ("ngay_cap", "Ngày cấp", "ngay", 2, ""), ("ngay_het", "Ngày hết hiệu lực", "ngay", 2, ""), ("mbe", "Make by EVN", "chon", 2, {"": "Không hoặc chưa đăng ký", "de_nghi": "Đã đề nghị", "cong_nhan": "Đã được công nhận"}), ("vb_mbe", "Văn bản Make by EVN", "chu", 6, ""),
        ("ngay_cong_bo", "Ngày công bố kết quả", "ngay", 2, "bài báo, hội nghị, truyền thông"), ("noi_cong_bo", "Nơi công bố", "chu", 4, ""), ("ghi_chu", "Ghi chú", "dai", 6, "")]),
    "qt_kt": ("Đợt khen thưởng", [("ten", "Nội dung khen thưởng", "dai", 6, ""), ("nam", "Năm", "nam", 1, ""), ("loai", "Loại", "chon", 3, LOAI_KT), ("cap", "Cấp của nhiệm vụ, sáng kiến", "chon", 2, CAP3), ("hs_id", "Hồ sơ liên quan", "hs", 2, HS), ("nguon", "Nguồn chi", "chon", 2, {"kt_gc1": "Quỹ khen thưởng của EVNGENCO1", "quy": "Quỹ KHCN của EVNGENCO1", "kt_cty": "Quỹ khen thưởng của Công ty", "khac": "Nguồn khác"}),
        ("luong_cs", "Mức lương cơ sở (đồng)", "tien", 2, "để kiểm trần"), ("trong_kh", "Đã được duyệt kế hoạch", "chon", 2, CK), ("ngay_trinh", "Ngày trình", "ngay", 2, ""), ("vb_trinh", "Văn bản trình", "chu", 2, ""), ("ngay_qd", "Ngày quyết định", "ngay", 2, ""), ("vb_qd", "Số quyết định", "chu", 2, ""), ("ngay_chi", "Ngày chi", "ngay", 2, ""), ("ghi_chu", "Ghi chú", "dai", 6, "")]),
    "qt_kt_ng": ("Người được khen", [("ho_ten", "Họ và tên hoặc tập thể", "chu", 3, ""), ("phong", "Phòng, phân xưởng", "goi_y", 3, PHONG), ("thanh_tich", "Thành tích", "dai", 6, ""), ("muc", "Mức thưởng (đồng)", "tien", 2, ""), ("ghi_chu", "Ghi chú", "chu", 4, "")]),
    "qt_bc": ("Báo cáo, kiểm tra", [("loai", "Loại", "chon", 3, LOAI_BC), ("nam", "Năm", "nam", 1, ""), ("ky", "Quý hoặc tháng", "nguyen", 2, "báo cáo quý: 1 đến 4; họp: tháng"), ("ten", "Nội dung", "chu", 4, "bắt buộc với báo cáo khác"), ("han", "Hạn", "ngay", 2, "nhập với báo cáo khác"), ("ngay_gui", "Ngày gửi, ngày thực hiện", "ngay", 2, ""), ("van_ban", "Số văn bản, biên bản", "chu", 2, ""), ("noi_nhan", "Nơi nhận", "chu", 2, ""), ("ghi_chu", "Ghi chú, tồn tại phải khắc phục", "dai", 6, "")]),
})
D.BANG["dh_hop"][1].insert(2, ("hd_id", "Hội đồng", "nguyen0", 3, ""))
D.BANG["dh_hop"][1].insert(3, ("quy_dinh", "Quy định áp dụng", "chon", 3, {"": "Theo ngày lập Hội đồng", "418": "QĐ 418", "37": "Chuyển tiếp theo Quy chế 37"}))
D.BANG["dh_hop_hs"][1][-1:-1] = [("phieu_1", "Phiếu công nhận, tán thành", "dem", 2, "nghiệm thu: Xuất sắc"), ("phieu_2", "Phiếu tán thành, cần hoàn thiện", "dem", 2, "nghiệm thu: Đạt"), ("phieu_3", "Phiếu không tán thành", "dem", 2, "nghiệm thu: Không đạt")]
D.BAT_BUOC.update({"qt_kh": ["nam"], "qt_kh_dong": ["nam", "nhom", "ten", "tinh_trang", "phat_sinh"], "qt_hd": ["loai", "ten"], "qt_hd_tv": ["chuc_vu", "vai"], "qt_pb": ["nguoi"], "qt_dung": ["loai"], "qt_ts": ["ten", "loai", "tinh_trang"], "qt_ad": ["hs_id"], "qt_kt": ["ten", "nam", "loai"], "qt_kt_ng": ["ho_ten"], "qt_bc": ["loai", "nam"]})
D.LOAI_HOP["nt"] = "Nghiệm thu nhiệm vụ"
D.KHONG_HS |= {"qt_kh", "qt_kh_dong", "qt_hd", "qt_hd_tv", "qt_ts", "qt_ad", "qt_kt", "qt_kt_ng", "qt_bc"}
D.CHA.update({"qt_hd_tv": ("hd_id", "qt_hd"), "qt_kt_ng": ("kt_id", "qt_kt")})
D.CAN_SO |= {"qt_nt", "qt_pb", "qt_dung"}
D.DA_QUA.update({"qt_kh": "ngay_dh ngay_rs ngay_dk ngay_th ngay_trinh ngay_gui ngay_giao ngay_dm", "qt_kh_dong": "ngay_chap_thuan", "qt_nt": "ngay_tt ngay_gs ngay_tc ngay_lcnt ngay_kht ngay_nop_gc1 ngay_nop_ct", "qt_pb": "ngay_giao ngay_co", "qt_dung": "ngay_bao ngay_nt ngay_thu ngay_qd ngay_tiep", "qt_ts": "ngay_bg ngay_tc", "qt_ad": "ngay_dg ngay_nop ngay_cap ngay_cong_bo", "qt_kt": "ngay_trinh ngay_qd ngay_chi", "qt_bc": "ngay_gui"})

# Danh mục hồ sơ theo Phụ lục IV QĐ 418, thêm khi người dùng bấm
MUC_IV = {
    "nt": ("Nghiệm thu, Mục C Phụ lục IV", ["Văn bản đề nghị đánh giá, nghiệm thu", "Bản sao quyết định giao hoặc hợp đồng, hồ sơ đăng ký được duyệt, quyết định gia hạn", "Báo cáo tổng hợp, sản phẩm, số liệu", "Báo cáo tóm tắt", "Báo cáo tình hình sử dụng kinh phí, hồ sơ lựa chọn nhà thầu, hợp đồng, chứng từ", "Xác nhận công bố, đào tạo, tiếp nhận kết quả (nếu có)", "Báo cáo nghiệm thu cấp cơ sở (nếu có)",
            "Quyết định thành lập Hội đồng nghiệm thu", "Ý kiến phản biện", "Phiếu đánh giá nghiệm thu", "Biên bản nghiệm thu", "Văn bản báo cáo hoàn thiện sau nghiệm thu", "Báo cáo tổng hợp, sản phẩm đã hoàn thiện", "Quyết định công nhận kết quả"], 5),
    "qt": ("Quyết toán, Mục D Phụ lục IV", ["Văn bản đề nghị thanh toán, quyết toán", "Quyết định phê duyệt quyết toán (bước đề nghị thanh toán)", "Chứng từ, hóa đơn hợp lệ", "Thiết bị lưu trữ điện tử chứa toàn bộ báo cáo, sản phẩm, số liệu", "Biên bản giao nhận tài liệu, kết quả, sản phẩm", "Biên bản thanh lý hợp đồng (nếu ký hợp đồng)", "Chứng từ nộp thuế thu nhập cá nhân (trừ khấu trừ tại nguồn)"], 0),
}


def nang_cap(c):
    """Thêm cột còn thiếu vào bảng cũ; không đổi dữ liệu."""
    for b, k, kieu in THEM_COT:
        if k not in {r[1] for r in c.execute(f"PRAGMA table_info({b})")}:
            c.execute(f"ALTER TABLE {b} ADD COLUMN {k} {kieu}")


def _rows(c, q, *a):
    return [dict(r) for r in c.execute(q, a)]


def _hs(c, ds):
    """Gắn mã, tên hồ sơ vào các dòng có hs_id."""
    ten = {r["id"]: (r["ma"], r["ten"], r["da_xoa"]) for r in c.execute("SELECT id,ma,ten,da_xoa FROM ho_so")}
    for r in ds:
        r["ma"], r["ten_hs"], r["hs_xoa"] = ten.get(r["hs_id"], (None, None, 0))
    return ds


def _tg(s):
    """Tập tên người, so sánh có dấu, bỏ ghi chú đơn vị (G1)."""
    return {" ".join(re.sub(r"\(G\d\)", "", unicodedata.normalize("NFC", x)).split()).casefold() for x in re.split(r"[\n;,]", s or "") if x.strip()}


def _moc(ten, chu_tri, han, xong, cc, nay, di, ma="", ten_hs=""):
    x = doc_ngay(xong)
    return dict(ten=ten, chu_tri=chu_tri, han=_iso(han), ngay_xong=xong, can_cu=cc, tt=tinh_trang(han, x, nay), loai="lk", di=di, id=0, ma=ma, ten_hs=ten_hs)


# ------------------------------------------------------------ kế hoạch năm
BUOC_KH = [("ngay_dh", "Thông báo định hướng, đề nghị các phòng đăng ký", "P. KTAT", 10, 14, f"{DT}, Điều 14"), ("ngay_rs", "Rà soát việc không kịp trong năm để chuyển tiếp", "P. KTAT, P. KHVT, P. TCKT", 10, 14, f"{DT}, Điều 15"), ("ngay_dk", "Các phòng gửi phiếu BM-HD-KT-08-11", "Các phòng, phân xưởng", 10, 30, f"{DT}, Điều 14"),
           ("ngay_th", "Rà soát, tổng hợp nhu cầu", "P. KTAT, P. KHVT, P. TCKT", 11, 14, f"{DT}, Điều 14"), ("ngay_trinh", "Trình Phó Giám đốc", "P. KTAT", 11, 19, f"{DT}, Điều 14"), ("ngay_gui", "Gửi EVNGENCO1 kết quả năm và nhu cầu năm sau", "P. KTAT", 11, 29, f"{Q418}, điểm a khoản 2 Điều 5")]


def buoc_kh(k, le, nay):
    di = "#/so?m=kehoach"
    ra = []
    for cot, ten, ct, th, ng, cc in BUOC_KH:
        h = date(k["nam"] - 1, th, ng)
        m = _moc(f"{ten} (trước ngày {ng + 1}/{th})", ct, h, k[cot], cc, nay, di, "Kế hoạch", f"Kế hoạch năm {k['nam']}")
        m["nhac"] = (DT not in cc or h >= TU_DT) and h >= date(2026, 10, 13)
        ra.append(m)
    g = doc_ngay(k["ngay_giao"])
    if g:
        h = cong_lv(g, 5, le)
        ra.append({**_moc("Giao đầu mối, nguồn, tiến độ trong Công ty", "P. KTAT trình", h, k["ngay_dm"], f"{DT}, Điều 14", nay, di, "Kế hoạch", f"Kế hoạch năm {k['nam']}"), "nhac": h >= TU_DT})
    return ra


def kiem_kh(r, so, hd_ky, da_chi=False):
    """Lưu ý của một dòng kế hoạch. so: dòng dh của hồ sơ liên quan; hd_ky: đã ký hợp đồng; da_chi: đã có khoản chi."""
    cb = []
    if r["phat_sinh"] in ("bo_sung", "dot_xuat") and not (r["vb_chap_thuan"] and r["ngay_chap_thuan"]) and r["tinh_trang"] not in ("khong", "dung"):
        cb.append("Bổ sung, đột xuất chưa ghi văn bản chấp thuận: chưa ký hợp đồng, chưa chi (Dự thảo lần 06, Điều 15).")
    if (hd_ky or da_chi) and r["tinh_trang"] in ("de_xuat", "da_gui", "khong") and r["phat_sinh"] != "chuyen_tiep":
        cb.append(f"Hồ sơ liên quan đã {' và '.join(n for d, n in ((hd_ky, 'ký hợp đồng'), (da_chi, 'có khoản chi')) if d)} trong khi dòng kế hoạch chưa được giao (Dự thảo lần 06, Điều 15).")
    if r["nhom"] != "cds" and r["tinh_trang"] in ("de_xuat", "da_gui"):
        t = [n for k, n in (("can_thiet", "sự cần thiết"), ("san_pham", "sản phẩm, chỉ tiêu"), ("noi_ap_dung", "nơi áp dụng"), ("kinh_phi", "kinh phí"), ("thoi_gian", "thời gian"), ("trung_lap", "rà trùng lặp"), ("rui_ro", "rủi ro")) if r[k] in (None, "")]
        if t and r["nhom"][:2] in ("nv", "dv", "ho"):
            cb.append("Phiếu đăng ký còn thiếu: " + ", ".join(t) + ".")
    v = [r[f"von{i}"] for i in (1, 2, 3, 4)]
    kp = r["kinh_phi_giao"] if r["kinh_phi_giao"] is not None else r["kinh_phi"]
    if any(x is not None for x in v) and kp is not None and sum(x or 0 for x in v) > kp:
        cb.append(f"Vốn bốn quý cộng lại {_tien(sum(x or 0 for x in v))} đồng, lớn hơn kinh phí {_tien(kp)} đồng.")
    if so and r["kinh_phi_giao"] is not None and so["gia_tri_giao"] is not None and r["kinh_phi_giao"] != so["gia_tri_giao"] and r["phat_sinh"] == "trong":
        cb.append(f"Kinh phí được giao khác giá trị trong sổ {_tien(so['gia_tri_giao'])} đồng.")
    return cb


def ds_kh(c, le, nay):
    so = {r["ho_so_id"]: dict(r) for r in c.execute("SELECT * FROM dh")}
    hd = {r[0] for r in c.execute("SELECT ho_so_id FROM dh_hop_dong WHERE ngay_ky IS NOT NULL")}
    chi = {r[0] for r in c.execute("SELECT ho_so_id FROM dh_chi")}
    dong = _hs(c, _rows(c, "SELECT * FROM qt_kh_dong ORDER BY nam DESC,id"))
    tt = list(NHOM_KH)
    co = {(r["nam"], r["hs_id"] or r["ten"]) for r in dong}
    for r in dong:
        r["canh_bao"] = kiem_kh(r, so.get(r["hs_id"]), r["hs_id"] in hd, r["hs_id"] in chi)
        if r["tinh_trang"] in ("giao", "chuyen") and r["nam"] < nay.year + (nay.month >= 10) and (r["nam"] + 1, r["hs_id"] or r["ten"]) not in co and (r["dat"] or 0) < 100:
            r["canh_bao"].append(f"Chưa ghi hoàn thành và chưa có dòng chuyển tiếp trong kế hoạch năm {r['nam'] + 1}.")
            r["can_chuyen"] = 1
    dong.sort(key=lambda r: (-r["nam"], tt.index(r["nhom"]), r["id"]))
    kh = _rows(c, "SELECT * FROM qt_kh ORDER BY nam DESC")
    for k in kh:
        k["moc"] = buoc_kh(k, le, nay)
    con = {r["hs_id"] for r in dong if r["nam"] == nay.year}
    ngoai = [r for r in _rows(c, "SELECT h.id,h.ma,h.ten,d.trang_thai FROM dh d JOIN ho_so h ON h.id=d.ho_so_id WHERE h.da_xoa=0 AND d.trang_thai IN ('chuan_bi','thuc_hien')") if r["id"] not in con]
    return dict(nam=kh, dong=dong, ngoai=ngoai)


# ------------------------------------------------------------ Hội đồng
def kiem_hd(h, tv, nay):
    """Đối chiếu thành phần với QĐ 418. Trả [(điều kiện, dat/khong/thieu, ghi chú, căn cứ)]."""
    co = [t for t in tv if not t["ngay_thoi"] or t["ngay_thoi"] > nay.isoformat()]
    v = lambda *k: [t for t in co if t["vai"] in k]
    ra = []

    def th(ten, dk, gc, cc):
        ra.append(dict(ten=ten, tt="dat" if dk else "thieu" if dk is None else "khong", ghi_chu=gc, can_cu=cc))
    if h["loai"] == "td":
        th("Ít nhất 03 thành viên", len(co) >= 3, f"hiện có {len(co)}", f"{DT}, khoản 2 Điều 6")
        th("Có thành viên tài chính - kế toán hoặc dự toán", any(t["tc"] or t["dt"] for t in co) or None, "" if any(t["tc"] or t["dt"] for t in co) else "chưa đánh dấu thành viên nào", f"{DT}, khoản 2 Điều 6")
        return ra
    if h["loai"] != "hd":
        return ra
    ct, pct = v("ct"), v("pct")
    th("Có 01 Chủ tịch là Phó Giám đốc phụ trách KHCN", len(ct) == 1 and "phó giám đốc" in (ct[0]["chuc_vu"] or "").lower(), "" if len(ct) == 1 else f"đang ghi {len(ct)} Chủ tịch", f"{Q418}, khoản 1 Điều 8")
    th("Phó Chủ tịch là cán bộ quản lý của bộ phận quản lý KHCN (P. KTAT)", bool(pct) and all(t["phong"] == "P. KTAT" for t in pct), "; ".join(f"đang là {t['chuc_vu']}" for t in pct if t["phong"] != "P. KTAT") or ("" if pct else "chưa có"), f"{Q418}, khoản 1 Điều 9")
    khac = [t for t in co if t["vai"] not in ("ct", "pct")]
    th("Ngoài Chủ tịch, Phó Chủ tịch có ít nhất 05 thành viên", len(khac) >= 5, f"hiện có {len(khac)}", f"{Q418}, Điều 10")
    th("Có thành viên chuyên môn tài chính - kế toán", any(t["tc"] for t in co) or None, "" if any(t["tc"] for t in co) else "chưa đánh dấu thành viên nào", f"{Q418}, Điều 10")
    if h["xet_nv"]:
        th("Có thành viên chuyên môn dự toán khi xét duyệt nhiệm vụ", any(t["dt"] for t in co) or None, "" if any(t["dt"] for t in co) else "chưa đánh dấu thành viên nào", f"{Q418}, Điều 10")
    if h["xet_sk"]:
        th("Có đại diện Công đoàn khi xét sáng kiến", any(t["cd"] for t in co) or None, "" if any(t["cd"] for t in co) else "chưa đánh dấu thành viên nào", f"{Q418}, Điều 10")
    tk = v("tk")
    th("Thư ký thuộc P. KTAT", bool(tk) and all(t["phong"] == "P. KTAT" for t in tk), "" if tk else "chưa có", f"{Q418}, Điều 11")
    kn = [t for t in co if t["kn"] == "khong"]
    chua = [t for t in co if t["kn"] != "co" and t["kn"] != "khong"]
    th("Thành viên có từ 05 năm kinh nghiệm", False if kn else None if chua else True, f"không đủ: {len(kn)}" if kn else f"chưa xác nhận {len(chua)} thành viên" if chua else "", f"{Q418}, Điều 10")
    trong = [t for t in co if not (t["ho_ten"] or "").strip()]
    if trong:
        th("Đã xác định người theo từng chức danh", None, f"còn {len(trong)} chức danh chưa ghi tên", "")
    return ra


def ds_hd(c, nay):
    ra = _rows(c, "SELECT * FROM qt_hd ORDER BY (ngay_het IS NOT NULL),ngay_lap DESC,id DESC")
    for h in ra:
        h["tv"] = _rows(c, "SELECT * FROM qt_hd_tv WHERE hd_id=? ORDER BY id", h["id"])
        h["het"] = bool(h["ngay_het"] and h["ngay_het"] <= nay.isoformat())
        h["kiem"] = [] if h["het"] else kiem_hd(h, h["tv"], nay)
    return ra


def xep_loai(xs, dat, kd, m37=False):
    """QĐ 418, khoản 3 Điều 25: Xuất sắc từ 2/3; Quy chế 37, Điều 30: từ 3/4."""
    n = xs + dat + kd
    return None if not n else "xs" if (4 * xs >= 3 * n if m37 else 3 * xs >= 2 * n) and not kd else "kd" if 3 * kd > n else "dat"


def kiem_hop(c, h):
    """Bổ sung điều kiện họp, biểu quyết vào một đợt họp của D.ds_hop."""
    hd = c.execute("SELECT * FROM qt_hd WHERE id=?", (h["hd_id"],)).fetchone() if h.get("hd_id") else None
    h["hd_ten"] = f"{hd['ten']}, {hd['van_ban'] or 'chưa ghi số quyết định'}" if hd else None
    m37 = h.get("quy_dinh") == "37" or not h.get("quy_dinh") and bool(hd and hd["ngay_lap"] and hd["ngay_lap"] < "2026-10-13")
    h["m37"], h["tu_suy"] = m37, m37 and not h.get("quy_dinh")
    cc = lambda k, n: f"Quy chế 37, khoản {n[0]} Điều {n[1]}" if m37 and n else f"{Q418}, {k}"
    h["kiem"], h["du"], bq, mat = [], [], [], []
    if hd:
        du = {r["tv_id"]: dict(r) for r in c.execute("SELECT * FROM qt_du WHERE hop_id=?", (h["id"],))}
        for t in _rows(c, "SELECT * FROM qt_hd_tv WHERE hd_id=? AND (ngay_thoi IS NULL OR ngay_thoi>?) ORDER BY id", hd["id"], h["ngay_hop"]):
            x = du.get(t["id"], {})
            h["du"].append({**{k: t[k] for k in ("id", "ho_ten", "chuc_vu", "phong", "vai", "tc", "dt", "cd")}, "tt": x.get("tt") or "", "kbp": x.get("kbp") or 0})
        bq = [t for t in h["du"] if not t["kbp"]]
        mat = [t for t in bq if t["tt"] == "du" or t["tt"] == "uy_quyen" and t["vai"] != "pb"]        # phản biện không được ủy quyền
        th = lambda ten, tt, gc, can: h["kiem"].append(dict(ten=ten, tt=tt, ghi_chu=gc, can_cu=can))
        if du:
            du23 = 3 * len(mat) >= 2 * len(bq)
            th("Đủ 2/3 thành viên có quyền biểu quyết dự họp", "dat" if du23 else "khong" if len(bq) < len(h["du"]) else "luu_y", f"{len(mat)}/{len(bq)}, cần ít nhất {-(-2 * len(bq) // 3)}" + ("" if du23 or len(bq) < len(h["du"]) else f" nếu cả {len(bq)} thành viên đều được bỏ phiếu: chưa đủ. Thành viên không bỏ phiếu thì đánh dấu ở danh sách dự họp để tính lại"), cc("khoản 3 Điều 7", (3, 12)))
            if not m37:
                th("Có thành viên tài chính - kế toán dự họp", "dat" if any(t["tc"] for t in mat) else "luu_y", "" if any(t["tc"] for t in mat) else "chưa có người đánh dấu tài chính - kế toán dự họp", f"{Q418}, Điều 10")
            if m37 and any(t["tt"] == "uy_quyen" for t in mat):
                th("Có thành viên dự họp theo ủy quyền", "luu_y", "đang tính là có mặt; đối chiếu Quy chế 37 trước khi dùng kết quả", "")
            if h["loai"] in ("nv", "nt"):
                pb = [t for t in h["du"] if t["vai"] == "pb"]
                vang = [t["ho_ten"] or t["chuc_vu"] for t in pb if t["tt"] != "du"]
                th("Đủ thành viên phản biện dự họp, không ủy quyền", "thieu" if not pb else "khong" if vang else "dat", "chưa ghi thành viên có vai trò phản biện" if not pb else "chưa dự: " + ", ".join(vang) if vang else "", cc("khoản 3 Điều 7", (3, 12)))
            if h["loai"] in ("yt", "cn"):
                th("Có đại diện Công đoàn dự họp", "dat" if any(t["cd"] for t in mat) else "luu_y", "", cc("Điều 10", (2, 15)))
        else:
            th("Danh sách thành viên dự họp", "thieu", "chưa ghi", "")
        if hd["ngay_het"] and hd["ngay_het"] <= h["ngay_hop"]:
            th("Quyết định thành lập Hội đồng còn hiệu lực", "khong", f"thôi hiệu lực từ {_vn(hd['ngay_het'])}", "")
    tg = {r["id"]: _tg(r["tac_gia"]) | _tg(r["chu_nhiem"]) | (_tg(r["tham_gia"]) if r["loai"] == "NV" else set()) for r in c.execute("SELECT h.id,h.loai,h.tac_gia,h.tham_gia,d.chu_nhiem FROM ho_so h LEFT JOIN dh d ON d.ho_so_id=h.id JOIN dh_hop_hs s ON s.ho_so_id=h.id WHERE s.hop_id=?", (h["id"],))}
    for s in h["hs"]:
        s["bp"], s["luu_y"] = None, []
        ten = lambda t: next(iter(_tg(t["ho_ten"])), None)
        xd = [t for t in mat if ten(t) in tg[s["ho_so_id"]]]
        for t in xd:
            s["luu_y"].append(f"{t['ho_ten']} là thành viên Hội đồng dự họp, trùng tên tác giả, chủ nhiệm hoặc người thực hiện. Đúng là một người thì không tham gia Hội đồng xét hồ sơ này ({cc('Điều 10', (5, 15))}).")
        p = [s["phieu_1"], s["phieu_2"], s["phieu_3"]]
        if any(x is not None for x in p):
            a, b, k = (x or 0 for x in p)
            n, toi_da = a + b + k, len(mat) - len(xd)
            if mat and n > toi_da:
                s["luu_y"].append(f"Tổng {n} phiếu, nhiều hơn {toi_da} người dự họp được bỏ phiếu với hồ sơ này.")
            elif mat and n < toi_da:
                s["luu_y"].append(f"Tổng {n} phiếu, ít hơn {toi_da} người dự họp được bỏ phiếu: nhập thiếu hoặc có người không bỏ phiếu.")
            pt = lambda x: f"{x}/{n} phiếu ({x / n * 100:.1f}%)".replace(".", ",") if n else "0 phiếu"
            if h["loai"] == "nt":
                x = xep_loai(a, b, k, m37)
                s["bp"] = f"Xuất sắc {a}, Đạt {b}, Không đạt {k}: tính ra {XL[x]}" if x else "Chưa có phiếu"
                s["bp_tt"] = {"xs": "dat", "dat": "dat", "kd": "khong"}.get(x, "thieu")
                if m37 and k and 4 * a >= 3 * n:
                    s["bp_tt"] = "luu_y"
                    s["luu_y"].append("Từ 3/4 phiếu Xuất sắc nhưng có phiếu Không đạt: đối chiếu khoản 4 Điều 30 Quy chế 37 trước khi ghi xếp loại.")
            else:
                m = max(n, toi_da) if mat else n
                r1, r2 = 3 * a >= 2 * m and m > 0, 3 * (a + b) >= 2 * m and m > 0
                can = cc("khoản 5 Điều 7", (4, 39))
                if m37 and h["loai"] == "nv":
                    m = len(bq) or n
                    r1, r2, can = 3 * a > 2 * m, 3 * (a + b) > 2 * m, "Quy chế 37, khoản 5 Điều 12"
                elif m37 and bq and 3 * (a + b) <= 2 * len(bq):
                    s["luu_y"].append(f"{a + b} phiếu tán thành trên {len(bq)} thành viên Hội đồng, chưa trên 2/3 nếu áp dụng khoản 5 Điều 12 Quy chế 37; khoản 4 Điều 39 tính trên người dự họp.")
                s["bp"] = f"Tán thành {pt(a)}" + (f"; tính cả phiếu cần hoàn thiện {pt(a + b)}" if b else "") + (f"; không tán thành {k}" if k else "")
                s["bp_tt"] = "dat" if r1 else "luu_y" if r2 else "khong"
                du_hop = sum(t["tt"] in ("du", "uy_quyen") for t in h["du"])
                if r1 and m37 and h["loai"] != "nv" and bq and 3 * a <= 2 * len(bq):
                    s["bp_tt"] = "luu_y"        # hai điều của Quy chế 37 cho kết quả khác nhau
                elif r1 and not m37 and 3 * a < 2 * du_hop:
                    s["bp_tt"] = "luu_y"
                    s["luu_y"].append(f"{a} phiếu tán thành trên {du_hop} thành viên dự họp, kể cả người không bỏ phiếu: chưa đủ 2/3 nếu tính theo nguyên văn khoản 5 Điều 7 {Q418}.")
                if not r1:
                    s["luu_y"].append("Chỉ đủ tỷ lệ tán thành khi tính cả phiếu cần hoàn thiện: nhận đủ hồ sơ hoàn thiện trước khi trình quyết định." if r2 else f"Chưa đủ tỷ lệ tán thành ({can}).")
        if mat and any(x is not None for x in p) and n > toi_da and s["bp_tt"] == "dat":
            s["bp_tt"] = "luu_y"        # phiếu thừa, chưa đối chiếu xong
        chua = [k["ten"] for k in h["kiem"] if k["tt"] in ("khong", "luu_y") and k["ten"].startswith("Đủ ")]
        if chua and s.get("bp_tt") == "dat":
            s["bp_tt"] = "luu_y"
            s["luu_y"].append("Tỷ lệ phiếu đủ nhưng điều kiện họp chưa đạt hoặc chưa rõ: " + "; ".join(chua) + ".")
    return h


# ------------------------------------------------------------ nghiệm thu, dừng, áp dụng trong từng hồ sơ
def bi_han_che(c):
    """Chủ nhiệm không được giao làm chủ nhiệm 01 năm (QĐ 418, khoản 1 Điều 50): {tên: (đến ngày, mã hồ sơ)}."""
    ra = {}
    for r in c.execute("""SELECT d.chu_nhiem,h.ma,x.ng FROM (SELECT ho_so_id,ngay_kht ng FROM qt_nt WHERE xep_loai='kd' AND ngay_kht IS NOT NULL UNION ALL SELECT ho_so_id,ngay_qd FROM qt_dung WHERE loai='dung' AND truong_hop IN ('c','d','e','f') AND ngay_qd IS NOT NULL) x
            JOIN dh d ON d.ho_so_id=x.ho_so_id JOIN ho_so h ON h.id=x.ho_so_id WHERE d.quy_dinh='418' AND h.da_xoa=0"""):
        for t in _tg(r["chu_nhiem"]):
            den = cong_thang(doc_ngay(r["ng"]), 12)
            if t not in ra or ra[t][0] < den:
                ra[t] = (den, r["ma"], doc_ngay(r["ng"]))
    return ra


def dieu_kien_nt(dh, ct):
    """Phiếu kiểm tra điều kiện trước khi họp nghiệm thu."""
    nt = ct["qt_nt"][0] if ct["qt_nt"] else {}
    co = list({next(iter(_tg(p["nguoi"])), ""): p for p in sorted(ct["qt_pb"], key=lambda p: p["ung_dung"] or 0) if p["ngay_co"]}.values())
    ten, ds, n = MUC_IV["nt"]
    tep = {x["ten"]: x["trang_thai"] for x in ct["dh_tep"] if x["nhom"] == ten}
    th = [t for t in ds[:n] if tep.get(t) not in ("co", "bo")]
    ra = [dict(ten=f"Hồ sơ đề nghị nghiệm thu đủ {n} nhóm tài liệu", tt="dat" if tep and not th else "thieu", ghi_chu="" if tep and not th else ("chưa có: " + "; ".join(th)) if tep else "bấm “Thêm danh mục nghiệm thu” để kiểm từng tài liệu", can_cu=f"{Q418}, khoản 1 Điều 23"),
          dict(ten="Ít nhất 02 ý kiến phản biện độc lập", tt="dat" if len(co) >= 2 else "thieu", ghi_chu=f"đã nhận {len(co)}", can_cu=f"{Q418}, khoản 1 Điều 12"),
          dict(ten="Có ít nhất 01 phản biện của đơn vị ứng dụng", tt="dat" if any(p["ung_dung"] for p in co) else "thieu", ghi_chu="", can_cu=f"{Q418}, khoản 3 Điều 12")]
    for k, t, cc in (("ngay_tt", "Báo cáo thẩm tra của thư ký, thường trực Hội đồng", f"{Q418}, khoản 3 Điều 23"), ("ngay_gs", "Báo cáo giám sát của đơn vị dự kiến áp dụng", f"{Q418}, khoản 2 Điều 23"), ("ngay_tc", "P. TCKT xác nhận tạm ứng, chi phí", f"{DT}, Điều 19"), ("ngay_lcnt", "Phòng chủ trì LCNT xác nhận hợp đồng", f"{DT}, Điều 19")):
        if k == "ngay_lcnt" and not ct["dh_hop_dong"] and not nt.get(k):
            continue
        ra.append(dict(ten=t, tt="dat" if nt.get(k) else "thieu", ghi_chu=_vn(nt[k]) if nt.get(k) else "", can_cu=cc))
    return ra


def them_ct(c, dh, ct, nay):
    """Móc vào D._day_du: thêm bảng con và cảnh báo của một hồ sơ trong sổ."""
    i = dh["ho_so_id"]
    for b in ("qt_nt", "qt_pb", "qt_dung"):
        ct[b] = _rows(c, f"SELECT * FROM {b} WHERE ho_so_id=? ORDER BY id", i)
    ct["qt_ts"], ct["qt_ad"] = _hs(c, _rows(c, "SELECT * FROM qt_ts WHERE hs_id=? ORDER BY id", i)), _hs(c, _rows(c, "SELECT * FROM qt_ad WHERE hs_id=?", i))
    ct["ke_hoach"] = _rows(c, "SELECT id,nam,nhom,ten,tinh_trang,kinh_phi_giao FROM qt_kh_dong WHERE hs_id=? ORDER BY nam DESC", i)
    cb, m418, nv = ct["canh_bao"], dh["quy_dinh"] == "418", dh["cap"] in ("gc1", "cty")
    ng = {m["ma"]: m["ngay_xong"] for m in ct["dh_moc"] if m["ma"] and m["ngay_xong"]}
    nt = ct["qt_nt"][0] if ct["qt_nt"] else {}
    ct["dk_nt"] = dieu_kien_nt(dh, ct) if nv and m418 else []
    if ng.get("hop_nt") and nv and m418:
        som = [p for p in ct["qt_pb"] if p["ngay_co"] and p["ngay_co"] <= ng["hop_nt"]]
        if len(som) < 2 or not any(p["ung_dung"] for p in som):
            cb.append(f"Đã họp nghiệm thu nhưng sổ chưa ghi đủ 02 phản biện độc lập trước ngày họp, trong đó 01 của đơn vị ứng dụng ({Q418}, Điều 12).")
    if nt.get("xep_loai") == "kd":
        if not nt["nguyen_nhan"]:
            cb.append("Nghiệm thu Không đạt nhưng chưa ghi nguyên nhân chủ quan hay khách quan; nguyên nhân do Hội đồng xác định" + (f" ({Q418}, khoản 3 Điều 43)." if m418 else "."))
        elif nt["nguyen_nhan"] == "cq" and ct["da_cap"]:
            cb.append(f"Không đạt do chủ quan: thu hồi toàn bộ kinh phí đã tạm ứng {_tien(ct['da_cap'])} đồng" + (f" ({Q418}, khoản 3 Điều 43)." if m418 else "; đối chiếu Quy chế 37."))
        elif nt["nguyen_nhan"] == "kq" and m418:
            cb.append(f"Không đạt do khách quan: Hội đồng xem xét khối lượng đã làm, chứng từ hợp lệ và mức miễn, giảm thu hồi hoặc thanh toán bổ sung ({Q418}, khoản 3 Điều 43).")
        if any(k in ng for k in ("cong_nhan",)):
            cb.append("Hội đồng xếp loại Không đạt nhưng mốc công nhận kết quả đã ghi hoàn thành.")
    if dh["trang_thai"] == "xong" and nv:
        t = [n for k, n in (("hop_nt", "nghiệm thu"), ("duyet_qt", "phê duyệt quyết toán")) if k not in ng]
        if t:
            cb.append(f"Trạng thái Hoàn thành nhưng chưa ghi ngày {' và '.join(t)}" + (f" ({Q418}, điểm d khoản 2 Điều 43)." if m418 else "."))
        t = [x["goi"] for x in ct["dh_hop_dong"] if x["ngay_ky"] and not x["ngay_thanh_ly"]]
        if t:
            cb.append("Trạng thái Hoàn thành nhưng chưa ghi ngày thanh lý: " + ", ".join(t) + ".")
        n = sum(x["trang_thai"] in ("chua", "thieu") for x in ct["dh_tep"])
        if n:
            cb.append(f"Trạng thái Hoàn thành nhưng danh mục hồ sơ còn {n} tài liệu chưa có.")
    chi_sau = lambda d: [x for x in ct["dh_chi"] if x["loai"] != "hoan" and x["ngay"] > d]
    dang = [x for x in ct["qt_dung"] if not x["ngay_tiep"]]
    if dh["trang_thai"] in ("tam_dung", "dung") and not dang:
        cb.append("Hồ sơ đang ở trạng thái dừng hoặc tạm dừng nhưng chưa có dòng xử lý ở mục Dừng, tạm dừng.")
    for x in dang:
        ten = "Dừng" if x["loai"] == "dung" else "Tạm dừng"
        if x["ngay_ngung"] and chi_sau(x["ngay_ngung"]):
            cb.append(f"Có khoản chi sau ngày ngừng chi {_vn(x['ngay_ngung'])}.")
        if not x["ngay_qd"]:
            cb.append(f"{ten}: chưa có quyết định của người có thẩm quyền" + (f" ({Q418}, Điều 22)." if m418 else "."))
        elif x["loai"] == "dung" and dh["trang_thai"] not in ("dung", "quyet_toan", "xong"):
            cb.append("Đã có quyết định dừng nhưng trạng thái hồ sơ chưa đổi.")
        if x["loai"] == "dung" and m418:
            if not x["truong_hop"]:
                cb.append("Dừng: chưa chọn trường hợp a) đến f) nên chưa xác định được cách xử lý kinh phí.")
            elif x["truong_hop"] in "ab":
                if x["ngay_qd"] and not x["ngay_nt"]:
                    cb.append(f"Dừng theo điểm {x['truong_hop']}: Hội đồng phải nghiệm thu phần đã hoàn thành trước khi quyết định ({Q418}, khoản 2 Điều 22).")
                if x["hop_le"] is not None and ct["da_cap"] is not None and x["hop_le"] != ct["da_cap"]:
                    d = ct["da_cap"] - x["hop_le"]
                    if d > (x["thu_hoi"] or 0):
                        cb.append(f"Dừng theo điểm {x['truong_hop']}: phần đã cấp chưa sử dụng còn phải thu hồi {_tien(d - (x['thu_hoi'] or 0))} đồng ({Q418}, khoản 4 Điều 43).")
                    elif d < 0:
                        cb.append(f"Chi phí hợp lệ lớn hơn số đã cấp {_tien(-d)} đồng: xem xét thanh toán bổ sung ({Q418}, khoản 4 Điều 43).")
            elif ct["da_cap"] and x["thu_hoi"] is None:
                cb.append(f"Dừng theo điểm {x['truong_hop']}: Hội đồng xác định nguyên nhân; chủ quan thì thu hồi toàn bộ {_tien(ct['da_cap'])} đồng đã tạm ứng ({Q418}, khoản 3, 5 Điều 43).")
    if nv and dh["trang_thai"] == "xet_duyet":
        hc = bi_han_che(c)
        for t in _tg(dh["chu_nhiem"]):
            if t in hc and hc[t][0] > nay and hc[t][1] != dh["ma"]:
                cb.append(f"Chủ nhiệm đang trong thời gian không được giao làm chủ nhiệm đến {_vn(hc[t][0])}, theo hồ sơ {hc[t][1]} ({Q418}, khoản 1 Điều 50).")
    if nv and ng.get("cong_nhan") and not ct["qt_ts"]:
        cb.append("Đã công nhận kết quả nhưng chưa lập danh mục tài sản, sản phẩm (Dự thảo lần 06, Điều 32).")
    for r in ct["qt_ts"]:
        r["canh_bao"] = kiem_ts(r)
    for r in ct["qt_ad"]:
        r["canh_bao"] = kiem_ad(r, nay)
        cb += r["canh_bao"]


def kiem_ts(r):
    cb = []
    if r["tinh_trang"] not in ("chua", "chua_ro", "pha_huy") and not (r["ngay_bg"] and r["vb_bg"]):
        cb.append("Chưa ghi đủ ngày và biên bản bàn giao.")
    if r["tinh_trang"] in ("hong", "pha_huy", "thanh_ly") and not r["vb_tt"]:
        cb.append("Chưa có biên bản tình trạng.")
    if r["tinh_trang"] in ("dung", "kho") and not r["don_vi_ql"]:
        cb.append("Chưa có đơn vị quản lý.")
    if r["loai"] in ("thiet_bi", "phan_mem", "mau", "vat_tu") and not r["ngay_tc"]:
        cb.append("P. TCKT chưa xác định loại, nguồn, giá trị.")
    return cb


def kiem_ad(r, nay):
    cb = []
    if r["ap_dung"] == "khong" and not r["ly_do"]:
        cb.append("Không áp dụng kết quả nhưng chưa ghi lý do (Dự thảo lần 06, Điều 25).")
    if r["ap_dung"] == "co" and not r["bat_dau"]:
        cb.append("Đang áp dụng nhưng chưa ghi ngày bắt đầu.")
    if r["ngay_cong_bo"] and r["shtt"] in (None, "", "chua"):
        cb.append("Đã công bố khi chưa đánh giá khả năng bảo hộ sở hữu trí tuệ (Dự thảo lần 06, Điều 25).")
    if r["shtt"] == "da_cap" and not r["so_vb"]:
        cb.append("Đã được cấp văn bằng nhưng chưa ghi số.")
    h = doc_ngay(r["ngay_het"])
    if h and h <= nay + timedelta(days=180):
        cb.append(f"Văn bằng bảo hộ {'đã hết' if h < nay else 'sắp hết'} hiệu lực ngày {_vn(h)}.")
    return cb


# ------------------------------------------------------------ khen thưởng
def ds_kt(c):
    ra = _hs(c, _rows(c, "SELECT * FROM qt_kt ORDER BY nam DESC,id DESC"))
    lan = {}
    for r in ra:
        if r["hs_id"] and r["loai"] != "chung":
            lan[r["hs_id"], r["loai"]] = lan.get((r["hs_id"], r["loai"]), 0) + 1
    xl = {r[0]: r[1] for r in c.execute("SELECT ho_so_id,xep_loai FROM qt_nt")}
    cap_evn = {r[0] for r in c.execute("SELECT ho_so_id FROM xet WHERE cap='evn' AND ket_qua='cong_nhan'")}
    for r in ra:
        r["ng"] = _rows(c, "SELECT * FROM qt_kt_ng WHERE kt_id=? ORDER BY id", r["id"])
        r["tong"] = sum(x["muc"] or 0 for x in r["ng"])
        r["tt"] = "da_chi" if r["ngay_chi"] else "da_qd" if r["ngay_qd"] else "da_trinh" if r["ngay_trinh"] else "chua"
        cb = []
        if r["loai"] != "chung":
            n = TRAN_KT[r["loai"]].get(r["cap"])
            if not r["cap"] or not r["luong_cs"]:
                cb.append("Nhập cấp và mức lương cơ sở để kiểm trần thưởng.")
            elif r["tong"] > n * r["luong_cs"]:
                cb.append(f"Tổng thưởng {_tien(r['tong'])} đồng vượt trần {n} lần mức lương cơ sở, {_tien(n * r['luong_cs'])} đồng ({Q418}, khoản 2 Điều 49).")
            if not r["hs_id"]:
                cb.append("Chưa nối với nhiệm vụ, sáng kiến được thưởng.")
            elif lan[r["hs_id"], r["loai"]] > 1:
                cb.append(f"Hồ sơ này đã có đợt thưởng cùng loại; mỗi nhiệm vụ, sáng kiến, sản phẩm chỉ được thưởng một lần ({Q418}, điểm d khoản 2 Điều 49).")
            if r["loai"] == "nv_xs" and r["hs_id"] and xl.get(r["hs_id"]) != "xs":
                cb.append("Sổ chưa ghi Hội đồng xếp loại Xuất sắc cho nhiệm vụ này; nhiệm vụ loại Đạt không thuộc diện thưởng tại Điều 49.")
            if r["loai"] == "sk_nv" and r["cap"] == "evn" and r["hs_id"] and r["hs_id"] not in cap_evn:
                cb.append("Hồ sơ chưa ghi được công nhận cấp EVN.")
            if r["trong_kh"] != "co" and r["ngay_trinh"]:
                cb.append(f"Chỉ thưởng sau khi được duyệt kế hoạch ({Q418}, điểm d khoản 2 Điều 49).")
            dung = {"nv_xs": ("kt_gc1",), "sk_nv": ("quy",), "mbe": ("quy", "kt_gc1")}[r["loai"]]
            if r["nguon"] and r["nguon"] not in dung:
                cb.append("Nguồn chi khác quy định: " + {"nv_xs": "nhiệm vụ chi từ quỹ khen thưởng của EVNGENCO1", "sk_nv": "sáng kiến chi từ Quỹ KHCN của EVNGENCO1", "mbe": "Make by EVN chi từ Quỹ KHCN nếu xây dựng từ sáng kiến, từ quỹ khen thưởng của EVNGENCO1 nếu xây dựng từ nhiệm vụ"}[r["loai"]] + f" ({Q418}, khoản 3 Điều 49).")
        t = [x["ho_ten"].casefold() for x in r["ng"]]
        if len(t) != len(set(t)):
            cb.append("Có người bị ghi hai lần trong đợt này.")
        if r["ngay_chi"] and not r["ngay_qd"]:
            cb.append("Đã chi nhưng chưa ghi quyết định khen thưởng.")
        r["canh_bao"] = cb
    return ra


# ------------------------------------------------------------ báo cáo
def ds_bc(c, nay):
    co = {}
    for r in _rows(c, "SELECT * FROM qt_bc ORDER BY id"):
        co.setdefault((r["loai"], r["nam"], r["ky"]), []).append(r)
    ra = []

    def th(loai, nam, ky, ten, han, cc):
        g = co.pop((loai, nam, ky), [])
        r = g[-1] if g else dict(id=None, loai=loai, nam=nam, ky=ky, ten=None, ngay_gui=None, van_ban=None, noi_nhan=None, ghi_chu=None, sua_luc=None, han=None)
        han = doc_ngay(r["han"]) or han
        for x in g[:-1]:
            ra.append({**x, "nhan": ten, "han_tinh": _iso(han), "can_cu": cc, "tt": tinh_trang(han, doc_ngay(x["ngay_gui"]), nay), "nhac": False})
        ra.append({**r, "nhan": ten + (f": {r['ten']}" if r["ten"] else ""), "han_tinh": _iso(han), "can_cu": cc, "tt": tinh_trang(han, doc_ngay(r["ngay_gui"]), nay), "nhac": han >= TU_DT and loai != "hop"})
    q = (nay.month - 1) // 3 + 1
    for y, k in ((nay.year, q), (nay.year - (q == 1), (q - 2) % 4 + 1)):
        th("quy", y, k, f"Báo cáo quý {k}/{y} (trước ngày 25)", date(y, k * 3, 24), f"{DT}, Điều 34")
    for y in {nay.year, nay.year - (nay.month == 1)}:
        th("nam", y, None, f"{LOAI_BC['nam']} {y}", date(y, 12, 31), f"{DT}, Điều 34")
        th("kt", y, None, f"{LOAI_BC['kt']} năm {y}, ít nhất một lần", date(y, 12, 31), f"{DT}, Điều 34")
    th("hop", nay.year, nay.month, f"Họp rà soát tháng {nay.month}/{nay.year}", cong_thang(date(nay.year, nay.month, 1), 1) - timedelta(days=1), f"{DT}, Điều 34")
    for (loai, nam, ky), g in co.items():
        for r in g:
            h = doc_ngay(r["han"])
            ra.append({**r, "nhan": r["ten"] if loai == "khac" else f"{LOAI_BC[loai]}{f' {ky}' if ky else ''}/{nam}" + (f": {r['ten']}" if r["ten"] else ""), "han_tinh": r["han"], "can_cu": "Hạn nhập tay" if h else "", "tt": tinh_trang(h, doc_ngay(r["ngay_gui"]), nay), "nhac": bool(h)})
    return sorted(ra, key=lambda r: (r["han_tinh"] or r["ngay_gui"] or "", r["id"] or 0), reverse=True)


def so_lieu(c, nam):
    """Số liệu theo quý phục vụ báo cáo, chỉ đếm dòng có ngày trong năm."""
    ra = []

    def dem(ten, q, *a, dv=""):
        o, kn = [0, 0, 0, 0], 0
        for d, n in c.execute(q, a):
            kn += not d and bool(n)
            if d and d[:4] == str(nam):
                o[(int(d[5:7]) - 1) // 3] += n or 0
        ra.append(dict(ten=ten, quy=o, tong=sum(o), dv=dv, thieu=kn))
    X = "SELECT x.ngay,1 FROM xet x JOIN ho_so h ON h.id=x.ho_so_id WHERE h.da_xoa=0 AND h.loai{} AND x.cap=? AND x.ket_qua{}"
    dem("Ý tưởng sáng kiến được công nhận", X.format("<>'NH'", "='cong_nhan'"), "yt")
    dem("Ý tưởng ĐMST, CCHC được công nhận", X.format("<>'NH'", "='cong_nhan_dmst'"), "yt")
    dem("Ý tưởng không được công nhận", X.format("<>'NH'", " IN ('khong','khong_thuong')"), "yt")
    for k, t in (("cty", "Công ty"), ("gc1", "EVNGENCO1"), ("evn", "EVN")):
        dem(f"Sáng kiến được công nhận cấp {t}", X.format("='SK'", "='cong_nhan'"), k)
    M = "SELECT m.ngay_xong,1 FROM dh_moc m JOIN ho_so h ON h.id=m.ho_so_id WHERE h.da_xoa=0 AND m.ma=?"
    for ma, t in (("giao", "Nhiệm vụ được giao"), ("hop_nt", "Nhiệm vụ đã họp nghiệm thu"), ("cong_nhan", "Nhiệm vụ được công nhận kết quả"), ("duyet_qt", "Nhiệm vụ, dịch vụ được phê duyệt quyết toán")):
        dem(t, M, ma)
    T = " JOIN ho_so h ON h.id=t.ho_so_id WHERE h.da_xoa=0"
    dem("Hợp đồng đã ký, trước thuế", "SELECT t.ngay_ky,t.gia_tri FROM dh_hop_dong t" + T, dv="đồng")
    dem("Vốn đã về", "SELECT t.ngay_ve,t.so_cap FROM dh_cap_von t" + T, dv="đồng")
    dem("Đã chi nhiệm vụ, dịch vụ, trước thuế", "SELECT t.ngay,CASE t.loai WHEN 'hoan' THEN -t.so_tien ELSE t.so_tien END FROM dh_chi t" + T, dv="đồng")
    dem("Đã chi thưởng ý tưởng", "SELECT t.ngay_chi,COALESCE(t.muc_tg,0)+COALESCE(t.muc_ht,0) FROM dh_thuong t" + T, dv="đồng")
    dem("Đã chi thù lao sáng kiến", "SELECT t.ngay_chi,COALESCE(t.tien_tg,0)+COALESCE(t.tien_ad,0) FROM dh_thu_lao t" + T, dv="đồng")
    dem("Đã chi khen thưởng KHCNĐMST", "SELECT k.ngay_chi,n.muc FROM qt_kt k JOIN qt_kt_ng n ON n.kt_id=k.id", dv="đồng")
    return ra


# ------------------------------------------------------------ gộp cho giao diện, mốc
def them_moc(c, le, nay):
    ra = [m for k in ds_kh(c, le, nay)["nam"] for m in k["moc"] if m["nhac"]]
    ra += [_moc(b["nhan"], "P. KTAT", doc_ngay(b["han_tinh"]), b["ngay_gui"], b["can_cu"], nay, "#/so?m=baocao", "Báo cáo", f"Báo cáo năm {b['nam']}") for b in ds_bc(c, nay) if b["nhac"]]
    for r in c.execute("SELECT p.*,h.ma,h.ten,d.trang_thai FROM qt_pb p JOIN ho_so h ON h.id=p.ho_so_id JOIN dh d ON d.ho_so_id=h.id WHERE h.da_xoa=0 AND p.han IS NOT NULL AND d.trang_thai NOT IN ('tam_dung','dung','xong')"):
        ra.append(_moc(f"Nhận ý kiến phản biện: {r['nguoi']}", "Thư ký Hội đồng", doc_ngay(r["han"]), r["ngay_co"], "Hạn nhập tay", nay, f"#/so?id={r['ho_so_id']}", r["ma"], r["ten"]))
    return [m for m in ra if m["tt"] in ("qua", "sap", "con")]


def tong_quan(c, nay=None):
    nay, le = nay or date.today(), D.ngay_le(c)
    ts, ad = _hs(c, _rows(c, "SELECT * FROM qt_ts ORDER BY hs_id DESC,id")), _hs(c, _rows(c, "SELECT * FROM qt_ad ORDER BY hs_id DESC"))
    for r in ts:
        r["canh_bao"] = kiem_ts(r)
    for r in ad:
        r["canh_bao"] = kiem_ad(r, nay)
    nam = sorted({nay.year, nay.year - 1, nay.year - 2}, reverse=True)
    return dict(ke_hoach=ds_kh(c, le, nay), hoi_dong=ds_hd(c, nay), tai_san=ts, ap_dung=ad, khen=ds_kt(c), bao_cao=ds_bc(c, nay), so_lieu={n: so_lieu(c, n) for n in nam})


# ------------------------------------------------------------ kiểm khi ghi
def kiem(c, b, day, kid, nhan, i):
    tt = lambda *k: D._kiem_thu_tu(day, list(k), nhan)
    if b == "qt_kh":
        tt("ngay_dh", "ngay_dk", "ngay_th", "ngay_trinh", "ngay_gui", "ngay_giao")
        if c.execute("SELECT 1 FROM qt_kh WHERE nam=? AND id<>?", (day["nam"], kid or 0)).fetchone():
            raise Loi(f"Đã có kế hoạch năm {day['nam']}.")
    if b == "qt_kh_dong":
        if day.get("dat") is not None and day["dat"] > 100:
            raise Loi("Mức hoàn thành không quá 100%.")
        if day["tinh_trang"] == "xong" and day.get("dat") is not None and day["dat"] < 100:
            raise Loi("Đã hoàn thành thì mức hoàn thành phải là 100% hoặc để trống.")
        h = c.execute("SELECT loai FROM ho_so WHERE id=?", (day.get("hs_id"),)).fetchone()
        if h and (day["nhom"].startswith("nv_") and h[0] != "NV" or day["nhom"].startswith("dv_") and h[0] != "DV"):
            raise Loi("Hồ sơ liên quan không khớp loại hoạt động.")
    if b == "qt_hd":
        tt("ngay_lap", "ngay_het")
    if b == "dh_hop" and day.get("hd_id") and not c.execute("SELECT 1 FROM qt_hd WHERE id=? AND loai='hd'", (day["hd_id"],)).fetchone():
        raise Loi("Không tìm thấy Hội đồng đã chọn.")
    if b == "dh_hop" and kid and c.execute("SELECT 1 FROM qt_du u JOIN qt_hd_tv t ON t.id=u.tv_id WHERE u.hop_id=? AND t.hd_id<>?", (kid, day.get("hd_id") or 0)).fetchone():
        raise Loi("Đợt họp đã có danh sách dự theo Hội đồng cũ. Bỏ đánh dấu danh sách dự họp trước khi đổi Hội đồng.")
    if b == "qt_nt":
        if day.get("nguyen_nhan") and day.get("xep_loai") != "kd":
            raise Loi("Nguyên nhân chỉ nhập khi Hội đồng xếp loại Không đạt.")
        if day.get("ngay_kht") and day.get("xep_loai") != "kd":
            raise Loi("Quyết định không hoàn thành chỉ nhập khi xếp loại Không đạt.")
    if b == "qt_pb":
        tt("ngay_giao", "ngay_co")
        tt("ngay_giao", "han")
        x = c.execute("SELECT chu_nhiem FROM dh WHERE ho_so_id=?", (i,)).fetchone()
        h = c.execute("SELECT tac_gia,tham_gia FROM ho_so WHERE id=?", (i,)).fetchone()
        if _tg(day["nguoi"]) & (_tg(x[0]) | _tg(h[0]) | _tg(h[1])):
            raise Loi("Người phản biện là chủ nhiệm hoặc thành viên thực hiện nhiệm vụ, không bảo đảm độc lập.")
    if b == "qt_dung":
        tt("ngay_bao", "ngay_qd", "ngay_tiep")
        if day["loai"] == "dung" and day.get("ngay_tiep"):
            raise Loi("Đã dừng thì không có ngày thực hiện trở lại; chọn Tạm dừng nếu sẽ làm tiếp.")
        if day.get("ngay_qd") and not day.get("vb_qd"):
            raise Loi("Đã có quyết định thì phải nhập số.")
        if day.get("ngay_thu") and day.get("thu_hoi") is None:
            raise Loi("Đã thu hồi thì phải nhập số tiền.")
    if b == "qt_ad":
        tt("ngay_nop", "ngay_cap", "ngay_het")
        if c.execute("SELECT 1 FROM qt_ad WHERE hs_id=? AND id<>?", (day["hs_id"], kid or 0)).fetchone():
            raise Loi("Hồ sơ này đã có dòng áp dụng, sở hữu trí tuệ.")
    if b == "qt_nt" and c.execute("SELECT 1 FROM qt_nt WHERE ho_so_id=? AND id<>?", (i, kid or 0)).fetchone():
        raise Loi("Hồ sơ này đã có dòng nghiệm thu. Mở lại trang rồi sửa.")
    if b == "qt_kt":
        tt("ngay_trinh", "ngay_qd", "ngay_chi")
        if day.get("ngay_qd") and not day.get("vb_qd"):
            raise Loi("Đã có quyết định thì phải nhập số.")
    if b == "qt_bc":
        k = day.get("ky")
        if day["loai"] == "quy" and k not in (1, 2, 3, 4) or day["loai"] == "hop" and k not in range(1, 13):
            raise Loi("Nhập quý từ 1 đến 4, hoặc tháng từ 1 đến 12.")
        if day["loai"] in ("nam", "kt") and k:
            raise Loi("Loại này tính theo năm, để trống ô quý, tháng.")
        if day["loai"] == "khac" and not day.get("ten"):
            raise Loi("Nhập nội dung báo cáo.")


def truoc_xoa(c, b, i):
    """Trả các dòng con bị xóa theo; chặn khi còn nơi dùng."""
    if b == "qt_hd":
        if c.execute("SELECT 1 FROM dh_hop WHERE hd_id=?", (i,)).fetchone():
            raise Loi("Hội đồng này đang gắn với đợt họp; nhập “Ngày thôi hiệu lực” thay cho xóa.")
        k = _rows(c, "SELECT * FROM qt_hd_tv WHERE hd_id=?", i)
        c.execute("DELETE FROM qt_hd_tv WHERE hd_id=?", (i,))
        return k
    if b == "qt_hd_tv" and c.execute("SELECT 1 FROM qt_du WHERE tv_id=?", (i,)).fetchone():
        raise Loi("Thành viên này đã có trong danh sách dự họp; nhập “Thôi tham gia từ ngày” thay cho xóa.")
    if b == "qt_kt":
        k = _rows(c, "SELECT * FROM qt_kt_ng WHERE kt_id=?", i)
        c.execute("DELETE FROM qt_kt_ng WHERE kt_id=?", (i,))
        return k
    if b == "dh_hop":
        k = _rows(c, "SELECT * FROM qt_du WHERE hop_id=?", i)
        c.execute("DELETE FROM qt_du WHERE hop_id=?", (i,))
        return k
    return []


def luu_du(c, d, ghi):
    """Ghi danh sách dự họp của một đợt: ds = [{tv_id, tt, kbp}]."""
    h = c.execute("SELECT * FROM dh_hop WHERE id=?", (d.get("hop_id"),)).fetchone()
    if not h or not h["hd_id"]:
        raise Loi("Chọn Hội đồng cho đợt họp trước.")
    co = {r[0] for r in c.execute("SELECT id FROM qt_hd_tv WHERE hd_id=?", (h["hd_id"],))}
    ds = d.get("ds")
    if not isinstance(ds, list):
        raise Loi("Dữ liệu không hợp lệ.")
    for x in ds:
        if x.get("tv_id") not in co or x.get("tt") not in ("", "du", "uy_quyen", "vang"):
            raise Loi("Danh sách dự họp không khớp Hội đồng. Mở lại trang rồi nhập tiếp.")
    c.execute("DELETE FROM qt_du WHERE hop_id=?", (h["id"],))
    c.executemany("INSERT INTO qt_du(hop_id,tv_id,tt,kbp) VALUES(?,?,?,?)", [(h["id"], x["tv_id"], x["tt"], int(bool(x.get("kbp")))) for x in ds if x["tt"] or x.get("kbp")])
    ghi(c, "Ghi danh sách dự họp", None, f"Đợt họp {_vn(h['ngay_hop'])}: có mặt {sum(x['tt'] in ('du', 'uy_quyen') for x in ds)}, vắng {sum(x['tt'] == 'vang' for x in ds)}")


def them_muc(c, d, ghi):
    """Thêm danh mục hồ sơ theo Phụ lục IV, bỏ qua mục đã có."""
    i, m = d.get("ho_so_id"), MUC_IV.get(d.get("bo"))
    if not m or not c.execute("SELECT 1 FROM dh WHERE ho_so_id=?", (i,)).fetchone():
        raise Loi("Không thêm được danh mục.")
    co = {r[0] for r in c.execute("SELECT ten FROM dh_tep WHERE ho_so_id=? AND nhom=?", (i, m[0]))}
    moi = [t for t in m[1] if t not in co]
    c.executemany("INSERT INTO dh_tep(ho_so_id,nhom,ten,trang_thai) VALUES(?,?,?,'chua')", [(i, m[0], t) for t in moi])
    if moi:
        ghi(c, "Thêm danh mục hồ sơ", i, f"{m[0]}: {len(moi)} mục")
    return len(moi)


# ------------------------------------------------------------ Excel
def trang_excel(c, trang):
    t = tong_quan(c)
    ng = lambda d: _vn(d) if d else ""
    cb = lambda r: "\n".join(r["canh_bao"])
    trang("Kế hoạch năm", ["Năm", "Mục", "Loại", "Tên hoạt động", "Mã hồ sơ", "Phòng", "Nguồn", "Đề nghị (đồng)", "Được giao (đồng)", "Thời gian", "Tình trạng", "Nguồn gốc", "Hoàn thành %", "Kết quả", "Căn cứ", "Lưu ý"], [7, 7, 24, 60, 13, 14, 12, 16, 16, 18, 18, 18, 10, 45, 40, 45],
          [[r["nam"], NHOM_KH[r["nhom"]][0], NHOM_KH[r["nhom"]][1], r["ten"], r["ma"], r["phong"], NGUON.get(r["nguon"]), r["kinh_phi"], r["kinh_phi_giao"], r["thoi_gian"], TT_KH[r["tinh_trang"]], PS_KH[r["phat_sinh"]], r["dat"], r["ket_qua"], r["can_thiet"], cb(r)] for r in t["ke_hoach"]["dong"]])
    trang("Hội đồng", ["Hội đồng, tổ", "Quyết định", "Ngày", "Chức danh", "Họ và tên", "Phòng", "Vai trò", "Tài chính", "Dự toán", "Công đoàn", "Ghi chú"], [34, 22, 13, 36, 24, 16, 18, 10, 10, 11, 40],
          [[h["ten"], h["van_ban"], ng(h["ngay_lap"]), v["chuc_vu"], v["ho_ten"], v["phong"], VAI[v["vai"]], "x" if v["tc"] else "", "x" if v["dt"] else "", "x" if v["cd"] else "", v["ghi_chu"]] for h in t["hoi_dong"] for v in h["tv"]])
    HSO = "FROM {} t JOIN ho_so h ON h.id=t.ho_so_id WHERE h.da_xoa=0 ORDER BY h.id,t.id"
    trang("Nghiệm thu, phản biện", ["Mã", "Tên", "Loại dòng", "Người, tổ chức", "Đơn vị", "Của đơn vị ứng dụng", "Ngày nhận", "Kết luận, xếp loại", "Giao nộp EVNGENCO1", "Giao nộp Công ty", "Ghi chú"], [14, 55, 14, 28, 28, 12, 13, 24, 30, 30, 40],
          [[r["ma"], r["ten"], "Xếp loại", "", "", "", "", XL.get(r["xep_loai"], "") + ({"cq": ", chủ quan", "kq": ", khách quan"}.get(r["nguyen_nhan"], "")), f"{ng(r['ngay_nop_gc1'])} {r['vb_nop_gc1'] or ''}".strip(), f"{ng(r['ngay_nop_ct'])} {r['vb_nop_ct'] or ''}".strip(), r["ghi_chu"]] for r in _rows(c, "SELECT t.*,h.ma,h.ten " + HSO.format("qt_nt"))] +
          [[r["ma"], r["ten"], "Phản biện", r["nguoi"], r["don_vi"], "x" if r["ung_dung"] else "", ng(r["ngay_co"]), {"dat": "Đạt", "sua": "Chỉnh sửa", "kd": "Không đạt"}.get(r["y_kien"], ""), "", "", r["ghi_chu"]] for r in _rows(c, "SELECT t.*,h.ma,h.ten " + HSO.format("qt_pb"))])
    trang("Dừng, tạm dừng", ["Mã", "Tên", "Loại", "Trường hợp", "Nguyên nhân", "Phương án", "Quyết định", "Ngày", "Chi phí hợp lệ", "Đã thu hồi", "Thực hiện trở lại"], [14, 55, 12, 34, 40, 40, 24, 13, 16, 16, 13],
          [[r["ma"], r["ten"], "Dừng" if r["loai"] == "dung" else "Tạm dừng", TH_DUNG.get(r["truong_hop"]), r["nguyen_nhan"], r["phuong_an"], r["vb_qd"], ng(r["ngay_qd"]), r["hop_le"], r["thu_hoi"], ng(r["ngay_tiep"])] for r in _rows(c, "SELECT t.*,h.ma,h.ten " + HSO.format("qt_dung"))])
    trang("Tài sản, sản phẩm", ["Mã hồ sơ", "Tên", "Loại", "Số lượng", "Đơn vị tính", "Ký hiệu", "Giá trị (đồng)", "Nguồn", "Đơn vị quản lý", "Nơi đặt", "Biên bản bàn giao", "Ngày", "Tình trạng", "Thẻ, cách theo dõi", "Lưu ý"], [13, 45, 12, 9, 9, 24, 16, 12, 18, 20, 28, 13, 20, 22, 45],
          [[r["ma"], r["ten"], LOAI_TS[r["loai"]], r["so_luong"], r["dvt"], r["ky_hieu"], r["gia_tri"], NGUON.get(r["nguon"]), r["don_vi_ql"], r["vi_tri"], r["vb_bg"], ng(r["ngay_bg"]), TT_TS[r["tinh_trang"]], r["so_the"], cb(r)] for r in t["tai_san"]])
    AD = {"chua": "Chưa quyết định", "ke_hoach": "Có phương án", "co": "Đang áp dụng", "khong": "Không áp dụng"}
    trang("Áp dụng, SHTT", ["Mã hồ sơ", "Tên", "Áp dụng", "Đơn vị", "Từ ngày", "Kết quả", "Sở hữu trí tuệ", "Số văn bằng", "Hết hiệu lực", "Make by EVN", "Công bố", "Lưu ý"], [13, 55, 18, 24, 13, 40, 24, 22, 13, 36, 30, 45],
          [[r["ma"], r["ten_hs"], AD.get(r["ap_dung"]), r["don_vi"], ng(r["bat_dau"]), r["ket_qua"] or r["ly_do"], SHTT.get(r["shtt"]), r["so_vb"], ng(r["ngay_het"]), r["vb_mbe"] or {"de_nghi": "Đã đề nghị", "cong_nhan": "Đã công nhận"}.get(r["mbe"]), f"{ng(r['ngay_cong_bo'])} {r['noi_cong_bo'] or ''}".strip(), cb(r)] for r in t["ap_dung"]])
    trang("Khen thưởng", ["Năm", "Nội dung", "Loại", "Mã hồ sơ", "Họ và tên", "Phòng", "Thành tích", "Mức (đồng)", "Văn bản trình", "Quyết định", "Ngày chi", "Lưu ý"], [7, 45, 30, 13, 24, 12, 45, 14, 26, 26, 13, 45],
          [[r["nam"], r["ten"], LOAI_KT[r["loai"]], r["ma"], x["ho_ten"], x["phong"], x["thanh_tich"], x["muc"], f"{r['vb_trinh'] or ''} {ng(r['ngay_trinh'])}".strip(), f"{r['vb_qd'] or ''} {ng(r['ngay_qd'])}".strip(), ng(r["ngay_chi"]), cb(r)] for r in t["khen"] for x in (r["ng"] or [dict(ho_ten="", phong="", thanh_tich="", muc=None)])])
    trang("Báo cáo, số liệu", ["Năm", "Nội dung", "Quý I", "Quý II", "Quý III", "Quý IV", "Cả năm", "Đơn vị", "Dòng thiếu ngày (mọi năm)"], [7, 55, 16, 16, 16, 16, 18, 10, 14], [[n, s["ten"], *s["quy"], s["tong"], s["dv"], s["thieu"] or None] for n, ds in t["so_lieu"].items() for s in ds])


def bieu_ke_hoach(c, nam):
    """Hai bảng của Phần 1 Phụ lục III QĐ 418 (đơn vị triệu đồng)."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, Side
    dong = _hs(c, _rows(c, "SELECT * FROM qt_kh_dong WHERE nam=? AND nhom<>'cds' AND tinh_trang NOT IN ('khong','dung') ORDER BY id", nam))
    kp = lambda r: r["kinh_phi"] if r["kinh_phi"] is not None else r["kinh_phi_giao"]        # biểu đăng ký lấy số đề nghị
    tr = lambda n: None if n is None else round(n / 1e6, 3)
    tong = lambda f: sum(kp(r) or 0 for r in dong if f(r))
    wb = Workbook()
    vien = Border(*[Side(style="thin")] * 4)

    def bang(ws, tieu_de, cot, rong, hang):
        ws.append(["Tên Đơn vị: Công ty Thủy điện Đồng Nai"])
        ws.append([f"ĐĂNG KÝ KẾ HOẠCH HOẠT ĐỘNG KHCNĐMST NĂM {nam}"])
        ws.append([tieu_de])
        ws.append(cot)
        for r in hang:
            ws.append([re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", x) if isinstance(x, str) else x for x in r])
        for hg in ws.iter_rows():
            for o in hg:
                dam = o.row <= 4 or not str(ws.cell(o.row, 2).value or "").startswith("  ")
                o.font = Font(name="Times New Roman", size=12, bold=dam)
                o.alignment = Alignment(wrap_text=o.row > 3, vertical="top")
                if o.row > 3:
                    o.border = vien
                    if isinstance(o.value, str):
                        o.data_type = "s"
                    elif isinstance(o.value, (int, float)) and o.column > 3:
                        o.number_format = "#,##0.00"
        for i, w in enumerate(rong):
            ws.column_dimensions["ABCDEFGH"[i]].width = w
        ws.page_setup.orientation, ws.page_setup.paperSize, ws.page_setup.fitToHeight = "landscape", 9, 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
    NH = [("1", "Nhiệm vụ KHCNĐMST", "nv"), ("2", "Dịch vụ KHCNĐMST", "dv"), ("3", "Hoạt động sáng kiến", "sk"), ("4", "Chi phí dự kiến cho công tác quản lý hoạt động KHCNĐMST", "ql")]
    nhom = lambda t: [k for k in NHOM_KH if k.startswith(t) or t == "nv" and k == "ho_tro"]
    ng = lambda ds: ", ".join(sorted({NGUON.get(r["nguon"]) or "" for r in ds} - {""}))
    b1, b2 = [], []
    for so, ten, t in NH:
        b1.append([so, ten] + ([None] * 4 if t != "ql" else [None, ng([r for r in dong if r["nhom"] == "ql"]), tr(tong(lambda r: r["nhom"] == "ql")), None]))
        b2.append([so, ten] + [None] * 6)
        for k in nhom(t):
            ds = [r for r in dong if r["nhom"] == k]
            if t != "ql":
                b1.append([NHOM_KH[k][0], "  " + NHOM_KH[k][1], len(ds) or None, ng(ds), tr(tong(lambda r, k=k: r["nhom"] == k)) if ds else None, "; ".join(r["ten"] for r in ds)])
                b2.append([NHOM_KH[k][0], NHOM_KH[k][1]] + [None] * 6)
            for r in ds:
                b2.append([None, "  " + r["ten"], NGUON.get(r["nguon"]), tr(kp(r)), r["chu_tri"] or r["phong"], "\n".join(x for x in (r["can_thiet"], r["san_pham"], r["noi_ap_dung"]) if x), r["thoi_gian"], "; ".join(x for x in (PS_KH[r["phat_sinh"]] if r["phat_sinh"] != "trong" else "", "Kinh phí theo số được giao" if r["kinh_phi"] is None and r["kinh_phi_giao"] is not None else "", r["ghi_chu"] or "") if x)])
    for b, n in ((b1, 6), (b2, 8)):
        c_kp = 4 if n == 6 else 3
        for so, ten, f in (("5", "Tổng kinh phí cho hoạt động KHCNĐMST (không gồm tiền làm lợi, tiền chuyển giao sáng kiến)", lambda r: True), ("5.1", "  Kinh phí do EVNGENCO1 cấp", lambda r: r["nguon"] == "quy"), ("5.2", "  Kinh phí do Đơn vị cấp", lambda r: r["nguon"] == "cty")):
            h = [so, ten] + [None] * (n - 2)
            h[c_kp] = tr(tong(f))
            b.append(h)
    bang(wb.active, "1. Bảng đăng ký nhu cầu, định hướng hoạt động khoa học công nghệ", ["STT", "Hoạt động", "Số lượng", "Nguồn kinh phí", "Kinh phí dự kiến (triệu đồng)", "Nội dung hoạt động"], [7, 46, 10, 16, 18, 70], b1)
    wb.active.title = "Bảng 1"
    bang(wb.create_sheet("Bảng 2"), "2. Bảng đăng ký danh mục hoạt động KHCNĐMST chi tiết", ["STT", "Hoạt động", "Nguồn kinh phí", "Kinh phí dự kiến (triệu đồng)", "Tổ chức, cá nhân dự kiến chủ trì", "Nội dung hoạt động", "Thời gian dự kiến thực hiện", "Ghi chú"], [7, 46, 14, 16, 24, 60, 18, 28], b2)
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


D.MOC_THEM.append(them_moc)
D.CT_THEM.append(them_ct)
D.KIEM_THEM.append(kiem)
D.XOA_THEM.append(truoc_xoa)
D.HOP_THEM.append(kiem_hop)
