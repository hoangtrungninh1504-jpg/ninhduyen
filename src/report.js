import { bar, esc, num, page } from './ui.js';

const vnd = (n) => (n == null ? '–' : `${num(n)}đ`);
const short = (n) => (n >= 1e6 ? `${(n / 1e6).toLocaleString('vi-VN', { maximumFractionDigits: 1 })} triệu` : vnd(n));
const href = (u) => (/^https?:\/\//i.test(u ?? '') ? esc(u) : '#');
const date = (d) => (d ? d.split('-').reverse().join('/') : '–');
const link = (url, text) => `<a href="${href(url)}" target="_blank" rel="noopener noreferrer">${text}</a>`;

const STATUS = {
  ok: ['good', '✓ Đã lấy đủ'], partial: ['warn', '! Dữ liệu chưa đủ'],
  blocked: ['bad', '✕ Chưa lấy được dữ liệu'], empty: ['soft', 'Không có quảng cáo nào khớp'],
};
const LEVEL = {
  'tích cực': ['good', '▲'], 'trung bình': ['warn', '●'], 'chưa rõ': ['soft', '●'],
  thấp: ['good', '▼'], cao: ['bad', '▲'], 'chưa đủ dữ liệu': ['soft', '?'],
};

/** Một câu tóm tắt dùng chung cho báo cáo, dòng lệnh và giao diện. */
export function summary(r) {
  const m = r.meta;
  const kw = m.searches.map((s) => `${s.got}/${s.total ?? '?'} "${s.keyword}"`).join(', ');
  const full = m.pages.filter((p) => p.complete).length;
  const head = m.status === 'ok' ? 'Đã lấy đủ số quảng cáo Meta công bố' : m.status === 'blocked' ? 'CHƯA LẤY ĐƯỢC DỮ LIỆU, không có nghĩa là không có quảng cáo'
    : m.status === 'empty' ? 'Meta không có quảng cáo nào khớp' : 'CHƯA ĐỦ, các số là mức tối thiểu';
  return `${head}. Theo từ khóa: ${kw}. Page bán hàng đọc xong: ${full}/${m.pages.length}.${m.stopped ? ` Dừng vì: ${m.stopped}.` : ''}`;
}

const CSS = `
header{background:var(--card);border-bottom:1px solid var(--line);padding:24px 0 20px}
.top{display:flex;flex-wrap:wrap;gap:8px 24px;justify-content:space-between;align-items:baseline}
nav{position:sticky;top:0;z-index:2;background:var(--card);border-bottom:1px solid var(--line)}
nav .wrap{display:flex;gap:22px;overflow-x:auto}nav a{padding:11px 0;color:var(--ink);text-decoration:none;white-space:nowrap;font-weight:500}nav a:hover{color:var(--link)}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:16px 0;margin:20px 0}
.kpis div{padding:0 20px;border-left:1px solid var(--line)}.kpis div:first-child{padding-left:0;border:0}
.kpis small{font-size:16px;font-weight:500}.kpis b{display:block;font-size:32px;line-height:1.2;font-weight:650}
.two{display:grid;grid-template-columns:1fr 1fr;gap:16px}.two section{margin:0;min-width:0}
.cover>div{display:grid;grid-template-columns:minmax(0,2fr) 3fr minmax(48px,auto);gap:16px;align-items:center;padding:5px 0}
.sig td:first-child{font-weight:600}.sig td{min-width:110px}
.pages td:nth-child(2){min-width:130px;width:26%;vertical-align:middle}
.tools{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:8px}.tools input{flex:1 1 220px;min-width:0}
.ad{display:grid;grid-template-columns:1fr auto;gap:4px 20px;padding:14px 0;border-top:1px solid var(--line)}
.ad p{grid-column:1/-1;max-width:85ch;overflow-wrap:anywhere;white-space:pre-line}.ad .cut{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;white-space:normal}
.ad button{padding:2px 0;border:0;background:none;color:var(--link);font-weight:500;justify-self:start}
summary{cursor:pointer;color:var(--link);padding:8px 0}
@media(max-width:760px){.two{grid-template-columns:1fr}.kpis{grid-template-columns:1fr 1fr}.kpis div:nth-child(odd){padding-left:0;border:0}.cover>div{grid-template-columns:1fr auto;gap:4px 12px}.cover .track{grid-column:1/-1;grid-row:2}.sig thead{display:none}.sig tr{display:block;padding:10px 0;border-bottom:1px solid var(--line)}.sig tr:last-child{border:0}.sig td{display:inline-block;padding:0 12px 4px 0;border:0;min-width:0}.sig td:last-child{display:block}.ad{grid-template-columns:1fr}}
@media print{nav,.tools,.ad button{display:none}body{background:#fff}section{break-inside:avoid-page}#quang-cao{break-inside:auto}}`;

const SCRIPT = `
const list=document.getElementById('list'),ads=[...list.children],q=document.getElementById('q'),type=document.getElementById('type'),sort=document.getElementById('sort'),count=document.getElementById('count'),none=document.getElementById('none');
const norm=s=>s.normalize('NFKC').toLowerCase();for(const a of ads)a.hay=norm(a.textContent);
function draw(){const t=norm(q.value.trim());let n=0;for(const a of ads){const ok=(!t||a.hay.includes(t))&&(!type.value||a.dataset.type===type.value);a.hidden=!ok;n+=ok}
const s=sort.value;list.append(...[...ads].sort((x,y)=>s==='page'?x.dataset.page.localeCompare(y.dataset.page,'vi'):(s==='new'?-1:1)*(x.dataset.start||'9').localeCompare(y.dataset.start||'9')));
count.textContent=n+'/'+ads.length+' quảng cáo';none.hidden=n>0}
for(const c of [q,type,sort])c.addEventListener('input',draw);
list.addEventListener('click',e=>{if(e.target.tagName!=='BUTTON')return;const p=e.target.previousElementSibling,open=p.classList.toggle('cut');e.target.textContent=open?'Xem hết nội dung':'Thu gọn';e.target.setAttribute('aria-expanded',!open)});
for(const a of ads){const p=a.querySelector('p'),b=a.querySelector('button');if(p&&b&&p.scrollHeight<=p.clientHeight+2)b.hidden=true}
draw();`;

export function renderReport(r) {
  const m = r.meta;
  const at = new Date(`${r.date}T00:00:00Z`);
  const age = (d) => (d ? Math.max(0, Math.floor((at - new Date(d)) / 864e5)) : null);
  const least = m.status === 'partial' ? '<small>từ </small>' : ''; // chưa đủ dữ liệu thì chỉ là mức tối thiểu
  const [tone, label] = STATUS[m.status] ?? ['bad', 'Lỗi'];
  const buckets = [['Dưới 30 ngày', 0, 30], ['30–89 ngày', 30, 90], ['90–179 ngày', 90, 180], ['180–364 ngày', 180, 365], ['Từ 1 năm', 365, Infinity]]
    .map(([name, lo, hi]) => [name, r.ads.filter((a) => a.start && age(a.start) >= lo && age(a.start) < hi).length]);
  const topAge = Math.max(...buckets.map((b) => b[1]));
  const topPage = r.pages[0]?.ads ?? 0;
  const pageRow = (p) => `<tr><td>${p.id ? link(`https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=${encodeURIComponent(r.country)}&search_type=page&view_all_page_id=${encodeURIComponent(p.id)}`, esc(p.name)) : esc(p.name)}</td><td>${bar(p.ads, topPage)}</td><td class="n">${p.ads}</td><td class="n">${num(p.likes)}</td><td class="n">${p.oldest ? `${num(age(p.oldest))} ngày` : '–'}</td></tr>`;
  const pageTable = (ps) => `<div class="scroll"><table class="pages"><thead><tr><th>Page</th><th><span class="soft">So sánh</span></th><th class="n">Quảng cáo</th><th class="n">Lượt thích</th><th class="n">Chạy lâu nhất</th></tr></thead><tbody>${ps.map(pageRow).join('')}</tbody></table></div>`;
  const unread = m.pages.filter((p) => !p.complete);
  const ads = [...r.ads].sort((a, b) => (a.start ?? '9').localeCompare(b.start ?? '9'));
  const kind = (a) => (a.media === 'video' ? 'Video' : 'Ảnh');

  return page(`Báo cáo: ${r.keywords[0]}`, CSS, `
<header><div class="wrap"><div class="top"><h1>${esc(r.keywords[0][0].toUpperCase() + r.keywords[0].slice(1))}</h1><span class="state ${tone}">${label}</span></div>
<p class="soft">Quảng cáo Facebook và Instagram đang chạy, thị trường ${esc(r.country)}, ngày ${date(r.date)}</p></div></header>
<nav aria-label="Các phần báo cáo"><div class="wrap"><a href="#tong-quan">Tổng quan</a><a href="#page">Page quảng cáo</a><a href="#gia">Giá</a><a href="#quang-cao">Quảng cáo</a><a href="#du-lieu">Dữ liệu</a></div></nav>
<main class="wrap">
<div class="kpis" id="tong-quan">
<div><b>${least}${r.ads.length}</b>quảng cáo đúng sản phẩm</div>
<div><b>${least}${r.pages.length}</b>page đang quảng cáo</div>
<div><b>${least}${r.longRunning.length}</b>quảng cáo đã chạy từ 90 ngày</div>
<div><b>${r.adPrice ? short(r.adPrice.median) : '–'}</b>${r.adPrice ? `giá trung vị, từ ${r.adPrice.n} mức giá` : 'chưa thấy giá trong quảng cáo'}</div></div>

<section><h2>Đánh giá tiềm năng</h2><p class="soft">Nhận định từ dữ liệu công khai, không phải dự báo doanh số.</p>
<div class="scroll"><table class="sig"><thead><tr><th>Tiêu chí</th><th>Nhận định</th><th>Căn cứ</th></tr></thead><tbody>${r.signals.map((s) => {
    const [t, icon] = LEVEL[s.level] ?? ['soft', '●'];
    return `<tr><td>${esc(s.name)}</td><td><span class="state ${t}">${icon} ${esc(s.level[0].toUpperCase() + s.level.slice(1))}</span></td><td>${esc(s.evidence)}</td></tr>`;
  }).join('')}</tbody></table></div></section>

<div class="two">
<section><h2>Đã đọc được bao nhiêu?</h2><p class="soft">Số quảng cáo đã lấy trên tổng Meta công bố cho từng từ khóa.</p>
<div class="cover">${m.searches.map((s) => `<div><span>${esc(s.keyword)}</span>${bar(s.got, s.total ?? 0)}<b class="n">${s.total === null ? 'chưa rõ' : `${s.got}/${s.total}`}</b></div>`).join('')}</div>
${m.stopped ? `<p class="small" style="margin-top:14px">Lượt quét dừng vì: ${esc(m.stopped.toLowerCase())}. Chạy lại để lấy tiếp phần thiếu.</p>` : ''}</section>
<section><h2>Quảng cáo đã chạy bao lâu?</h2><p class="soft">Tính trên ${r.ads.length} quảng cáo đã lấy${m.status === 'ok' ? '' : '. Cách quét dễ gặp quảng cáo cũ hơn, nên tỷ lệ này có thể lệch'}.</p>
<div class="cover">${buckets.map(([name, n]) => `<div><span>${name}</span>${bar(n, topAge)}<b class="n">${n}</b></div>`).join('')}</div></section></div>

<section id="page"><h2>Ai đang quảng cáo?</h2><p class="soft">Xếp theo số quảng cáo đúng sản phẩm. Bấm tên page để xem toàn bộ quảng cáo của họ trên Facebook.</p>
${r.pages.length ? pageTable(r.pages.slice(0, 10)) : '<p>Chưa thấy page nào.</p>'}
${r.pages.length > 10 ? `<details><summary>Xem ${r.pages.length - 10} page còn lại</summary>${pageTable(r.pages.slice(10))}</details>` : ''}</section>

<section id="gia"><h2>Giá trong quảng cáo</h2>
${r.adPrice ? `<p class="soft">Từ ${vnd(r.adPrice.min)} đến ${vnd(r.adPrice.max)}. ${r.adPrice.n < 10 ? 'Còn quá ít mức giá để kết luận mặt bằng chung. ' : ''}Giá được dò tự động, hãy đối chiếu câu trích.</p>
<div class="scroll"><table><thead><tr><th>Giá</th><th>Page</th><th>Câu trích</th></tr></thead><tbody>${[...r.offers].sort((a, b) => a.price - b.price).map((o) => `<tr><td style="white-space:nowrap"><b>${vnd(o.price)}</b></td><td>${link(o.url, esc(o.page))}</td><td>“${esc(o.quote)}”</td></tr>`).join('')}</tbody></table></div>`
    : `<p class="soft">Chưa quảng cáo nào ghi giá rõ ràng${r.minPrice ? ` từ ${vnd(r.minPrice)} trở lên` : ''}. Với hàng giá trị lớn, người bán thường yêu cầu nhắn tin để báo giá.</p>`}</section>

<section id="quang-cao"><h2>Danh sách quảng cáo</h2>
<div class="tools"><input id="q" type="search" placeholder="Tìm theo page hoặc nội dung" aria-label="Tìm quảng cáo"><select id="type" aria-label="Loại quảng cáo"><option value="">Mọi loại</option><option>Video</option><option>Ảnh</option></select><select id="sort" aria-label="Sắp xếp"><option value="old">Chạy lâu nhất trước</option><option value="new">Mới nhất trước</option><option value="page">Theo tên page</option></select><span id="count" class="soft small" role="status"></span></div>
<div id="list">${ads.map((a) => `<article class="ad" data-type="${kind(a)}" data-start="${esc(a.start)}" data-page="${esc(a.page)}"><h3>${esc(a.page)}</h3><span class="soft small">${kind(a)}, ${a.start ? `chạy ${num(age(a.start))} ngày (từ ${date(a.start)})` : 'chưa rõ ngày chạy'}. ${link(a.url, 'Mở trên Facebook')}</span><p class="cut">${esc(a.text.trim()) || 'Không có nội dung chữ'}</p><button type="button" aria-expanded="false">Xem hết nội dung</button></article>`).join('')}</div>
<p id="none" hidden>Không có quảng cáo nào khớp bộ lọc.</p></section>

<section id="du-lieu"><h2>Dữ liệu và giới hạn</h2><p class="soft">${esc(summary(r))}</p>
<table><tbody><tr><td>Từ khóa đã tìm</td><td>${r.keywords.map(esc).join(', ')}</td></tr>
${m.related?.length ? `<tr><td>Từ khóa liên quan tự tìm</td><td>${m.related.map(esc).join(', ')}</td></tr>` : ''}
<tr><td>Đã tích hợp</td><td>Thư viện quảng cáo Meta (Facebook, Instagram)</td></tr>
<tr><td>Chưa tích hợp</td><td>Website người bán, Shopee, Lazada, TikTok, Google. Vì vậy chưa có đánh giá khách hàng và thông số.</td></tr></tbody></table>
${unread.length ? `<details><summary>${unread.length} page chưa đọc hết quảng cáo</summary><p>${unread.map((p) => `${esc(p.page)} (${p.total === null ? 'chưa mở được' : `${p.got}/${p.total}`})`).join(', ')}</p></details>` : ''}
${r.unsure.length ? `<details><summary>${r.unsure.length} quảng cáo chưa xác định, không tính vào các số trên</summary><p class="soft">Meta trả về cho từ khóa này nhưng phần chữ không nhắc rõ sản phẩm, có thể sản phẩm chỉ nằm trong ảnh hoặc video.</p><div class="scroll"><table><tbody>${r.unsure.map((a) => `<tr><td>${link(a.url, esc(a.page))}</td><td>${esc(a.text.slice(0, 160)) || '–'}</td></tr>`).join('')}</tbody></table></div></details>` : ''}</section>
</main><script>${SCRIPT}</script>`);
}
