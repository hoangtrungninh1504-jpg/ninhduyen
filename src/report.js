const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const vnd = (n) => (n == null ? '–' : `${Math.round(n).toLocaleString('vi-VN')}đ`);
const href = (u) => (/^https?:\/\//i.test(u ?? '') ? esc(u) : '#');
const table = (head, rows) =>
  `<div class="scroll"><table><tr>${head.map((h) => `<th>${h}</th>`).join('')}</tr>${rows.map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join('')}</tr>`).join('')}</table></div>`;
const STATUS = { ok: 'Đủ', partial: 'Lấy được một phần', blocked: 'Bị chặn, chưa có dữ liệu', empty: 'Không có kết quả', error: 'Lỗi' };
const range = (r) => (r ? `${vnd(r.min)} – ${vnd(r.max)}, trung vị ${vnd(r.median)} (${r.n} mức giá)` : 'Chưa có dữ liệu');

export function renderReport(r) {
  const stat = (n, l) => `<div class="stat"><b>${n}</b>${l}</div>`;
  return `<!DOCTYPE html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Báo cáo: ${esc(r.keywords[0])}</title><style>
body{font:16px/1.55 system-ui,sans-serif;max-width:1000px;margin:auto;padding:24px 16px;color:#1c2430;background:#fff}
h1{font-size:28px;margin-bottom:4px}h2{font-size:20px;margin-top:36px}.muted{color:#5b6675}
.stats{display:flex;flex-wrap:wrap;gap:12px 36px;margin:20px 0}.stat b{display:block;font-size:30px;line-height:1.2}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}td,th{text-align:left;padding:8px;border-bottom:1px solid #dde2e8;vertical-align:top}
a{color:#0b5cad}</style>
<h1>${esc(r.keywords[0])}</h1><p class="muted">Thị trường ${esc(r.country)}, ngày ${r.date}. Từ khóa: ${r.keywords.map(esc).join(', ')}</p>
<div class="stats">${stat(r.ads.length, 'quảng cáo đúng sản phẩm')}${stat(r.pages.length, 'page đang quảng cáo')}${stat(r.longRunning.length, 'quảng cáo chạy từ 90 ngày')}</div>
${r.meta.status === 'ok' ? '' : `<p><b>Quảng cáo chưa đủ:</b> mới lấy được ${r.meta.searches.map((s) => `${s.got}/${s.total ?? '?'} cho "${esc(s.keyword)}"`).join(', ')}. Các số trên là mức tối thiểu.</p>`}
<h2>Tiềm năng</h2>${table(['Tiêu chí', 'Nhận định', 'Căn cứ'], r.signals.map((s) => [s.name, `<b>${s.level}</b>`, s.evidence]))}
<p class="muted">Đây là nhận định từ dữ liệu công khai, không phải dự báo doanh số.</p>
<h2>Giá</h2><p>Trong quảng cáo: ${range(r.adPrice)}</p>
<p class="muted">Giá quảng cáo được dò tự động từ nội dung nên vẫn có thể lẫn giá sản phẩm khác, hãy xem câu trích.${r.minPrice ? ` Đã bỏ số dưới ${vnd(r.minPrice)}.` : ''}</p>
${r.offers.length ? table(['Giá', 'Page', 'Câu trích'], r.offers.map((o) => [vnd(o.price), `<a href="${href(o.url)}">${esc(o.page)}</a>`, esc(o.quote)])) : ''}
<h2>Độ phủ: page đang quảng cáo</h2>${table(['Page', 'Số quảng cáo', 'Lượt thích', 'Chạy sớm nhất'], r.pages.slice(0, 30).map((p) => [esc(p.name), p.ads, p.likes?.toLocaleString('vi-VN') ?? '–', p.oldest ?? '–']))}
<h2>Tất cả quảng cáo</h2>${table(['Page', 'Bắt đầu', 'Loại', 'Nội dung'], [...r.ads].sort((a, b) => (a.start ?? '').localeCompare(b.start ?? '')).map((a) => [`<a href="${href(a.url)}">${esc(a.page)}</a>`, a.start ?? '–', a.media, esc(a.text.slice(0, 220))]))}
<h2>Dữ liệu đã đủ chưa?</h2>${table(['Nguồn', 'Tình trạng', 'Chi tiết'], [
    ['Facebook Ad Library', STATUS[r.meta.status], r.meta.searches.map((s) => `${esc(s.keyword)}: ${s.got}/${s.total ?? '?'}`).join('<br>') + `<br>Đã quét trọn trang đầu của ${r.meta.pagesDone}/${r.meta.pagesTotal} page bán hàng${r.meta.stopped ? `<br>Dừng vì: ${esc(r.meta.stopped)}` : ''}`],
    ['Website người bán, Shopee, Lazada, TikTok, Google', 'Chưa tích hợp', 'Sẽ thêm ở các bước sau'],
  ])}</html>`;
}
