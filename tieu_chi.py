# -*- coding: utf-8 -*-
"""Bộ tiêu chí xét đơn. Mỗi tiêu chí nêu căn cứ; kết luận chỉ là đề xuất, Hội đồng quyết định.

Mức tác động khi KHÔNG đạt:  chan = chưa đủ điều kiện; ra_soat = phải xong trước khi lập Hội đồng; hoan_thien = phải hoàn thiện hồ sơ; luu_y = chỉ nhắc.
"""
import math
import re
from datetime import date, timedelta

Q418 = "Quy định theo QĐ 418/QĐ-EVNGENCO1 (28/9/2026)"
HD = "HD-KT-08 lần 05, QĐ 634/QĐ-TĐĐN (27/11/2026)"
DE_XUAT = "Đề xuất của Phòng, không phải điều kiện của Quy định"


def _h(ma, nhom, cau, can_cu, tac_dong, goi_y="", lua=None):
    return dict(ma=ma, nhom=nhom, cau=cau, can_cu=can_cu, tac_dong=tac_dong, goi_y=goi_y,
                lua=lua or [["dat", "Đạt"], ["khong", "Không đạt"], ["cho", "Cần làm rõ"]])


KO_TRUNG = [["dat", "Không trùng"], ["khac", "Có điểm giống, khác biệt rõ"], ["khong", "Trùng"], ["cho", "Cần làm rõ"]]
CO_KO = [["dat", "Không thuộc"], ["khong", "Thuộc"], ["cho", "Cần làm rõ"]]
CK = [["dat", "Có"], ["khong", "Không"], ["cho", "Chưa rõ"]]

