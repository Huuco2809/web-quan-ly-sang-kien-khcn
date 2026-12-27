'use strict';
const $ = (s, g = document) => g.querySelector(s), $$ = (s, g = document) => [...g.querySelectorAll(s)];
const e = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const vn = d => /^\d{4}-\d\d-\d\d$/.test(d || '') ? d.split('-').reverse().join('/') : '';
const boDau = s => String(s ?? '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd');
const mot = s => e(String(s ?? '').split('\n').filter(Boolean).join(', '));
let K, DL, X, hen;           // K: hằng số; DL: danh sách; X: phiên xét đơn
const locHS = { q: '', loai: '', nam: '', cap: '', kq: '' };
const LOAIKT = { trien_khai: ['Cho phép triển khai', 'Đơn đăng ký ý tưởng'], cong_nhan: ['Công nhận sáng kiến', 'Đơn yêu cầu công nhận'], nhiem_vu: ['Nhiệm vụ KHCN', 'Hồ sơ đăng ký đề tài, nhiệm vụ'] };
const MUC = { cao: 'Đọc trước', vua: 'Nên đọc', thap: 'Ít giống' }, KQM = { dat: 'Đạt', khong: 'Không đạt', thieu: 'Còn thiếu', chua: 'Chưa đến bước', luu_y: 'Lưu ý' };