CAU_HOI = {
    "trien_khai": [
        _h("trung", "Tính mới", "So với các hồ sơ gần giống ở bảng trên, giải pháp có trùng không?", f"Phiếu đánh giá ý tưởng, {HD}; tham khảo Điều 35 khoản 2 điểm b, {Q418}", "chan",
           "Mở từng hồ sơ gần giống, đọc nội dung và kết luận cũ trước khi chọn. Chọn “khác biệt rõ” thì ghi điểm khác vào ô ghi chú.", KO_TRUNG),
        _h("tinh_moi", "Tính mới", "Ngoài các hồ sơ trong bảng: chưa thấy giải pháp đã được công khai đến mức làm được ngay, đã được người khác áp dụng hoặc chuẩn bị áp dụng, hoặc đã thành quy định bắt buộc?", f"Phiếu đánh giá ý tưởng, {HD}; tham khảo Điều 35 khoản 2 điểm b, {Q418}", "chan",
           "Hỏi phân xưởng, xem kế hoạch sửa chữa, đầu tư và quy trình hiện hành. Dữ liệu của trang không bao quát hết các nguồn này.", [["dat", "Chưa thấy"], ["khong", "Đã có"], ["cho", "Cần làm rõ"]]),
        _h("chinh_xac", "Hồ sơ", "Thông tin trong đơn có đầy đủ, chính xác không?", f"Phiếu đánh giá ý tưởng, {HD}", "hoan_thien"),
        _h("loai_tru", "Loại trừ", "Có thuộc đối tượng bị loại trừ không (trái trật tự công cộng, đạo đức xã hội; đang được bảo hộ sở hữu trí tuệ)?", f"Điều 35 khoản 2 điểm a, {Q418}", "hoan_thien", "Quy định xét điều này khi công nhận sáng kiến. Ở bước ý tưởng, nếu “Thuộc” thì làm rõ trước khi trình Hội đồng.", CO_KO),
        _h("kha_thi", "Nội dung", "Mục đích và điều kiện áp dụng có khả thi không?", f"Phiếu đánh giá ý tưởng, {HD}", "chan"),
        _h("mo_ta", "Nội dung", "Mô tả giải pháp có đầy đủ, rõ ràng không?", f"Phiếu đánh giá ý tưởng, {HD}", "hoan_thien"),
        _h("cac_buoc", "Nội dung", "Các bước thực hiện có hợp lý không?", f"Phiếu đánh giá ý tưởng, {HD}", "hoan_thien"),
        _h("hieu_qua", "Hiệu quả", "Có khả năng mang lại hiệu quả kinh tế, kỹ thuật hoặc lợi ích xã hội không?", f"Điều 35 khoản 2 điểm c, {Q418}; Phiếu đánh giá ý tưởng, {HD}", "chan"),
    ],
    "cong_nhan": [
        _h("trung_don", "Tính mới", "Có trùng với giải pháp trong đơn nộp trước không?", f"Điều 35 khoản 2 điểm b, {Q418}", "chan", "Xem bảng hồ sơ gần giống có trước ngày mốc và các đơn đã nộp nhưng chưa có trong dữ liệu. Bảng không có kết quả không có nghĩa là không trùng.", KO_TRUNG),
        _h("boc_lo", "Tính mới", "Đã bị bộc lộ công khai trong văn bản, sách báo, tài liệu kỹ thuật đến mức thực hiện ngay được chưa?", f"Điều 35 khoản 2 điểm b, {Q418}", "chan", "", [["dat", "Chưa"], ["khong", "Đã bộc lộ"], ["cho", "Cần làm rõ"]]),
        _h("da_ap_dung", "Tính mới", "Có trùng với giải pháp của người khác đã áp dụng, áp dụng thử, đưa vào kế hoạch áp dụng, phổ biến hoặc đang chuẩn bị áp dụng, phổ biến không?", f"Điều 35 khoản 2 điểm b, {Q418}", "chan", "Phạm vi xét là EVNGENCO1; xem cả nhóm “EVNGENCO1” trong bảng.", KO_TRUNG),
        _h("quy_trinh", "Tính mới", "Đã được quy định thành tiêu chuẩn, quy trình, quy phạm bắt buộc phải thực hiện chưa?", f"Điều 35 khoản 2 điểm b, {Q418}", "chan", "", [["dat", "Chưa"], ["khong", "Đã quy định"], ["cho", "Cần làm rõ"]]),
        _h("trai_pl", "Loại trừ", "Việc công bố, áp dụng có trái trật tự công cộng hoặc đạo đức xã hội không?", f"Điều 35 khoản 2 điểm a, {Q418}", "chan", "", [["dat", "Không"], ["khong", "Có"], ["cho", "Cần làm rõ"]]),
        _h("shtt", "Loại trừ", "Đã tra cứu tình trạng sở hữu trí tuệ, kết quả còn đúng tại thời điểm xét và giải pháp không đang được bảo hộ?", f"Điều 35 khoản 2 điểm a, khoản 4 điểm b, {Q418}", "chan", "Ghi ngày và nơi tra cứu vào ô ghi chú.", [["dat", "Đã tra, không vướng"], ["khong", "Đang được bảo hộ"], ["cho", "Chưa tra cứu"]]),
        _h("kha_thi", "Nội dung", "Mục đích, điều kiện áp dụng khả thi (mục 3.2.1)?", f"Phiếu đánh giá công nhận sáng kiến, {HD}", "chan"),
        _h("loi_ich", "Hiệu quả", "Có khả năng mang lại lợi ích thiết thực: hiệu quả kinh tế hoặc lợi ích xã hội (mục 3.4)?", f"Điều 35 khoản 2 điểm c, khoản 3, {Q418}; Phiếu đánh giá, {HD}", "chan"),
        _h("hien_trang", "Hồ sơ", "Nêu rõ hiện trạng trước khi áp dụng (mục 3.1)?", f"Phiếu đánh giá công nhận sáng kiến, {HD}", "hoan_thien"),
        _h("mo_ta", "Hồ sơ", "Mô tả đầy đủ, rõ ràng (mục 3.2.2)?", f"Phiếu đánh giá công nhận sáng kiến, {HD}", "hoan_thien"),
        _h("cac_buoc", "Hồ sơ", "Các bước thực hiện hợp lý (mục 3.2.3)?", f"Phiếu đánh giá công nhận sáng kiến, {HD}", "hoan_thien"),
        _h("mau_don", "Hồ sơ", "Đơn dùng đúng mẫu Phần 1 Phụ lục V?", f"Điều 35 khoản 3, {Q418}", "ra_soat", "", CK),
        _h("so_sanh", "Hồ sơ", "Có so sánh lợi ích với trước khi áp dụng?", f"Điều 35 khoản 3, {Q418}", "hoan_thien", "", CK),
        _h("lam_loi", "Hồ sơ", "Nêu số tiền làm lợi và cách tính cụ thể (nếu tính được)?", f"Điều 35 khoản 3, {Q418}", "hoan_thien", "", [["dat", "Có"], ["bo", "Không tính được bằng tiền"], ["khong", "Thiếu"], ["cho", "Chưa rõ"]]),
        _h("thuc_te", "Thời gian áp dụng", "Giải pháp đã thực sự được áp dụng hoặc áp dụng thử tại EVNGENCO1, xác nhận được nơi, ngày bắt đầu và thời gian áp dụng thực tế đủ 03 tháng?", f"Điều 35 khoản 2 điểm c, {Q418}", "chan", "Nếu đã dừng áp dụng thử thì tính đến ngày dừng, không tính đến ngày nộp đơn. Minh chứng thường dùng: biên bản nghiệm thu, nhật ký, xác nhận của đơn vị áp dụng.", CK),
        _h("kenh_ck", "Công khai", "Công bố đúng kênh (cổng thông tin EVNGENCO1, Đơn vị hoặc hệ thống quản lý KHCNĐMST), đã lược thông tin tác giả yêu cầu giữ bí mật?", f"Điều 35 khoản 4 điểm b, {Q418}", "ra_soat", "", CK),
    ],
    "nhiem_vu": [
        _h("trung_nv", "Không trùng", "Không trùng với nhiệm vụ KHCNĐMST đã thực hiện?", f"Điều 19 khoản 1 điểm b, {Q418}", "chan", "Xem bảng hồ sơ gần giống, đặc biệt nhóm đề tài.", KO_TRUNG),
        _h("trung_kh", "Không trùng", "Không trùng với hoạt động trong kế hoạch đầu tư phát triển, sản xuất kinh doanh đã duyệt?", f"Điều 19 khoản 1 điểm b, {Q418}", "chan", "", KO_TRUNG),
        _h("trung_cp", "Không trùng", "Không trùng với hoạt động đã được cấp chi phí thường xuyên, trả công, trả lương?", f"Điều 19 khoản 1 điểm b, {Q418}", "chan", "", KO_TRUNG),
        _h("pham_vi", "Cấp nhiệm vụ", "Áp dụng được cho từ 02 đơn vị (ít nhất 01 đơn vị trực thuộc) hoặc tác động lớn đến EVNGENCO1?", f"Điều 15 khoản 3, {Q418}", "chan", "Áp dụng khi đăng ký nhiệm vụ cấp EVNGENCO1.", [["dat", "Có"], ["bo", "Nhiệm vụ cấp đơn vị, không áp dụng"], ["khong", "Không"], ["cho", "Chưa rõ"]]),
        _h("danh_muc", "Cấp nhiệm vụ", "Có trong danh mục nhiệm vụ hằng năm được duyệt, đã có đơn vị đăng ký hoặc được giao trực tiếp?", f"Điều 15 khoản 3 và khoản 4, Điều 19 khoản 1 điểm a, {Q418}", "chan", "", CK),
        _h("chu_nhiem", "Nhân lực", "Chủ nhiệm chưa chủ nhiệm nhiệm vụ khác trong cùng năm kế hoạch (hoặc đã có chấp thuận bằng văn bản)?", f"Điều 16 khoản 8 điểm a, {Q418}", "chan", "", CK),
        _h("hs1", "Hồ sơ", "Văn bản đăng ký chủ trì, nộp kèm hồ sơ về đơn vị quản lý nhiệm vụ", f"Điều 18 khoản 1, {Q418}", "hoan_thien", "", CK),
        _h("hs2", "Hồ sơ", "Phiếu đề xuất đặt hàng nhiệm vụ", f"Điều 18 khoản 2, {Q418}", "hoan_thien", "", CK),
        _h("hs3", "Hồ sơ", "Lý lịch khoa học của chủ nhiệm", f"Điều 18 khoản 3, {Q418}", "hoan_thien", "", CK),
        _h("hs4", "Hồ sơ", "Lý lịch chuyên gia nước ngoài và xác nhận mức lương (nếu có thuê)", f"Điều 18 khoản 4, {Q418}", "hoan_thien", "", [["dat", "Có"], ["bo", "Không thuê"], ["khong", "Thiếu"], ["cho", "Chưa rõ"]]),
        _h("hs5", "Hồ sơ", "Thuyết minh kèm dự toán kinh phí", f"Điều 18 khoản 5, {Q418}", "hoan_thien", "", CK),
        _h("hs6", "Hồ sơ", "Giấy xác nhận phối hợp của tổ chức, cá nhân phối hợp", f"Điều 18 khoản 6, {Q418}", "hoan_thien", "", [["dat", "Có"], ["bo", "Không có đơn vị phối hợp"], ["khong", "Thiếu"], ["cho", "Chưa rõ"]]),
    ],
}

UU_TIEN = [
    ("a", "Khắc phục khiếm khuyết của dây chuyền sản xuất"), ("b", "Thiết kế hệ thống giám sát, điều khiển, bảo vệ thiết bị"),
    ("c", "Gia công, chế tạo công cụ, thiết bị mới phục vụ sản xuất, sửa chữa"), ("d", "Thiết kế, chuẩn hóa quy trình áp dụng cho EVNGENCO1"),
    ("e", "Xác lập tiêu chuẩn tương đương của thiết bị cho mua sắm đấu thầu"), ("f", "Tổng hợp thông số, xây dựng bản vẽ hoàn thiện hồ sơ của hãng"),
    ("g", "Giám sát từ xa, số hóa, đưa lên DCS, ứng dụng CNTT"), ("h", "Bổ sung danh mục vật tư thiết bị tương đương"),
    ("i", "Bộ thông số chứng minh vật tư thiết bị tương đương"), ("j", "Dồn dịch, châm bổ sung dầu mỡ tương đương"), ("k", "Xây dựng suất tiêu hao dầu mỡ"),
    ("l", "Xây dựng ứng dụng chuyển đổi số"), ("m", "Nghiên cứu áp dụng công nghệ mới"), ("n", "Nâng cao chất lượng quản trị: quy trình hóa, tự động hóa, xử lý thông minh văn bản, số liệu"),
    ("o", "Đề xuất sửa đổi, xây dựng Quy chế, Quy định, Quy trình của EVN, EVNGENCO1"), ("p", "Giá trị làm lợi từ 100 triệu đồng trở lên"),
]

# Gợi ý theo từ khóa: (mẫu, việc cần hỏi)
NHAC = [
    (r"\b(plc|dcs|scada|rơ ?le|relay|bảo vệ|interlock|điều tốc|kích từ|mạch điều khiển)", "Giải pháp có thể tác động hệ thống điều khiển, bảo vệ: cần phương án kỹ thuật, phiếu thay đổi cài đặt hoặc mạch, thử nghiệm và phê duyệt trước khi làm trên thiết bị đang vận hành."),
    (r"chữa cháy|pccc|báo cháy", "Hỏi rõ giải pháp có làm thay đổi hệ thống phòng cháy chữa cháy đã được phê duyệt không (tiền lệ: Biên bản 192/KT ngày 16/3/2026, mục 2)."),
    (r"phần mềm|web|\bapp\b|ứng dụng di động|trí tuệ nhân tạo|\bai\b|camera|đám mây|cloud|máy chủ|server|zalo|telegram", "Có yếu tố phần mềm, dữ liệu: cần làm rõ nơi đặt máy chủ, dữ liệu gửi ra ngoài, tài khoản, bản quyền và phê duyệt an toàn thông tin."),
    (r"\bdcs\b.{0,200}(internet|web|telegram|zalo|máy tính bên ngoài|mạng văn phòng)", "Đơn nhắc cả DCS và mạng ngoài: hỏi rõ có kết nối từ hệ thống điều khiển ra mạng ngoài không. Nếu có, lấy ý kiến bộ phận phụ trách an toàn thông tin."),
    (r"cửa van|đập tràn|hồ chứa|xả lũ|quan trắc đập|mực nước hồ", "Liên quan công trình, hồ chứa: cần đối chiếu quy trình vận hành hồ và quy định an toàn đập."),
    (r"cẩu trục|cầu trục|bình khí|áp lực|bình tích áp|tời ", "Có thể liên quan thiết bị yêu cầu nghiêm ngặt về an toàn: cần xem lại yêu cầu kiểm định sau khi cải tạo."),
]