async function goi(d, than) {
  let r;
  try { r = await fetch('/api/' + d, than ? { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-SKKHCN': '1' }, body: JSON.stringify(than) } : {}); }
  catch { throw new Error('Mất kết nối với máy chủ. Mở lại tệp “MO TRANG WEB.bat”.'); }
  const j = await r.json(); if (!r.ok) throw new Error(j.loi || 'Có lỗi.'); return j;
}
function bao(s, loi) { const b = $('#bao'); b.textContent = s; b.className = 'hien' + (loi ? ' loi' : ''); clearTimeout(bao.t); bao.t = setTimeout(() => b.className = '', loi ? 7000 : 3500); }
const chip = (k, chu) => k ? `<span class="chip k-${e(k)}">${e(chu ?? K.ket_qua[k] ?? k)}</span>` : '<span class="phu">–</span>';
const nut = (viec, chu, tt = {}, lop = '') => `<button type="button" class="${lop}" data-viec="${viec}" ${Object.entries(tt).map(([a, b]) => `data-${a}="${e(b)}"`).join(' ')}>${chu}</button>`;
const mo = (h, chu) => nut('mo', e(chu ?? h.ten), { id: h.id }, 'lien');
const tai = async () => { DL = await goi('ho_so'); };
const cao = t => t.evn && ['cong_nhan', 'khong'].includes(t.evn) ? 'evn' : t.gc1 ? 'gc1' : t.cty ? 'cty' : t.yt ? 'yt' : '';
function nhomKQ(h) { const v = Object.values(h.tt); return v.includes('cong_nhan') ? 1 : v.includes('cong_nhan_dmst') || v.includes('ghi_nhan') ? 2 : v.some(x => x === 'khong' || x === 'khong_thuong') ? 3 : 4; }

/* ---------- Tổng quan ---------- */
const VIEC = { yt: 'Đơn ý tưởng chờ xét', cn: 'Đơn công nhận chờ xét cấp Công ty', qd: 'Chờ quyết định công nhận', g1: 'Đã trình cấp trên, chờ kết quả', han: 'Mốc 03 tháng và 12 tháng áp dụng', cham: 'Ý tưởng quá 12 tháng chưa có đơn công nhận', xm: 'Dữ liệu cần xác minh' };
function tongQuan() {
  const c = DL.ds.filter(h => !['NH', 'DV'].includes(h.loai)), dem = f => c.filter(f).length;
  const nam = [...new Set(c.map(h => h.nam))].sort((a, b) => b - a), dl = nam.map(n => { const s = c.filter(h => h.nam === n); return [n, s.length, [1, 2, 3, 4].map(k => s.filter(h => nhomKQ(h) === k).length)]; }), mx = Math.max(...dl.map(d => d[1]));
  const v = Object.keys(VIEC).map(k => [k, DL.viec.filter(x => x.nhom === k)]).filter(x => x[1].length);
  $('#chinh').innerHTML = `<div class="dong gian dau-trang"><div><h1>Tổng quan</h1><p class="phu">${c.length} hồ sơ ý tưởng, sáng kiến, đề tài; ${DL.ds.filter(h => h.loai === 'NH').length} góp ý Ngày hội 2022; ${DL.thu_vien.gc1 + DL.thu_vien.evn} mục thư viện đối chiếu.</p></div>
  <div class="dong"><a class="nut nut-chinh" href="#/xet">Xét đơn mới</a>${nut('them', 'Thêm hồ sơ')}</div></div>
  <div class="so"><a href="#/ho-so?cap=cty&kq=cong_nhan"><b>${dem(h => h.tt.cty === 'cong_nhan')}</b>công nhận cấp Công ty</a><a href="#/ho-so?cap=gc1&kq=cong_nhan"><b>${dem(h => h.tt.gc1 === 'cong_nhan')}</b>công nhận cấp EVNGENCO1</a><a href="#/ho-so?cap=evn&kq=cong_nhan"><b>${dem(h => h.tt.evn === 'cong_nhan')}</b>công nhận cấp EVN</a><a href="#/ho-so?cap=yt&kq=cho_xet"><b>${dem(h => h.tt.yt === 'cho_xet')}</b>ý tưởng chờ xét</a><a href="#/ho-so?kq=khong"><b>${dem(h => h.khong_cn)}</b>từng không được công nhận</a></div>
  ${nhacHan()}<div class="luoi"><section class="the c7"><h2>Việc cần xử lý</h2>${v.map(([k, ds], i) => `<details ${i < 2 ? 'open' : ''}><summary>${VIEC[k]} (${ds.length})</summary><ul class="viec">${ds.map(x => `<li>${mo(x)}<br><small class="phu">${e(x.ma)} · ${e(x.mo_ta)}</small> ${k === 'yt' || k === 'cn' ? nut('xet-ho-so', 'Xét đơn này', { id: x.id, loai: k === 'yt' ? 'trien_khai' : 'cong_nhan' }, 'nho') : ''}</li>`).join('')}</ul></details>`).join('') || '<p class="rong">Không có việc tồn.</p>'}</section>
  <section class="the c5"><h2>Hồ sơ theo năm</h2>${dl.map(([n, t, p]) => `<div class="cot"><span>${n}</span><span class="thanh" role="img" aria-label="Năm ${n}: ${p[0]} công nhận, ${p[1]} đổi mới sáng tạo, ${p[2]} không công nhận, ${p[3]} khác">${p.map((x, i) => x ? `<i class="m${i + 1}" style="width:${x / mx * 100}%" title="${['Công nhận', 'ĐMST/CCHC', 'Không công nhận', 'Chờ xét, xét lại'][i]}: ${x}"></i>` : '').join('')}</span><b>${t}</b></div>`).join('')}
  <div class="chu"><span><i class="m1"></i>Công nhận</span><span><i class="m2"></i>ĐMST/CCHC</span><span><i class="m3"></i>Không công nhận</span><span><i class="m4"></i>Chờ xét, xét lại, chưa rõ</span></div><p class="phu"><small>“Công nhận” tính cả ý tưởng sáng kiến được đồng ý cho thực hiện. Chưa có dữ liệu ý tưởng không công nhận trước năm 2021.</small></p></section></div>`;
}

/* ---------- Hồ sơ ---------- */
function hoSo(q) {
  if (q) Object.assign(locHS, { q: '', loai: '', nam: '', cap: '', kq: '' }, Object.fromEntries(new URLSearchParams(q)));
  const nam = [...new Set(DL.ds.map(h => h.nam))].sort((a, b) => b - a), lc = (o, v) => Object.entries(o).map(([a, b]) => `<option value="${a}" ${a === v ? 'selected' : ''}>${e(b)}</option>`).join('');
  $('#chinh').innerHTML = `<div class="dong gian dau-trang"><h1>Hồ sơ đã và đang xét</h1><div class="dong"><a class="nut" href="/api/xuat.xlsx">Xuất Excel</a>${nut('them', 'Thêm hồ sơ', {}, 'nut-chinh')}</div></div>
  <section class="the"><form class="loc" id="loc"><label>Tìm kiếm<input name="q" value="${e(locHS.q)}" placeholder="Tên, tác giả, số văn bản, mã" type="search"></label><label>Loại<select name="loai"><option value="">Tất cả (trừ Ngày hội)</option>${lc(K.loai, locHS.loai)}</select></label><label>Năm<select name="nam"><option value="">Tất cả</option>${nam.map(n => `<option ${String(n) === locHS.nam ? 'selected' : ''}>${n}</option>`).join('')}</select></label><label>Cấp xét<select name="cap"><option value="">Mọi cấp</option>${lc(K.cap, locHS.cap)}</select></label><label>Kết quả<select name="kq"><option value="">Mọi kết quả</option>${lc(K.ket_qua, locHS.kq)}</select></label></form><div id="ds"></div></section>`;
  veDS();
}
function veDS(tat) {
  const tu = boDau(locHS.q).split(/\s+/).filter(Boolean);
  const r = DL.ds.filter(h => (locHS.loai ? h.loai === locHS.loai : h.loai !== 'NH' || tu.length) && (!locHS.nam || String(h.nam) === locHS.nam) && (!(locHS.cap || locHS.kq) || (locHS.cap ? h.tt[locHS.cap] && (!locHS.kq || h.tt[locHS.cap] === locHS.kq) : Object.values(h.tt).includes(locHS.kq))) && (h._t ??= boDau([h.ten, h.tac_gia, h.ma, h.vb].join(' '))) && tu.every(t => h._t.includes(t)));
  const n = tat ? r.length : 100;
  $('#ds').innerHTML = `<p class="phu">${r.length} hồ sơ</p>` + (r.length ? `<div class="bang"><table><thead><tr><th>Mã</th><th>Tên giải pháp</th><th>Tác giả</th><th>Ý tưởng</th><th>Công ty</th><th>EVNGENCO1</th><th>EVN</th></tr></thead><tbody>${r.slice(0, n).map(h => `<tr><td class="so-hieu">${e(h.ma)}</td><td>${mo(h)}${h.can_xac_minh ? ' <span class="chip k-thieu">Cần xác minh</span>' : ''}</td><td>${mot(h.tac_gia)}</td>${['yt', 'cty', 'gc1', 'evn'].map(c => `<td>${chip(h.tt[c])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>${r.length > n ? nut('het', `Hiện cả ${r.length} hồ sơ`) : ''}` : '<p class="rong">Không có hồ sơ khớp bộ lọc. Bỏ bớt điều kiện hoặc tìm trong Thư viện đối chiếu.</p>');
}
const khoi = (t, v) => v ? `<h3>${t}</h3><div class="dai">${e(v)}</div>` : '';
function hopThoai(dau, than) { const h = $('#hop'); h.innerHTML = `<div class="hop-dau"><div>${dau}</div>${nut('dong', 'Đóng')}</div><div class="hop-than">${than}</div>`; if (!h.open) h.showModal(); h.scrollTop = 0; }
async function moHS(id) {
  const h = await goi('ho_so/' + id), tg = (h.tac_gia || '').split('\n').filter(Boolean), tl = (h.ty_le || '').split('\n').filter(Boolean);
  hopThoai(`<small class="phu">${e(h.ma)} · ${e(K.loai[h.loai])} · ${h.nam}</small><h2 style="margin:2px 0 0">${e(h.ten)}</h2>`, `
  <div class="dong" style="margin-bottom:14px">${['NV', 'DV'].includes(h.loai) && h.co_so ? nut('mo-so', 'Mở sổ điều hành', { id }, 'nut-chinh') : ''}${!['NH', 'DV'].includes(h.loai) ? nut('xet-ho-so', 'Kiểm tra điều kiện', { id, loai: h.loai === 'NV' ? 'nhiem_vu' : h.xet.some(x => x.cap === 'yt' && x.ket_qua === 'cong_nhan') || h.ngay_nop_cn ? 'cong_nhan' : 'trien_khai' }, 'nut-chinh') : ''}${nut('them-xet', 'Ghi kết quả xét', { id })}${nut('sua', 'Sửa hồ sơ', { id })}${nut('xoa', 'Đưa vào thùng rác', { id }, 'nut-do')}</div>
  ${h.can_xac_minh ? `<p class="canh"><b>Cần xác minh:</b> ${e(h.can_xac_minh)}</p>` : ''}
  <div class="hai"><div><h3 style="margin-top:0">Tác giả</h3>${tg.map((t, i) => e(t) + (tl.length === tg.length ? ` (${e(tl[i])}%)` : '')).join('<br>') || '–'}${h.tham_gia ? `<h3>Người tham gia</h3>${mot(h.tham_gia)}` : ''}</div>
  <div><h3 style="margin-top:0">Mốc thời gian</h3>Nộp ý tưởng: ${vn(h.ngay_nop_yt) || '–'}<br>Bắt đầu áp dụng: ${vn(h.ngay_ap_dung) || '–'}<br>Nộp đơn công nhận: ${vn(h.ngay_nop_cn) || '–'}${h.tien_do ? `<br>Tiến độ: ${e(h.tien_do)}` : ''}</div></div>
  <h3>Các lần xét</h3>${h.xet.map(x => `<div class="xet-moc"><div class="dong"><b>${e(K.cap[x.cap])}</b>${chip(x.ket_qua)}<span class="phu">${vn(x.ngay)}</span>${nut('sua-xet', 'Sửa', { id, xet: x.id }, 'nho')}</div>${e(x.van_ban)}${x.y_kien ? `<details><summary>Ý kiến Hội đồng</summary><p class="dai">${e(x.y_kien)}</p></details>` : ''}</div>`).join('') || '<p class="rong">Chưa có lần xét nào.</p>'}
  ${khoi('Hiện trạng', h.thuc_trang)}${khoi('Nội dung giải pháp', h.noi_dung)}${khoi('Khả năng áp dụng', h.doi_tuong)}${khoi('Hiệu quả, lợi ích', h.loi_ich)}${khoi('Ghi chú', h.ghi_chu)}${khoi('Nguồn dữ liệu', h.nguon)}
  ${h.kiem_tra.length ? `<h3>Phiếu kiểm tra đã lưu</h3><ul class="viec">${h.kiem_tra.map(k => `<li>${e(k.luc)} · ${e(LOAIKT[k.loai][0])}: ${chip(k.ket_luan.ma_kl, k.ket_luan.ket_luan)}</li>`).join('')}</ul>` : ''}`);
}
const oNhap = (h, k, t, lop, kieu = 'text', gc = '') => `<label class="${lop}">${t} ${gc ? `<small>${gc}</small>` : ''}${kieu === 'dai' ? `<textarea name="${k}" rows="4">${e(h[k])}</textarea>` : kieu === 'hai' ? `<textarea name="${k}" rows="3">${e(h[k])}</textarea>` : `<input type="${kieu}" name="${k}" value="${e(h[k])}">`}</label>`;
const bieuHS = (h, cn) => oNhap(h, 'ten', 'Tên giải pháp, nhiệm vụ', 'r6', 'hai') + oNhap(h, 'tac_gia', 'Tác giả', 'r4', 'hai', 'mỗi người một dòng') + oNhap(h, 'ty_le', 'Tỷ lệ đóng góp %', 'r2', 'hai', 'cùng thứ tự') + oNhap(h, 'thuc_trang', 'Hiện trạng', 'r3', 'dai') + oNhap(h, 'noi_dung', 'Nội dung giải pháp', 'r3', 'dai') + oNhap(h, 'doi_tuong', 'Khả năng, phạm vi áp dụng', 'r3', 'dai') + oNhap(h, 'loi_ich', 'Hiệu quả, lợi ích', 'r3', 'dai') + oNhap(h, 'ngay_nop_yt', 'Ngày nộp đơn ý tưởng', 'r2', 'date') + (cn ? oNhap(h, 'ngay_ap_dung', 'Ngày bắt đầu áp dụng thử hoặc lần đầu', 'r2', 'date', 'kể cả áp dụng thử') + oNhap(h, 'ngay_nop_cn', 'Ngày nộp đơn công nhận', 'r2', 'date') : '');
const docBieu = f => Object.fromEntries([...new FormData(f)].map(([a, b]) => [a, String(b).replace(/\r/g, '')]));
async function suaHS(id) {
  const h = id ? await goi('ho_so/' + id) : { loai: 'SK', nam: new Date().getFullYear() };
  hopThoai(`<h2 style="margin:0">${id ? 'Sửa hồ sơ ' + e(h.ma) : 'Thêm hồ sơ'}</h2>`, `<form id="f-hs" class="bieu"><label class="r4">Loại<select name="loai">${Object.entries(K.loai).map(([a, b]) => `<option value="${a}" ${a === h.loai ? 'selected' : ''}>${e(b)}</option>`).join('')}</select></label>${oNhap(h, 'nam', 'Năm', 'r2', 'number')}${bieuHS(h, 1)}${oNhap(h, 'tham_gia', 'Người tham gia, hỗ trợ', 'r3', 'hai')}${oNhap(h, 'tien_do', 'Tiến độ', 'r3', 'hai')}${oNhap(h, 'ghi_chu', 'Ghi chú', 'r3', 'hai')}${oNhap(h, 'can_xac_minh', 'Cần xác minh', 'r3', 'hai', 'xóa trắng khi đã xác minh')}<div class="r6"><button class="nut-chinh">Lưu hồ sơ</button></div></form>`);
  $('#f-hs').onsubmit = async ev => { ev.preventDefault(); try { const r = await goi('ho_so', { ...docBieu(ev.target), ...(id ? { id: h.id, sua_luc_cu: h.sua_luc, don_vi: h.don_vi, nguon: h.nguon } : {}) }); await tai(); lamMoi(); await moHS(r.id); bao('Đã lưu hồ sơ'); } catch (x) { bao(x.message, 1); } };
}
async function suaXet(id, xid) {
  const h = await goi('ho_so/' + id), x = h.xet.find(x => x.id === +xid) || { cap: h.loai === 'NV' ? 'gc1' : h.tt?.yt || h.xet.some(x => x.cap === 'yt') ? 'cty' : 'yt', ket_qua: 'cong_nhan' }, lc = (o, v) => Object.entries(o).map(([a, b]) => `<option value="${a}" ${a === v ? 'selected' : ''}>${e(b)}</option>`).join('');
  hopThoai(`<small class="phu">${e(h.ma)} · ${e(h.ten)}</small><h2 style="margin:0">${xid ? 'Sửa' : 'Ghi'} kết quả xét</h2>`, `<form id="f-xet" class="bieu"><label class="r2">Cấp xét<select name="cap">${lc(K.cap, x.cap)}</select></label><label class="r2">Kết quả<select name="ket_qua">${lc(K.ket_qua, x.ket_qua)}</select></label>${oNhap(x, 'ngay', 'Ngày văn bản', 'r2', 'date')}${oNhap(x, 'van_ban', 'Số biên bản, quyết định', 'r6', 'text')}${oNhap(x, 'y_kien', 'Ý kiến Hội đồng, số phiếu, lý do', 'r6', 'dai')}<div class="r6 dong"><button class="nut-chinh">Lưu kết quả</button>${xid ? nut('xoa-xet', 'Xóa lần xét này', { id, xet: xid }, 'nut-do') : ''}</div></form>`);
  $('#f-xet').onsubmit = async ev => { ev.preventDefault(); try { await goi('xet', { ...docBieu(ev.target), ho_so_id: +id, id: +xid || undefined }); await tai(); lamMoi(); await moHS(id); bao('Đã ghi kết quả'); } catch (y) { bao(y.message, 1); } };
}

/* ---------- Xét đơn ---------- */
const moiX = () => ({ loai: 'trien_khai', h: { ngay_nop_yt: '' }, t: { uu_tien: [] }, trung: null, kq: null });
function xetDon() {
  X ||= moiX(); const cho = DL.ds.filter(h => !['NH', 'DV'].includes(h.loai) && (Object.values(h.tt).some(k => ['cho_xet', 'xet_lai', 'chua_ro', 'cho_qd'].includes(k)) || h.ngay_nop_cn && !h.tt.cty || h.tt.yt === 'cong_nhan' && !h.tt.cty && !h.tt.gc1));
  $('#chinh').innerHTML = `<div class="dong gian dau-trang"><div><h1>Xét đơn</h1><p class="phu">Nhập đơn, đọc các hồ sơ gần giống, trả lời tiêu chí. Kết luận là đề xuất, Hội đồng quyết định.</p></div>${nut('moi', 'Làm đơn khác')}</div>
  <section class="the"><div class="buoc"><span>1</span><h2>Đơn cần xét</h2></div><div class="chon">${Object.entries(LOAIKT).map(([a, b]) => `<label><input type="radio" name="loaikt" value="${a}" ${a === X.loai ? 'checked' : ''}>${b[0]}<small class="phu">${b[1]}</small></label>`).join('')}</div>
  <div class="tha" id="tha"><div class="hai"><label>Đọc từ tệp đơn <small>.docx, .pdf có chữ, .txt; kéo thả được</small><input type="file" id="tep" accept=".docx,.pdf,.txt"></label><label>Hoặc chọn hồ sơ đang chờ<select id="chonhs"><option value="">Chọn hồ sơ</option>${cho.map(h => `<option value="${h.id}" ${h.id === X.id ? 'selected' : ''}>${e(h.ma + ' – ' + h.ten.slice(0, 95))}</option>`).join('')}</select></label></div><p id="tep-bao" class="phu" style="margin:8px 0 0">${e(X.tep || 'Tệp chỉ được đọc trên máy này, không gửi ra ngoài.')}</p></div>
  <form id="f-don" class="bieu">${bieuHS(X.h, X.loai === 'cong_nhan')}</form><p style="margin:16px 0 0">${nut('trung', 'Kiểm tra trùng lặp', {}, 'nut-chinh')}</p></section>
  <section class="the"><div class="buoc"><span>2</span><h2>Hồ sơ gần giống</h2></div><div id="kq-trung"></div></section>
  <section class="the"><div class="buoc"><span>3</span><h2>Tiêu chí xét</h2></div><form id="f-tc"></form></section>
  <section class="the"><div class="buoc"><span>4</span><h2>Kết luận đề xuất</h2></div><div id="kq-kl"></div></section><div id="phieu-in"></div>`;
  veTrung(); veTC(); danhGia();
}
function cumChung(a, b) {
  const tach = s => (s || '').split(/[^\p{L}\p{N}]+/u).filter(Boolean), A = tach(a), B = tach(b).map(boDau), ra = [], bo = /^(nha may|thuy dien|dong nai|nha may thuy dien.*|thuy dien dong nai.*|cong ty.*|giai phap|he thong|xay dung)( \d)*$/;
  for (let i = 0; i < A.length;) { let m = 0; for (let j = 0; j < B.length; j++) { let k = 0; while (i + k < A.length && boDau(A[i + k]) === B[j + k]) k++; m = Math.max(m, k); } const c = A.slice(i, i + m).join(' '); if (m > 1 && !bo.test(boDau(c))) ra.push(c); i += Math.max(m, 1); }
  return ra.slice(0, 5);
}
function veTrung() {
  const o = $('#kq-trung'); if (!X.trung) { o.innerHTML = '<p class="rong">Nhập tên và nội dung đơn rồi bấm “Kiểm tra trùng lặp”.</p>'; return; }
  const the = (x, i, nhom) => `<div class="trung"><div class="diem d-${x.muc}"><strong>${MUC[x.muc]}</strong><br>điểm ${Math.round(x.diem * 100)}</div><div>${nhom === 'cty' ? mo(x) : nut('mo-tv', e(x.ten), { nhom, i }, 'lien')}<br><small class="phu">${nhom === 'cty' ? `${e(x.ma)} · ${mot(x.tac_gia)}` : `${e(x.don_vi || 'Chưa rõ đơn vị')} · ${e(x.nam)} · ${e(x.cap)}`}</small>
    <div class="dong" style="gap:6px;margin-top:4px">${nhom === 'cty' ? Object.entries(x.tt).map(([c, k]) => chip(k, `${{ yt: 'Ý tưởng', cty: 'Công ty', gc1: 'EVNGENCO1', evn: 'EVN' }[c]}: ${K.ket_qua[k]}`)).join('') : x.khong_cn ? chip('khong', 'Danh mục ghi: Không') : ''}${x.cung_tg ? `<span class="chip k-luu_y">${x.diem >= .95 ? 'Có thể là chính đơn này, đã có trong hồ sơ' : 'Có chung tác giả'}</span>` : ''}${x.sau_moc ? '<span class="chip">Có sau ngày mốc của đơn</span>' : ''}${x.chi_nam ? '<span class="chip k-luu_y">Chỉ biết năm, xem ngày nộp ở hồ sơ gốc</span>' : ''}</div>${cumChung(X.h.ten, x.ten).length ? `<small class="phu">Cụm từ chung: ${e(cumChung(X.h.ten, x.ten).join('; '))}</small>` : ''}</div></div>`;
  const nhom = (k, t, ghi) => { const d = X.trung[k], a = d.filter(x => x.muc !== 'thap'), b = d.filter(x => x.muc === 'thap'); return `<h3>${t} (${a.length} đáng chú ý)</h3><p class="phu"><small>${ghi}</small></p>${a.map(x => the(x, d.indexOf(x), k)).join('') || '<p class="phu">Không có mục nào ở mức nên đọc trở lên.</p>'}${b.length ? `<details><summary>Xem ${b.length} mục ít giống</summary>${b.map(x => the(x, d.indexOf(x), k)).join('')}</details>` : ''}`; };
  o.innerHTML = `${X.trung.chi_ten ? '<p class="canh">Đơn chưa có nội dung, máy chỉ so theo tên. Bổ sung nội dung giải pháp để kết quả sát hơn.</p>' : ''}<p class="phu">Điểm 0–100 đo mức giống về câu chữ, chỉ để sắp thứ tự cần đọc. Điểm thấp không chứng minh là không trùng.</p>${nhom('cty', 'Hồ sơ của Công ty', 'Gồm cả ý tưởng không được công nhận và góp ý Ngày hội 2022.')}${nhom('gc1', 'Các đơn vị trong EVNGENCO1', 'Thuộc phạm vi xét tính mới theo Điều 35 khoản 2 điểm b.')}${nhom('evn', 'Cổng KHCN EVN, ngoài EVNGENCO1', 'Ngoài phạm vi xét tính mới, nhưng cần xem đã bộc lộ công khai hoặc có thể áp dụng lại. Có mục chưa rõ đơn vị.')}`;
}
function veTC() {
  const t = X.t, cau = c => `<div class="hoi"><fieldset><legend>${e(c.cau)}</legend>${c.goi_y ? `<small class="phu">${e(c.goi_y)}</small>` : ''}<div class="lua">${c.lua.map(([a, b]) => `<label><input type="radio" name="${c.ma}" value="${a}" ${t[c.ma] === a ? 'checked' : ''}>${e(b)}</label>`).join('')}</div><input name="gc_${c.ma}" value="${e(t['gc_' + c.ma])}" placeholder="Ghi chú, căn cứ nhận xét" aria-label="Ghi chú cho: ${e(c.cau)}"><small class="phu">${e(c.can_cu)}</small></fieldset></div>`;
  const o = (k, n, kieu = 'number') => `<label class="r2">${n}<input type="${kieu}" min="0" name="${k}" value="${e(t[k])}"></label>`, hd = o('tong_tv', 'Tổng thành viên có quyền biểu quyết') + o('du_hop', 'Số dự họp, có biểu quyết') + o('dong_y', X.loai === 'nhiem_vu' ? 'Số phiếu đề nghị (từng phiếu từ 70 điểm, không điểm liệt)' : 'Số phiếu đồng ý hợp lệ') + (X.loai === 'cong_nhan' ? o('phieu_khong', 'Số phiếu Không') : '');
  const tich = (k, n) => `<label class="r3" style="font-weight:500"><input type="checkbox" style="width:auto;margin-right:8px" name="${k}" ${t[k] ? 'checked' : ''}>${n}</label>`;
  const hop = tich('da_hop', 'Đã họp Hội đồng') + tich('kiem_phieu', 'Đã kiểm tư cách dự họp, ủy quyền và loại phiếu gửi sau khi phát hành biên bản');
  const them = X.loai === 'trien_khai' ? `<h3>Tác giả</h3><div class="bieu">${tich('dung_dau', 'Có tác giả là người đứng đầu đơn vị')}${tich('la_tv', 'Có tác giả là thành viên Hội đồng')}</div><h3>Ý kiến Hội đồng <small class="phu">(điền sau khi họp)</small></h3><div class="bieu">${o('y_khong', 'Không công nhận')}${o('y_sk', 'Ý tưởng sáng kiến')}${o('y_dm', 'Ý tưởng đổi mới sáng tạo')}${tich('da_hop', 'Đã họp, số ý kiến khớp biên bản')}</div>`
    : X.loai === 'cong_nhan' ? `<h3>Công khai và giải trình</h3><div class="bieu">${o('nhan_don', 'Ngày nhận đơn', 'date')}${o('xong_kt', 'Ngày xong kiểm tra loại trừ', 'date')}<span class="r2"></span>${o('cong_khai_tu', 'Công khai từ ngày', 'date')}${o('cong_khai_den', 'Đến hết ngày', 'date')}<span class="r2"></span>${tich('du_10', 'Đã trừ ngày nghỉ lễ, vẫn đủ 10 ngày làm việc')}${tich('giai_trinh_12', 'Đã có phụ lục giải trình (khi áp dụng quá 12 tháng)')}${tich('dung_dau', 'Có tác giả là người đứng đầu đơn vị')}${tich('giai_trinh_15', 'Tác giả dưới 15%: giải pháp phức tạp, hiệu quả lớn, giải trình nêu rõ đóng góp từng người, đã rà soát và Giám đốc đã xem xét')}${tich('bo_15', 'Không đề nghị công nhận người dưới 15%')}${tich('la_tv', 'Có tác giả là thành viên Hội đồng')}</div><h3>Kết quả họp Hội đồng <small class="phu">(điền sau khi họp)</small></h3><div class="bieu">${hd}${hop}</div>
    <h3>Đề nghị cấp EVNGENCO1</h3><div class="bieu"><label class="r6">Phạm vi áp dụng<select name="pham_vi_g1">${[['', 'Chưa chọn'], ['quan_ly', 'Trực tiếp phục vụ công tác quản lý của EVNGENCO1'], ['hai_dv', 'Áp dụng được từ 02 đơn vị thành viên, ít nhất 01 đơn vị trực thuộc'], ['dac_thu', 'Đặc thù một đơn vị nhưng mang lại lợi ích cho EVNGENCO1'], ['khong', 'Không đáp ứng, chỉ xét cấp Công ty']].map(([a, b]) => `<option value="${a}" ${t.pham_vi_g1 === a ? 'selected' : ''}>${b}</option>`).join('')}</select></label></div><details><summary>Tiêu chí ưu tiên, Điều 38 khoản 10 (đã chọn ${t.uu_tien.length})</summary><div class="bieu">${K.uu_tien.map(([a, b]) => `<label class="r3" style="font-weight:500"><input type="checkbox" style="width:auto;margin-right:8px" data-uu="${a}" ${t.uu_tien.includes(a) ? 'checked' : ''}>${a}) ${e(b)}</label>`).join('')}</div></details>`
      : `<h3>Hội đồng xét duyệt <small class="phu">(điền sau khi họp)</small></h3><div class="bieu">${hd}${hop}<label class="r3">Thành viên phản biện<select name="phan_bien">${[['', 'Chưa họp'], ['dat', 'Dự đủ'], ['khong', 'Vắng']].map(([a, b]) => `<option value="${a}" ${t.phan_bien === a ? 'selected' : ''}>${b}</option>`).join('')}</select></label>${tich('nop_lai', 'Hội đồng yêu cầu cập nhật và đăng ký lại hồ sơ')}</div>`;
  let nh = ''; $('#f-tc').innerHTML = K.cau_hoi[X.loai].map(c => (c.nhom !== nh ? `<h3>${e(nh = c.nhom)}</h3>` : '') + cau(c)).join('') + them;
}
const TICH = ['dung_dau', 'la_tv', 'nop_lai', 'da_hop', 'bo_15'], tomTrung = () => X.trung ? ['cty', 'gc1', 'evn'].flatMap(n => X.trung[n].filter(x => !x.sau_moc).slice(0, 5).map(x => ({ nhom: n, ma: x.ma, ten: x.ten, don_vi: x.don_vi, muc: x.muc, ngay_som: x.ngay_som, diem: x.diem, khong_cn: x.khong_cn }))) : [];
function docTC() {
  const f = $('#f-tc'), t = docBieu(f); t.uu_tien = $$('[data-uu]:checked', f).map(x => x.dataset.uu);
  for (const c of $$('input[type=checkbox][name]', f)) if (c.checked) t[c.name] = TICH.includes(c.name) ? 'co' : 'dat'; else delete t[c.name];
  X.t = t;
}
async function danhGia() {
  const ph = X, r = await goi('danh_gia', { loai: X.loai, ho_so: X.h, tra_loi: X.t, trung: tomTrung(), da_so: !!X.trung }).catch(x => bao(x.message, 1)); if (!r || ph !== X || !$('#kq-kl')) return; X.kq = r;
  const nh = { khong: 0, thieu: 1, luu_y: 2, chua: 3, dat: 4 }, m = [...r.muc].sort((a, b) => nh[a.kq] - nh[b.kq]);
  $('#kq-kl').innerHTML = `<div class="kl k-${r.ma_kl}"><b>${e(r.ket_luan)}</b>${r.chan} tiêu chí chính không đạt · ${r.thieu} mục còn thiếu dữ liệu · ${r.hoan_thien} mục phải hoàn thiện${r.phieu ? `<br><br><strong>Tổng hợp ý kiến đã nhập:</strong> ${e(r.phieu.noi_dung)}` : ''}${r.cap_tren ? `<br><br><strong>Cấp EVNGENCO1:</strong> ${e(r.cap_tren.noi_dung)}` : ''}</div>
  <div class="bang"><table><thead><tr><th>Kết quả</th><th>Tiêu chí</th><th>Diễn giải</th><th>Căn cứ</th></tr></thead><tbody>${m.map(x => `<tr><td>${chip(x.kq, KQM[x.kq])}</td><td>${e(x.cau)}</td><td>${e(x.giai)}</td><td><small class="phu">${e(x.can_cu)}</small></td></tr>`).join('')}</tbody></table></div>
  <div class="dong" style="margin-top:14px">${nut('luu-phieu', X.id ? 'Lưu phiếu kiểm tra' : 'Lưu thành hồ sơ và phiếu', {}, 'nut-chinh')}${nut('in', 'In phiếu')}</div>`;
}
async function luuPhieu() {
  if (!X.trung && !confirm('Chưa kiểm tra trùng lặp. Vẫn lưu phiếu?')) return;
  let h = X.h; const moi = !X.id;
  if (!moi) { const cu = await goi('ho_so/' + X.id); h = { ...cu, ...X.h, id: X.id, sua_luc_cu: X.sua_luc }; }
  const nam = +(h.ngay_nop_yt || h.ngay_nop_cn || '').slice(0, 4) || h.nam || new Date().getFullYear();
  const r = await goi('ho_so', moi ? { ...h, loai: X.loai === 'nhiem_vu' ? 'NV' : 'SK', nam, cho_xet: X.loai !== 'cong_nhan' } : h);
  X.id = r.id; X.sua_luc = (await goi('ho_so/' + r.id)).sua_luc;
  await goi('kiem_tra', { ho_so_id: r.id, loai: X.loai, tra_loi: X.t, trung: tomTrung(), da_so: !!X.trung }); await tai(); bao(moi ? 'Đã tạo hồ sơ và lưu phiếu' : 'Đã lưu phiếu kiểm tra'); xetDon();
}
function inPhieu() {
  const r = X.kq, t = tomTrung().filter(x => x.muc !== 'thap');
  $('#phieu-in').innerHTML = `<p>CÔNG TY THỦY ĐIỆN ĐỒNG NAI<br><b>PHÒNG KỸ THUẬT VÀ AN TOÀN</b></p><h1>PHIẾU KIỂM TRA ĐIỀU KIỆN<br>${e(LOAIKT[X.loai][0].toUpperCase())}</h1><p><b>Tên:</b> ${e(X.h.ten)}</p><p><b>Tác giả:</b> ${mot(X.h.tac_gia)}</p><p><b>Kết luận đề xuất:</b> ${e(r.ket_luan)}.${r.phieu ? ` Tổng hợp ý kiến đã nhập: ${e(r.phieu.noi_dung)}` : ''}${r.cap_tren ? ` Cấp EVNGENCO1: ${e(r.cap_tren.noi_dung)}` : ''}</p>
  <h3>1. Hồ sơ gần giống cần đối chiếu</h3>${X.trung ? t.length ? `<table><tr><th>Mức</th><th>Hồ sơ</th><th>Tên</th></tr>${t.map(x => `<tr><td>${MUC[x.muc]}</td><td>${e(x.ma)}${x.don_vi ? '<br>' + e(x.don_vi) : ''}</td><td>${e(x.ten)}</td></tr>`).join('')}</table>` : '<p>Không có hồ sơ ở mức nên đọc trở lên trong dữ liệu hiện có.</p>' : '<p>Chưa kiểm tra trùng lặp.</p>'}
  <h3>2. Kết quả theo tiêu chí</h3><table><tr><th>Tiêu chí</th><th>Kết quả</th><th>Diễn giải</th><th>Căn cứ</th></tr>${r.muc.map(x => `<tr><td>${e(x.cau)}</td><td>${KQM[x.kq]}</td><td>${e(x.giai)}</td><td>${e(x.can_cu)}</td></tr>`).join('')}</table><p><i>In ngày ${vn(new Date().toLocaleDateString('sv'))}. Phiếu phục vụ chuẩn bị họp, không thay kết luận của Hội đồng. Mức giống chỉ đo về câu chữ.</i></p>`;
  window.print();
}
async function xetHS(id, loai) { const h = await goi('ho_so/' + id), k = h.kiem_tra.find(x => x.loai === (loai || 'trien_khai')); X = moiX(); X.loai = loai || (h.loai === 'NV' ? 'nhiem_vu' : 'trien_khai'); X.id = h.id; X.sua_luc = h.sua_luc; for (const c of ['ten', 'tac_gia', 'ty_le', 'thuc_trang', 'noi_dung', 'doi_tuong', 'loi_ich', 'ngay_nop_yt', 'ngay_ap_dung', 'ngay_nop_cn']) X.h[c] = h[c] || ''; if (k) X.t = { uu_tien: [], ...k.tra_loi }; X.tep = `Đang xét hồ sơ ${h.ma}${k ? ', đã nạp lại phiếu lưu lúc ' + k.luc : ''}.`; $('#hop').close(); if (location.hash === '#/xet') xetDon(); else location.hash = '#/xet'; await kiemTrung(); }
async function kiemTrung() { if (!(X.h.ten || '').trim()) return bao('Nhập tên giải pháp trước khi kiểm tra.', 1); const ph = X, r = await goi('trung', { ho_so: X.h, bo_id: X.id, loai: X.loai }); if (ph !== X) return; X.trung = r; if ($('#kq-trung')) { veTrung(); danhGia(); } }
async function docTep(f) {
  if (!f) return; if (f.size > 40e6) return bao('Tệp lớn hơn 40 MB.', 1); $('#tep-bao').textContent = 'Đang đọc ' + f.name + '…';
  try {
    const b = await new Promise((ok, ko) => { const r = new FileReader(); r.onload = () => ok(r.result.split(',')[1] || ''); r.onerror = () => ko(new Error('Không đọc được tệp.')); r.readAsDataURL(f); });
    const r = await goi('doc_don', { ten: f.name, tep: b }), l = X.loai; X = moiX(); X.loai = l;
    for (const c of ['ten', 'tac_gia', 'ty_le', 'thuc_trang', 'noi_dung', 'doi_tuong', 'loi_ich']) X.h[c] = r[c] || ''; X.h[l === 'cong_nhan' ? 'ngay_nop_cn' : 'ngay_nop_yt'] = r.ngay_nop || '';
    const th = [['ten', 'tên'], ['tac_gia', 'tác giả'], ['ty_le', 'tỷ lệ'], ['thuc_trang', 'hiện trạng'], ['noi_dung', 'nội dung'], ['loi_ich', 'hiệu quả']].filter(([k]) => !r[k]).map(x => x[1]);
    X.tep = r.it_chu ? `${f.name}: tệp gần như không có chữ (bản quét). Nhập tay các ô bên dưới.` : `Đã đọc ${f.name}. ${th.length ? 'Chưa tách được: ' + th.join(', ') + '. ' : ''}Đối chiếu lại các ô với đơn gốc, nhất là ngày và tỷ lệ.`; xetDon(); if (X.h.ten) await kiemTrung();
  } catch (x) { $('#tep-bao') && ($('#tep-bao').textContent = x.message); bao(x.message, 1); }
}

/* ---------- Thư viện, căn cứ, dữ liệu ---------- */
let tvT = { q: '', nhom: 'gc1', trang: 1 }, tvDS = [];
function thuVien() { $('#chinh').innerHTML = `<div class="dau-trang"><h1>Thư viện đối chiếu</h1><p class="phu">Sáng kiến, đề tài của các đơn vị khác: danh mục EVNGENCO1 (đến 23/7/2025) và dữ liệu đã tải từ cổng KHCN EVN. Dùng để kiểm tra tính mới, không sửa tại đây.</p></div><section class="the"><form class="loc" id="loc-tv" style="grid-template-columns:3fr 1fr"><label>Tìm kiếm<input type="search" name="q" value="${e(tvT.q)}" placeholder="Từ khóa, đơn vị, tác giả, năm"></label><label>Phạm vi<select name="nhom">${[['gc1', 'Trong EVNGENCO1'], ['evn', 'Ngoài EVNGENCO1'], ['', 'Tất cả']].map(([a, b]) => `<option value="${a}" ${a === tvT.nhom ? 'selected' : ''}>${b}</option>`).join('')}</select></label></form><div id="ds-tv"></div></section>`; veTV(); }
async function veTV() { const y = { ...tvT }, r = await goi('thu_vien?' + new URLSearchParams(tvT)); if (!$('#ds-tv') || y.q !== tvT.q || y.nhom !== tvT.nhom) return; tvDS = r.ds; const sl = Math.ceil(r.tong / 50); $('#ds-tv').innerHTML = `<p class="phu">${r.tong} mục</p>${r.tong ? `<div class="bang"><table><thead><tr><th>Tên</th><th>Đơn vị</th><th>Năm</th><th>Cấp</th></tr></thead><tbody>${r.ds.map((x, i) => `<tr><td>${nut('mo-tv', e(x.ten), { i }, 'lien')}</td><td>${e(x.don_vi)}</td><td class="so-hieu">${e(x.nam)}</td><td>${e(x.cap)}</td></tr>`).join('')}</tbody></table></div><div class="dong" style="margin-top:12px">${tvT.trang > 1 ? nut('tv-trang', 'Trang trước', { d: -1 }) : ''}<span>Trang ${tvT.trang}/${sl}</span>${tvT.trang < sl ? nut('tv-trang', 'Trang sau', { d: 1 }) : ''}</div>` : '<p class="rong">Không có mục khớp từ khóa.</p>'}`; }
function moTV(x) { hopThoai(`<small class="phu">${e(x.don_vi || 'Chưa rõ đơn vị')} · ${e(x.nam)} · ${e(x.cap)}</small><h2 style="margin:2px 0 0">${e(x.ten)}</h2>`, `${khoi('Tác giả', x.tac_gia)}${khoi('Kết quả ghi trong danh mục', x.ket_qua)}${khoi('Văn bản, mã', x.van_ban)}${khoi('Nội dung tóm tắt', x.noi_dung) || '<p class="phu">Nguồn không có nội dung tóm tắt.</p>'}${khoi('Nguồn', x.nguon)}`); }
function canCu() {
  $('#chinh').innerHTML = `<div class="dau-trang"><h1>Căn cứ và cách dùng</h1></div><div class="luoi"><section class="the c6"><h2>Văn bản đang áp dụng</h2><ul><li><b>418/QĐ-EVNGENCO1</b> ngày 28/9/2026, hiệu lực từ 13/10/2026: quản lý hoạt động KHCN, đổi mới sáng tạo trong EVNGENCO1.</li><li><b>634/QĐ-TĐĐN</b> ngày 27/11/2026: Hướng dẫn HD-KT-08 lần 05 của Công ty.</li></ul><p class="canh">Dự thảo HD-KT-08 lần 06 (25/12/2026) chưa ban hành nên chưa đưa vào tiêu chí. Khi văn bản thay đổi phải cập nhật tệp <code>tieu_chi.py</code>.</p><p><b>Điểm hai văn bản ghi khác nhau:</b> tỷ lệ phiếu để đề xuất xét cấp cao hơn ghi 3/4 trong mẫu của HD-KT-08 và 2/3 trong Phụ lục V của Quy định 418. Trang này chỉ kiểm tỷ lệ 2/3 của Điều 7 và Điều 36.</p></section>
  <section class="the c6"><h2>Quy trình một đơn</h2><ol><li>Vào <b>Xét đơn</b>, chọn loại đơn, đưa tệp vào và đối chiếu lại các ô.</li><li>Bấm <b>Kiểm tra trùng lặp</b>, mở các hồ sơ gần giống để đọc nội dung và lý do Hội đồng đã kết luận.</li><li>Trả lời tiêu chí, ghi căn cứ nhận xét. Xem kết luận đề xuất, lưu và in phiếu.</li><li>Sau khi họp, mở hồ sơ và bấm <b>Ghi kết quả xét</b>: cấp, kết quả, số văn bản, lý do.</li><li>Khi giải pháp bắt đầu áp dụng, bấm <b>Sửa hồ sơ</b> và nhập <b>Ngày bắt đầu áp dụng</b> để trang nhắc mốc 03 tháng và 12 tháng.</li></ol></section>
  <section class="the c12"><h2>Sổ điều hành</h2><ul><li>Sổ chỉ theo dõi việc đang chạy và hồ sơ còn nghĩa vụ. Hạn tự tính khi đã nhập ngày gốc; hạn theo văn bản giao thì nhập tay, trang ưu tiên hạn nhập tay.</li><li>Căn cứ “QĐ 418” đang có hiệu lực. Căn cứ “Dự thảo lần 06” là quy định của Công ty chưa ban hành, chỉ dùng để nhắc việc nội bộ. Hồ sơ có Hội đồng lập trước 13/10/2026 chọn “Chuyển tiếp theo Quy chế 37”.</li><li>Mọi số tiền chưa gồm thuế GTGT, trừ ô ghi rõ thuế. Số đã cấp, đã chi lấy theo xác nhận của P. TCKT.</li><li>Trang không quyết định mức thưởng, thù lao, gia hạn hay cấp vốn; chỉ ghi kết quả và cảnh báo khi vượt khung.</li><li><b>Kế hoạch năm:</b> mỗi hoạt động một dòng, nối với hồ sơ nếu có. Bấm <b>Xuất bảng đăng ký</b> để lấy hai bảng theo Phần 1 Phụ lục III QĐ 418. Việc chưa xong bấm <b>Chuyển sang</b> năm sau.</li><li><b>Hội đồng, đợt họp:</b> khai Hội đồng một lần, chọn Hội đồng trong đợt họp, ghi người dự và số phiếu. Trang kiểm 2/3 người dự, 2/3 tán thành, người trùng tác giả.</li><li><b>Nghiệm thu, dừng, tài sản, áp dụng:</b> ghi trong trang của từng hồ sơ. Trang nhắc tài liệu còn thiếu; Hội đồng và người có thẩm quyền quyết định.</li><li><b>Khen thưởng:</b> chọn đúng loại để kiểm trần theo Điều 49 QĐ 418. Khen thành tích chung từ quỹ của Công ty chọn “Thành tích chung trong năm”, trang không áp trần.</li></ul></section>
  ${Object.entries(K.cau_hoi).map(([a, ds]) => `<section class="the c12"><h2>${LOAIKT[a][0]}</h2><div class="bang"><table><thead><tr><th>Nhóm</th><th>Tiêu chí người xét trả lời</th><th>Nếu không đạt</th><th>Căn cứ</th></tr></thead><tbody>${ds.map(c => `<tr><td>${e(c.nhom)}</td><td>${e(c.cau)}</td><td>${{ chan: 'Chưa đủ điều kiện', ra_soat: 'Chưa được lập Hội đồng' }[c.tac_dong] || 'Hoàn thiện hồ sơ'}</td><td><small>${e(c.can_cu)}</small></td></tr>`).join('')}</tbody></table></div></section>`).join('')}</div>`;
}
async function duLieu() {
  const r = await goi('sao_luu'); $('#chinh').innerHTML = `<div class="dong gian dau-trang"><div><h1>Dữ liệu</h1><p class="phu">Dữ liệu nằm trên máy này. Nạp ban đầu lúc ${e(DL.nap_luc)} từ sổ theo dõi, biên bản và danh mục.</p></div><div class="dong"><a class="nut" href="/api/xuat.xlsx">Xuất Excel</a>${nut('sao-luu', 'Sao lưu ngay', {}, 'nut-chinh')}</div></div><div class="luoi"><section class="the c6"><h2>Bản sao lưu</h2><p class="phu">Tự sao lưu lần mở đầu tiên trong ngày, giữ 20 bản tự động gần nhất. Thư mục: ${e(r.thu_muc)}</p><p class="phu">Khôi phục: đóng trang web, chép bản sao lưu đè lên <code>du_lieu\\sangkien.db</code>.</p><ul class="viec">${r.ds.map(x => `<li>${e(x.ten)} <span class="phu">${x.kb} KB</span></li>`).join('') || '<li class="rong">Chưa có bản nào.</li>'}</ul></section><section class="the c6"><h2>Thùng rác</h2><ul class="viec">${r.da_xoa.map(h => `<li>${e(h.ma)} – ${e(h.ten)} ${nut('khoi-phuc', 'Khôi phục', { id: h.id }, 'nho')}</li>`).join('') || '<li class="rong">Trống.</li>'}</ul></section><section class="the c12"><h2>Thay đổi gần đây</h2><div class="bang"><table><thead><tr><th>Lúc</th><th>Việc</th><th>Hồ sơ</th></tr></thead><tbody>${r.nhat_ky.map(n => `<tr><td class="so-hieu">${e(n.luc)}</td><td>${e(n.viec)}</td><td>${e(n.ma)}</td></tr>`).join('') || '<tr><td colspan="3">Chưa có thay đổi.</td></tr>'}</tbody></table></div></section></div>`;
}

/* ---------- Điều phối ---------- */
function lamMoi(moi) {
  const [d, q] = location.hash.replace(/^#/, '').split('?'), t = { '/xet': xetDon, '/so': soDH, '/ho-so': () => hoSo(moi && q), '/thu-vien': thuVien, '/can-cu': canCu, '/du-lieu': duLieu }[d] || tongQuan;
  $$('nav a').forEach(a => { const o = a.getAttribute('href') === '#' + (d || '/'); a.classList.toggle('dang', o); o ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'); });
  Promise.resolve(t()).catch(x => bao(x.message, 1)); if (moi) scrollTo(0, 0);
}
const VIECLAM = {
  ...VIEC_DH,
  mo: d => moHS(d.id), dong: () => $('#hop').close(), them: () => suaHS(), sua: d => suaHS(d.id), het: () => veDS(1), 'them-xet': d => suaXet(d.id), 'sua-xet': d => suaXet(d.id, d.xet), 'xet-ho-so': d => xetHS(d.id, d.loai), trung: kiemTrung, in: inPhieu, 'luu-phieu': luuPhieu,
  moi: () => { if ((X.h.ten || '') && !confirm('Bỏ nội dung đang nhập để làm đơn khác?')) return; X = null; xetDon(); }, 'mo-tv': d => moTV(d.nhom ? X.trung[d.nhom][d.i] : tvDS[d.i]), 'tv-trang': d => { tvT.trang += +d.d; veTV(); },
  xoa: async d => { if (!confirm('Đưa hồ sơ này vào thùng rác? Có thể khôi phục ở trang Dữ liệu.')) return; await goi('xoa', { id: +d.id }); await tai(); $('#hop').close(); lamMoi(); bao('Đã đưa vào thùng rác'); },
  'khoi-phuc': async d => { await goi('khoi_phuc', { id: +d.id }); await tai(); lamMoi(); bao('Đã khôi phục'); }, 'xoa-xet': async d => { if (!confirm('Xóa lần xét này? Nội dung cũ vẫn lưu trong nhật ký.')) return; await goi('xoa_xet', { id: +d.xet }); await tai(); lamMoi(); moHS(d.id); }, 'sao-luu': async () => { await goi('sao_luu', {}); lamMoi(); bao('Đã sao lưu'); }
};
document.addEventListener('click', async ev => { const b = ev.target.closest('[data-viec]'); if (!b) return; b.disabled = true; try { await VIECLAM[b.dataset.viec](b.dataset); } catch (x) { bao(x.message, 1); } finally { b.disabled = false; } });
document.addEventListener('input', ev => {
  const f = ev.target.form; if (!f) return; clearTimeout(hen);
  if (f.id === 'loc') { Object.assign(locHS, docBieu(f)); hen = setTimeout(veDS, 150); }
  if (f.id === 'loc-tv') { tvT = { ...docBieu(f), trang: 1 }; hen = setTimeout(veTV, 250); }
  if (f.id === 'f-don') { Object.assign(X.h, docBieu(f)); hen = setTimeout(danhGia, 350); }
  if (f.id === 'f-tc') { docTC(); hen = setTimeout(danhGia, 250); }
});
document.addEventListener('submit', ev => { if (['loc', 'loc-tv', 'f-don', 'f-tc', 'loc-thuong', 'loc-thulao', 'loc-kh', 'loc-sl'].includes(ev.target.id)) ev.preventDefault(); });
document.addEventListener('change', ev => { const t = ev.target; if (t.name === 'loaikt') { X.loai = t.value; X.t = { uu_tien: [] }; xetDon(); if (X.trung) kiemTrung().catch(x => bao(x.message, 1)); } if (t.id === 'tep') docTep(t.files[0]); if (t.id === 'chonhs' && t.value) xetHS(t.value, X.loai).catch(x => bao(x.message, 1)); });
for (const s of ['dragover', 'dragleave', 'drop']) document.addEventListener(s, ev => { ev.preventDefault(); const o = $('#tha'); if (!o) return; o.classList.toggle('tren', s === 'dragover'); if (s === 'drop') docTep(ev.dataTransfer.files[0]); });
addEventListener('hashchange', () => { if (DL) lamMoi(1); });
(async () => { try { K = await goi('khoi_dong'); await tai(); lamMoi(1); } catch (x) { $('#chinh').innerHTML = `<p class="canh">${e(x.message)}</p>`; } })();