def doc_ngay(s):
    try:
        return date.fromisoformat(str(s)[:10])
    except (TypeError, ValueError):
        return None


def cong_thang(d, n):
    y, m = divmod(d.year * 12 + d.month - 1 + n, 12)
    m += 1
    cuoi = (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)).day
    return date(y, m, min(d.day, cuoi))


def ngay_lam_viec(a, b):
    """Số ngày thứ Hai–thứ Sáu tính từ a đến hết b (chưa trừ ngày lễ)."""
    return sum(1 for i in range((b - a).days + 1) if (a + timedelta(days=i)).weekday() < 5) if b >= a else 0


def so(x):
    try:
        v = float(str(x).replace("%", "").replace(",", ".").strip())
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def nguyen(x):
    v = so(x)
    return int(v) if v is not None and v == int(v) and v >= 0 else None


def _kq(ma, nhom, cau, kq, giai, can_cu, tac_dong):
    return dict(ma=ma, nhom=nhom, cau=cau, kq=kq, giai=giai, can_cu=can_cu, tac_dong=tac_dong, tu_dong=True)


def _tac_gia(h, loai, t):
    ra = []
    tg = [x.strip() for x in str(h.get("tac_gia") or "").split("\n") if x.strip()]
    tl = [so(x) for x in str(h.get("ty_le") or "").split("\n") if x.strip()]
    cc = f"Điều 37 khoản 3, {Q418}"
    if not tg:
        return [_kq("tac_gia", "Tác giả", "Có tên tác giả, đồng tác giả", "thieu", "Chưa nhập tác giả.", cc, "hoan_thien")]
    if len(tg) == 1 and not tl:
        return [_kq("tac_gia", "Tác giả", "Tỷ lệ đóng góp", "dat", "Một tác giả, tính 100%.", cc, "hoan_thien")]
    if len(tl) != len(tg) or None in tl:
        return [_kq("tac_gia", "Tác giả", "Ghi rõ tỷ lệ đóng góp từng tác giả", "thieu", f"Có {len(tg)} tác giả nhưng đọc được {len([x for x in tl if x is not None])} tỷ lệ.", cc, "hoan_thien")]
    if any(not 0 < x <= 100 for x in tl):
        return [_kq("tac_gia", "Tác giả", "Tỷ lệ đóng góp hợp lệ", "khong", "Có tỷ lệ nằm ngoài khoảng 0–100%, kiểm tra lại.", cc, "hoan_thien")]
    tong = round(sum(tl), 2)
    ra.append(_kq("tac_gia", "Tác giả", "Tổng tỷ lệ đóng góp bằng 100%", "dat" if tong == 100 else "khong", f"Tổng hiện tại {tong:g}%.", cc, "hoan_thien"))
    it = [f"{a} ({b:g}%)" for a, b in zip(tg, tl) if b < 15]
    if not it:
        ra.append(_kq("duoi_15", "Tác giả", "Mỗi đồng tác giả đóng góp từ 15% trở lên", "dat", "Không có tác giả nào dưới 15%.", cc, "ra_soat"))
    elif loai == "trien_khai":
        ra.append(_kq("duoi_15", "Tác giả", "Có đồng tác giả đóng góp dưới 15%", "luu_y", ", ".join(it) + ". Khi xét công nhận sẽ phải có bản giải trình và báo cáo Giám đốc trước khi đưa ra Hội đồng; nên báo tác giả sớm.", cc, "luu_y"))
    elif t.get("bo_15") == "co":
        ra.append(_kq("duoi_15", "Tác giả", "Đồng tác giả dưới 15%: không đề nghị công nhận", "luu_y", ", ".join(it) + ". Chỉnh lại danh sách tác giả và tỷ lệ trong đơn trước khi trình.", cc, "luu_y"))
    else:
        co = t.get("giai_trinh_15") == "dat"
        ra.append(_kq("duoi_15", "Tác giả", "Đồng tác giả dưới 15%: đủ điều kiện ngoại lệ", "dat" if co else "khong", ", ".join(it) + (". Đã xác nhận giải pháp phức tạp, hiệu quả lớn, giải trình nêu rõ đóng góp từng người, bộ phận quản lý đã rà soát, báo cáo và Giám đốc đã xem xét; Hội đồng quyết định số tác giả." if co else ". Chỉ công nhận khi giải pháp phức tạp, hiệu quả lớn, có bản giải trình và Giám đốc đã xem xét trước khi đưa ra Hội đồng. Có thể chuyển người này sang danh sách hỗ trợ."), cc, "ra_soat"))
    return ra


def _du_muc(h, muc, can_cu):
    thieu = [n for k, n in muc if not str(h.get(k) or "").strip()]
    return _kq("du_muc", "Hồ sơ", "Đơn đủ các mục bắt buộc", "khong" if thieu else "dat", ("Còn thiếu: " + ", ".join(thieu) + ".") if thieu else "Đủ các mục chính.", can_cu, "hoan_thien")


def _hoi_dong(t, loai):
    tong, du, dy = nguyen(t.get("tong_tv")), nguyen(t.get("du_hop")), nguyen(t.get("dong_y"))
    ra = []
    cc7 = f"Điều 7 khoản 3, {Q418}"
    if tong and du is not None:
        if du > tong:
            ra.append(_kq("hop", "Hội đồng", "Số thành viên dự họp", "thieu", "Số dự họp lớn hơn tổng số thành viên, đối chiếu lại biên bản.", cc7, "chan"))
        else:
            ra.append(_kq("hop", "Hội đồng", "Ít nhất 2/3 thành viên có quyền biểu quyết dự họp", "dat" if 3 * du >= 2 * tong else "khong", f"Dự họp {du}/{tong}, cần từ {-(-2 * tong // 3)}.", cc7, "chan"))
    else:
        ra.append(_kq("hop", "Hội đồng", "Ít nhất 2/3 thành viên có quyền biểu quyết dự họp", "chua", "Nhập sau khi họp Hội đồng.", cc7, "chan"))
    cc = f"Điều 7 khoản 5, {'Điều 19 khoản 1 điểm d' if loai == 'nhiem_vu' else 'Điều 36 khoản 4'}, {Q418}"
    co, kh = t.get("kiem_phieu") == "dat", nguyen(t.get("phieu_khong"))
    if du and dy is not None and loai == "cong_nhan" and kh is None:
        ra.append(_kq("phieu", "Hội đồng", "Ít nhất 2/3 thành viên dự họp tán thành (phiếu hợp lệ)", "chua", "Nhập cả số phiếu Không, không có thì ghi 0.", cc, "chan"))
    elif du and dy is not None:
        if dy + (kh or 0) > du:
            ra.append(_kq("phieu", "Hội đồng", "Số phiếu khớp với số dự họp", "thieu", "Tổng số phiếu lớn hơn số dự họp, đối chiếu lại biên bản kiểm phiếu.", cc, "chan"))
        else:
            ra.append(_kq("phieu", "Hội đồng", "Ít nhất 2/3 thành viên dự họp tán thành (phiếu hợp lệ)", "dat" if 3 * dy >= 2 * du else "khong" if co else "chua", f"Đồng ý {dy}/{du}, cần từ {-(-2 * du // 3)}." + (f" Không: {kh}; không có phiếu hợp lệ: {du - dy - kh}." if kh is not None else ""), cc, "chan"))
    else:
        ra.append(_kq("phieu", "Hội đồng", "Ít nhất 2/3 thành viên dự họp tán thành (phiếu hợp lệ)", "chua", "Nhập sau khi bỏ phiếu.", cc, "chan"))
    ra.append(_kq("kiem_phieu", "Hội đồng", "Số dự họp và số phiếu đã được kiểm tra tư cách, thời hạn", "dat" if co else "chua", "Chỉ tính người có quyền biểu quyết, người được ủy quyền đúng quy định và ý kiến gửi trước khi phát hành biên bản chính thức.", f"Điều 7 khoản 3 và khoản 4, {Q418}", "chan"))
    if loai == "nhiem_vu":
        v = t.get("phan_bien")
        ra.append(_kq("phan_bien", "Hội đồng", "Có đủ các thành viên phản biện dự họp", {"dat": "dat", "khong": "khong"}.get(v, "chua"), "Thành viên phản biện không được ủy quyền cho người khác.", cc7, "chan"))
    return ra


def _nhac(h):
    s = " ".join(str(h.get(k) or "") for k in ("ten", "noi_dung")).lower()
    return [_kq(f"nhac{i}", "Lưu ý kỹ thuật", "Gợi ý theo từ khóa trong đơn", "luu_y", g, DE_XUAT, "luu_y") for i, (m, g) in enumerate(NHAC) if re.search(m, s, re.S)]


def _tay(loai, t):
    ra = []
    for c in CAU_HOI[loai]:
        v = t.get(c["ma"]) or ""
        nhan = dict((a, b) for a, b in c["lua"]).get(v, "")
        kq = {"dat": "dat", "khac": "dat", "bo": "dat", "khong": "khong", "cho": "thieu"}.get(v, "thieu") if nhan else "thieu"
        gc = str(t.get("gc_" + c["ma"]) or "").strip()
        giai = nhan or "Chưa trả lời"
        if v == "khac" and not gc:
            kq, giai = "thieu", "Có điểm giống, khác biệt rõ – cần ghi điểm khác biệt vào ô ghi chú"
        ra.append(dict(ma=c["ma"], nhom=c["nhom"], cau=c["cau"], kq=kq, giai=giai + (f". {gc}" if gc else ""), can_cu=c["can_cu"], tac_dong=c["tac_dong"], tu_dong=False))
    return ra


def _y_kien(t):
    """Tổng hợp ý kiến xét ý tưởng. Trả (nội dung hiển thị, phương án nhiều nhất hoặc None)."""
    p = [(n, "" if t.get(k) is None else str(t.get(k)).strip()) for k, n in (("y_khong", "Không công nhận"), ("y_sk", "Ý tưởng sáng kiến"), ("y_dm", "Ý tưởng đổi mới sáng tạo"))]
    if not any(x for _, x in p):
        return None, None
    p = [(n, nguyen(x)) for n, x in p]
    if any(x is None for _, x in p) or not sum(x for _, x in p):
        return dict(noi_dung="Chưa tổng hợp: nhập đủ số ý kiến của cả ba phương án, không có thì ghi 0.", can_cu=HD), None
    m, tong = max(x for _, x in p), sum(x for _, x in p)
    nhat = [n for n, x in p if x == m]
    if len(nhat) > 1:
        return dict(noi_dung=f"Bằng nhau giữa {' và '.join(nhat)} ({m} ý kiến mỗi bên): theo ý kiến Chủ tịch và Phó Chủ tịch Hội đồng.", can_cu=HD), None
    return dict(noi_dung=f"{nhat[0]} ({m}/{tong} ý kiến).", can_cu=HD), nhat[0]


def danh_gia(loai, h, t, trung=None, da_so=False):
    """h: hồ sơ (dict), t: câu trả lời của người xét, trung: danh sách hồ sơ gần giống. Trả về mục, kết luận."""
    muc = []
    if loai == "nhiem_vu":
        muc += [_du_muc(h, [("ten", "tên nhiệm vụ"), ("tac_gia", "chủ nhiệm"), ("noi_dung", "nội dung")], f"Điều 17, 18, {Q418}")]
    else:
        ds = [("ten", "tên giải pháp"), ("tac_gia", "tác giả"), ("thuc_trang", "hiện trạng"), ("noi_dung", "nội dung giải pháp"), ("doi_tuong", "khả năng, phạm vi áp dụng"), ("loi_ich", "hiệu quả, lợi ích")]
        muc += [_du_muc(h, ds, f"Mẫu đơn đăng ký ý tưởng, {HD}" if loai == "trien_khai" else f"Điều 35 khoản 3, {Q418}")] + _tac_gia(h, loai, t)
    if not da_so:
        muc.append(_kq("chua_so", "Tính mới", "Đã đối chiếu với dữ liệu các hồ sơ đã xét", "thieu", "Chưa chạy kiểm tra trùng lặp.", "Bước 2 của trang Xét đơn", "chan"))
    muc += _tay(loai, t)
    if loai == "cong_nhan":
        cc = f"Điều 35 khoản 2 điểm c, khoản 4 điểm a, {Q418}"
        a, b = doc_ngay(h.get("ngay_ap_dung")), doc_ngay(h.get("ngay_nop_cn"))
        if not a or not b:
            muc.append(_kq("ap_dung", "Thời gian áp dụng", "Áp dụng từ 03 tháng trở lên, tính tới ngày gửi đơn", "thieu", "Chưa có " + " và ".join(x for x, y in (("ngày bắt đầu áp dụng", a), ("ngày nộp đơn công nhận", b)) if not y) + ".", cc, "chan"))
        else:
            du3, han12 = cong_thang(a, 3), cong_thang(a, 12)
            f = lambda d: d.strftime("%d/%m/%Y")
            if b < du3:
                muc.append(_kq("ap_dung", "Thời gian áp dụng", "Áp dụng từ 03 tháng trở lên, tính tới ngày gửi đơn", "khong", f"Áp dụng từ {f(a)}, nộp đơn {f(b)}; đủ 03 tháng vào {f(du3)}.", cc, "chan"))
            else:
                muc.append(_kq("ap_dung", "Thời gian áp dụng", "Áp dụng từ 03 tháng trở lên, tính tới ngày gửi đơn", "dat", f"Áp dụng từ {f(a)}, nộp đơn {f(b)}.", cc, "chan"))
                if b > han12:
                    co = t.get("giai_trinh_12") == "dat"
                    muc.append(_kq("qua_12", "Thời gian áp dụng", "Quá 12 tháng phải có phụ lục giải trình lý do", "dat" if co else "khong", f"Mốc 12 tháng là {f(han12)}. " + ("Đã có phụ lục giải trình." if co else "Chưa xác nhận có phụ lục giải trình."), cc, "ra_soat"))
        a, b = doc_ngay(t.get("cong_khai_tu")), doc_ngay(t.get("cong_khai_den"))
        cc = f"Điều 35 khoản 4 điểm b, {Q418}"
        if a and b:
            n = ngay_lam_viec(a, b)
            muc.append(_kq("cong_khai", "Công khai", "Công bố công khai tối thiểu 10 ngày làm việc", "khong" if n < 10 else "dat" if t.get("du_10") == "dat" else "thieu", f"{n} ngày thứ Hai–thứ Sáu, tính cả ngày đầu và ngày cuối, chưa trừ ngày lễ." + ("" if n < 10 or t.get("du_10") == "dat" else " Cần xác nhận đã trừ ngày nghỉ lễ và vẫn đủ 10 ngày."), cc, "ra_soat"))
        else:
            muc.append(_kq("cong_khai", "Công khai", "Công bố công khai tối thiểu 10 ngày làm việc", "thieu", "Chưa nhập thời gian công khai.", cc, "ra_soat"))
        n, x = doc_ngay(t.get("nhan_don")), doc_ngay(t.get("xong_kt"))
        cau = "Kiểm tra yếu tố loại trừ trong vòng một tháng từ ngày nhận đơn"
        if not n or not x:
            muc.append(_kq("han_kt", "Loại trừ", cau, "thieu", f"Hạn hoàn thành {cong_thang(n, 1):%d/%m/%Y}; chưa nhập ngày xong kiểm tra." if n else "Chưa nhập ngày nhận đơn.", cc, "ra_soat"))
        elif b and x < b:
            muc.append(_kq("han_kt", "Loại trừ", cau, "khong", f"Ngày xong kiểm tra {x:%d/%m/%Y} sớm hơn ngày kết thúc công khai {b:%d/%m/%Y}, kiểm tra lại.", cc, "ra_soat"))
        elif x < n:
            muc.append(_kq("han_kt", "Loại trừ", cau, "khong", "Ngày xong kiểm tra trước ngày nhận đơn, kiểm tra lại.", cc, "ra_soat"))
        else:
            han = cong_thang(n, 1)
            muc.append(_kq("han_kt", "Loại trừ", cau, "dat" if x <= han else "luu_y", f"Nhận đơn {n:%d/%m/%Y}, xong {x:%d/%m/%Y}, hạn {han:%d/%m/%Y}." + ("" if x <= han else " Quá hạn: báo cáo người có thẩm quyền, không tự loại đơn vì lý do này."), cc, "ra_soat"))
        muc += _hoi_dong(t, loai)
    if loai == "nhiem_vu":
        muc.append(_kq("diem", "Hội đồng", "Cách đếm phiếu đề nghị thực hiện", "luu_y", "Chỉ đếm phiếu có tổng từ 70 điểm và không phạm vi đánh giá nào bị điểm liệt; không dùng điểm bình quân để thay. Điểm bình quân chỉ dùng để ưu tiên khi có từ 02 cá nhân, đơn vị nộp lại hồ sơ sau cập nhật.", f"Điều 19 khoản 1 điểm d, {Q418}", "luu_y"))
        muc.append(_kq("sau_hop", "Hội đồng", "Việc phải làm sau khi Hội đồng đồng ý giao", "luu_y", "Đơn vị, cá nhân chủ trì hoàn thiện thuyết minh, đề cương chi tiết, dự toán, gửi bộ phận quản lý KHCNĐMST trong 20 ngày làm việc kể từ ngày có biên bản họp. Quá hạn phải có văn bản nêu lý do.", f"Điều 19 khoản 1 điểm e, {Q418}", "luu_y"))
        muc += _hoi_dong(t, loai)
    if loai != "nhiem_vu" and t.get("dung_dau") == "co":
        muc.append(_kq("dung_dau", "Tác giả", "Tác giả là người đứng đầu đơn vị", "luu_y", "Cần xác minh thẩm quyền: EVNGENCO1 đã từng ra văn bản chấp thuận công nhận sáng kiến cấp đơn vị cho trường hợp này (Điều 2 Quyết định 505/QĐ-EVNGENCO1 ngày 13/11/2026).", "Tiền lệ 505/QĐ-EVNGENCO1; điều khoản gốc của Điều lệ Sáng kiến [CẦN XÁC MINH]", "luu_y"))
    if loai != "nhiem_vu" and t.get("la_tv") == "co":
        muc.append(_kq("la_tv", "Hội đồng", "Tác giả đồng thời là thành viên Hội đồng", "luu_y", "Tác giả không làm thành viên Hội đồng khi xét chính giải pháp của mình; bố trí thay thế trước khi họp.", f"Điều 8 khoản 2, Điều 10 khoản 5, {Q418}", "luu_y"))
    if trung and loai == "cong_nhan":
        ds = [d for d in (doc_ngay(h.get("ngay_ap_dung")), doc_ngay(h.get("ngay_nop_cn"))) if d]
        trung = [x for x in trung if not (ds and doc_ngay(x.get("ngay_som")) and doc_ngay(x["ngay_som"]) >= min(ds))]
    if trung:
        cao = [x for x in trung if x.get("muc") == "cao"]
        khong = [x for x in trung if x.get("khong_cn") and x.get("muc") in ("cao", "vua")]
        if cao:
            muc.append(_kq("goi_trung", "Tính mới", "Có hồ sơ cần đọc trước", "luu_y", "Đọc kỹ: " + "; ".join(f"{x['ma']} – {x['ten'][:90]}" for x in cao[:3]) + ".", "Kết quả so khớp của ứng dụng, chỉ để gợi ý", "luu_y"))
        if khong:
            muc.append(_kq("goi_khong", "Tính mới", "Hồ sơ tương tự từng không được công nhận", "luu_y", "; ".join(f"{x['ma']} – {x['ten'][:90]}" for x in khong[:3]) + ". Xem lý do cũ trước khi xét.", "Dữ liệu các biên bản đã xét", "luu_y"))
    if loai == "trien_khai":
        muc += _nhac(h)
    if loai == "cong_nhan":
        ds = [d for d in (doc_ngay(h.get("ngay_ap_dung")), doc_ngay(h.get("ngay_nop_cn"))) if d]
        if len(ds) < 2:
            muc.append(_kq("moc", "Tính mới", "Mốc xét tính mới", "luu_y", "Chưa xác định được: cần cả ngày bắt đầu áp dụng và ngày nộp đơn, lấy ngày sớm hơn.", f"Điều 35 khoản 2 điểm b, {Q418}", "luu_y"))
        else:
            muc.append(_kq("moc", "Tính mới", "Mốc xét tính mới", "luu_y", f"{min(ds):%d/%m/%Y} (ngày sớm hơn giữa ngày bắt đầu áp dụng thử hoặc áp dụng lần đầu và ngày nộp đơn). Bốn câu về tính mới chỉ xét sự việc có trước ngày này, trong phạm vi EVNGENCO1.", f"Điều 35 khoản 2 điểm b, {Q418}", "luu_y"))
    chan = [m for m in muc if m["kq"] == "khong" and m["tac_dong"] == "chan"]
    thieu = [m for m in muc if m["kq"] == "thieu"]
    hoan = [m for m in muc if m["kq"] == "khong" and m["tac_dong"] in ("hoan_thien", "ra_soat")]
    ho_so = [m for m in hoan + thieu if m["tac_dong"] == "hoan_thien"]
    ra_soat = [m for m in hoan + thieu if m["tac_dong"] == "ra_soat"]
    thieu_nang = [m for m in thieu if m["tac_dong"] == "chan" or not (m["tu_dong"] or m["tac_dong"] == "ra_soat")]
    chua = [m for m in muc if m["kq"] == "chua"]
    da_hop = t.get("da_hop") == "co" or any(str(t.get(k) or "").strip() for k in ("du_hop", "dong_y", "phieu_khong"))
    phieu, thang = _y_kien(t) if loai == "trien_khai" else (None, None)
    hop_hong = [m for m in chan if m["ma"] in ("hop", "phan_bien")]
    if not da_so:
        kl = ("thieu", "Chưa đủ dữ liệu để kết luận: chưa kiểm tra trùng lặp")
    elif loai == "trien_khai" and da_hop and not thang:
        kl = ("thieu", "Đã họp, chưa xác nhận được kết quả Hội đồng")
    elif thang and da_hop:
        kl = ("khong" if thang == "Không công nhận" else "dat", f"Sau họp, theo ý kiến Hội đồng: {thang}")
    elif loai == "nhiem_vu" and t.get("nop_lai") == "co" and t.get("da_hop") == "co" and all(m["ma"] == "phieu" for m in chan) and not thieu_nang:
        kl = ("hoan_thien", "Chờ hồ sơ cập nhật, đăng ký lại theo yêu cầu của Hội đồng")
    elif hop_hong and len(hop_hong) == len([m for m in chan if m["ma"] != "phieu"]):
        kl = ("thieu", "Phiên họp không đủ điều kiện tiến hành, chưa xác nhận được kết quả xét")
    elif chan:
        kl = ("khong", {"trien_khai": "Chưa đủ điều kiện – đề xuất sơ bộ: không công nhận ý tưởng", "cong_nhan": "Chưa đủ điều kiện công nhận sáng kiến", "nhiem_vu": "Chưa đủ điều kiện giao nhiệm vụ"}[loai])
    elif thieu_nang and all(m["ma"] in ("shtt", "trai_pl") for m in thieu_nang):
        kl = ("thieu", "Chưa hoàn tất rà soát yếu tố loại trừ trước khi đề xuất lập Hội đồng")
    elif thieu_nang:
        kl = ("thieu", "Chưa đủ dữ liệu để kết luận")
    elif ra_soat:
        kl = ("hoan_thien", "Chưa hoàn tất rà soát trước khi đề xuất lập Hội đồng")
    elif loai != "trien_khai" and da_hop and chua:
        kl = ("thieu", "Chưa đủ dữ liệu xác nhận kết quả Hội đồng")
    elif loai == "trien_khai" or chua:
        kl = ("hoan_thien", "Cần hoàn thiện hồ sơ trước khi trình Hội đồng") if ho_so else ("dat", "Đủ điều kiện trình Hội đồng cho phép triển khai" if loai == "trien_khai" else "Đủ điều kiện trình Hội đồng xét")
    elif ho_so:
        kl = ("hoan_thien", ("Đủ điều kiện đề nghị công nhận, kèm yêu cầu hoàn thiện hồ sơ" if all(m["ma"] in ("hien_trang", "mo_ta", "cac_buoc") or m["giai"] == "Còn thiếu: hiện trạng." for m in ho_so) else "Hồ sơ còn thiếu nội dung bắt buộc, bổ sung trước khi đề nghị công nhận") if loai == "cong_nhan" else "Cần hoàn thiện hồ sơ đăng ký")
    else:
        kl = ("dat", "Đủ điều kiện đề nghị công nhận" if loai == "cong_nhan" else "Đủ điều kiện đề nghị giao thực hiện")
    ra = dict(muc=muc, ma_kl=kl[0], ket_luan=kl[1], chan=len(chan), thieu=len(thieu), hoan_thien=len(hoan), cap_tren=None, phieu=phieu)
    if loai == "cong_nhan":
        u = [k for k, _ in UU_TIEN if k in (t.get("uu_tien") or [])]
        pv = t.get("pham_vi_g1") or ""
        if kl[0] in ("khong", "thieu"):
            s = "Chưa xét: cần đủ điều kiện công nhận cấp Công ty trước."
        elif pv in ("quan_ly", "hai_dv", "dac_thu"):
            s = "Có thể đề nghị xét cấp EVNGENCO1 sau khi có công nhận cấp Công ty và đề nghị của Hội đồng cơ sở" + (f"; thuộc tiêu chí ưu tiên {', '.join(u)}." if u else "; chưa chọn tiêu chí ưu tiên nào ở Điều 38 khoản 10.")
        elif pv == "khong":
            s = "Chỉ xét cấp Công ty: chưa đáp ứng phạm vi áp dụng cấp EVNGENCO1."
        else:
            s = "Chưa chọn phạm vi áp dụng cấp EVNGENCO1."
        ra["cap_tren"] = dict(noi_dung=s, can_cu=f"Điều 36 khoản 1, Điều 38 khoản 7 và khoản 10, {Q418}")
    return ra
