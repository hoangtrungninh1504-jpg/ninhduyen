import { page } from './ui.js';

const CSS = `
body{height:100vh;height:100dvh;display:grid;grid-template-columns:216px minmax(0,1fr);overflow:hidden}
#side{background:var(--card);border-right:1px solid var(--line);padding:20px 12px;display:flex;flex-direction:column;gap:4px}
#side b{font-size:17px;padding:0 10px 16px}#side a{padding:9px 10px;border-radius:6px;color:var(--ink);text-decoration:none;font-weight:500;display:flex;justify-content:space-between;gap:8px}
#side a:hover{background:var(--track)}#side a[aria-current]{background:var(--track);color:var(--link);font-weight:650}#side p{margin-top:auto;padding:0 10px}
#main{overflow:auto;padding:28px 28px 40px}#main.flush{padding:0;overflow:hidden}.view{max-width:1080px;margin:auto}.view h1{margin-bottom:4px}
#main.flush .view{max-width:none;height:100%;display:flex;flex-direction:column}iframe{border:0;flex:1;width:100%;background:var(--plane)}.crumb{padding:10px 20px;background:var(--card);border-bottom:1px solid var(--line)}
label{display:block;font-weight:600;margin:0 0 4px}form{display:grid;grid-template-columns:minmax(0,1fr) 92px 150px 92px auto;gap:12px;align-items:end}form input{width:100%}form .soft{grid-column:1/-1}
.phases{display:grid;grid-template-columns:repeat(4,1fr);gap:0;margin:18px 0 6px}.phases div{padding:0 16px;border-left:1px solid var(--line)}.phases div:first-child{padding-left:0;border:0}
.phases b{display:block;font-size:24px;line-height:1.3}.phases .track{margin-top:8px}
.head{display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;justify-content:space-between}
.steps td:first-child{width:42%}.steps td:nth-child(3){width:20%;vertical-align:middle}.steps tr[data-kind=related] td:first-child,.steps tr[data-kind=inside] td:first-child{padding-left:20px}
.split{display:grid;grid-template-columns:330px minmax(0,1fr);gap:16px;align-items:start;margin-top:16px}.split section{margin:0}
.plist{padding:6px}.plist input{width:100%;margin-bottom:6px}.plist div{max-height:calc(100vh - 220px);overflow:auto}
.plist button{display:grid;grid-template-columns:1fr auto;gap:0 10px;width:100%;text-align:left;background:none;border:0;color:var(--ink);font-weight:500;padding:9px 10px;border-radius:6px}.plist button:hover{background:var(--track)}.plist button[aria-pressed=true]{background:var(--track);box-shadow:inset 0 0 0 1px var(--accent)}.plist small{grid-column:1/-1;font-weight:400;color:var(--soft)}
.facts{display:flex;flex-wrap:wrap;gap:8px 32px;margin:14px 0}.facts b{display:block;font-size:20px}
.ad{padding:14px 0;border-top:1px solid var(--line)}.ad p{white-space:pre-line;overflow-wrap:anywhere;margin:4px 0;max-width:80ch}
pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:240px;overflow:auto;font:13px/1.5 ui-monospace,Consolas,monospace;margin:0}summary{cursor:pointer;color:var(--link);padding:10px 0 0}
#demo{grid-column:1/-1;background:var(--track);padding:8px 20px;border-bottom:1px solid var(--line)}body.demo{grid-template-rows:auto minmax(0,1fr)}
@media(max-width:860px){body{grid-template-columns:minmax(0,1fr);grid-template-rows:auto minmax(0,1fr)}body.demo{grid-template-rows:auto auto minmax(0,1fr)}#side{flex-direction:row;padding:8px;overflow-x:auto;border-right:0;border-bottom:1px solid var(--line)}#side b,#side p{display:none}#side a{white-space:nowrap}#main{padding:20px 16px}
form{grid-template-columns:1fr 1fr}form>div:first-child,form button{grid-column:1/-1}.phases{grid-template-columns:1fr 1fr;gap:16px 0}.phases div:nth-child(odd){padding-left:0;border:0}.split{grid-template-columns:minmax(0,1fr)}.plist div{max-height:260px}.steps td:nth-child(3),.steps th:nth-child(3){display:none}}`;

/* Chạy trong trình duyệt. Chỉ dùng textContent cho dữ liệu lấy từ quảng cáo. */
function client() {
  const $ = (s) => document.querySelector(s);
  const el = (tag, props = {}, ...kids) => {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) k in e && k !== 'list' ? (e[k] = v) : e.setAttribute(k, v);
    e.append(...kids.filter((x) => x != null));
    return e;
  };
  const json = { 'content-type': 'application/json' };
  const get = async (u) => { const r = await fetch(u); if (!r.ok) throw new Error(await r.text()); return r.json(); };
  const post = (u, d) => fetch(u, { method: 'POST', headers: json, body: JSON.stringify(d) });
  const n = (x) => (x == null ? '–' : x.toLocaleString('vi-VN'));
  const track = (a, b) => { const i = el('i'); i.style.width = `${b ? Math.min(100, (100 * a) / b) : 0}%`; return el('span', { className: 'track' }, i); };
  const days = (d, at) => Math.max(0, Math.floor((new Date(at) - new Date(d)) / 864e5));
  const table = (cls, heads, rows) => el('div', { className: 'scroll' }, el('table', { className: cls }, el('thead', {}, el('tr', {}, ...heads.map(([t, c]) => el('th', { className: c ?? '' }, t)))), el('tbody', {}, ...rows)));
  const STATUS = { ok: ['good', '✓ Đủ'], partial: ['warn', '! Chưa đủ'], blocked: ['bad', '✕ Bị chặn'], empty: ['soft', 'Không có quảng cáo'] };
  const STEP = { run: ['', '● Đang quét'], done: ['good', '✓ Xong'], part: ['warn', '! Một phần'], retry: ['warn', '↻ Sẽ thử lại'], fail: ['bad', '✕ Chưa đọc được'], wait: ['soft', 'Đang chờ'], more: ['warn', '! Đọc tiếp sau'] };
  const KIND = { main: 'Từ khóa chính', related: 'Từ khóa liên quan', page: 'Page', inside: 'Trong page lớn', slice: 'Chia nhỏ từ khóa' };
  let job = null, reports = null, timer = 0, filter = 'all';

  const nav = () => {
    const [v] = location.hash.slice(2).split('/');
    for (const a of document.querySelectorAll('#side a')) a.hash.slice(2) === (v || 'quet') || (v === 'xem' && a.hash === '#/bao-cao') ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current');
  };
  const show = (flush, ...kids) => { $('#main').className = flush ? 'flush' : ''; $('#main').replaceChildren(el('div', { className: 'view' }, ...kids)); };
  const error = (e) => show(false, el('h1', {}, 'Không tải được'), el('p', { className: 'bad' }, `${e.message}. Kiểm tra cửa sổ terminal của app còn chạy không.`));

  /* ---- Quét ---- */
  function scanView() {
    const field = (id, label, attrs) => el('div', {}, el('label', { htmlFor: id }, label), el('input', { id, ...attrs }));
    const form = el('form', {},
      field('k', 'Từ khóa sản phẩm', { required: true, value: 'máy rửa bát công nghiệp, máy rửa chén công nghiệp' }),
      field('c', 'Quốc gia', { required: true, value: 'VN', maxLength: 2, pattern: '[A-Za-z]{2}' }),
      field('p', 'Bỏ giá dưới (đ)', { type: 'number', min: 0, value: '5000000' }),
      field('m', 'Số phút', { type: 'number', min: 0, max: 180, required: true, value: '20' }),
      el('button', { id: 'go' }, 'Bắt đầu quét'),
      el('p', { className: 'soft small' }, 'Nhập các cách gọi khác nhau, cách nhau bằng dấu phẩy. App tự tìm thêm từ khóa liên quan. Đặt 0 phút để chỉ dựng báo cáo từ dữ liệu đã lưu.'));
    form.onsubmit = async (e) => {
      e.preventDefault(); $('#go').disabled = true;
      const r = await post('/api/job', { keywords: $('#k').value, country: $('#c').value, minPrice: $('#p').value, minutes: $('#m').value }).catch(() => null);
      if (!r?.ok) { $('#live').replaceChildren(el('p', { className: 'bad' }, r ? await r.text() : 'Không kết nối được với app.')); $('#go').disabled = false; return; }
      poll();
    };
    show(false, el('h1', {}, 'Quét sản phẩm'), el('p', { className: 'soft' }, 'Từ khóa tìm ra page bán hàng, rồi app đọc quảng cáo của từng page.'), el('section', {}, form), el('section', { id: 'live' }));
    drawJob();
  }

  function drawJob() {
    const box = $('#live'); if (!box || !job) return;
    $('#go').disabled = job.running;
    const p = job.progress, steps = p?.steps ?? [];
    if (!job.running && !job.id && !job.error) return box.replaceChildren(el('h2', {}, 'Tiến độ'), el('p', { className: 'soft' }, 'Chưa có lượt quét nào. Bấm Bắt đầu quét để xem từng nhánh chạy ở đây.'));
    const left = p ? Math.max(0, Math.ceil((p.deadline - Date.now()) / 6e4)) : 0;
    const head = el('div', { className: 'head' }, el('div', {},
      el('h2', {}, job.error ? 'Lượt quét gặp lỗi' : job.running ? (job.stopping ? 'Đang dừng' : 'Đang quét') : 'Đã quét xong'),
      el('p', { className: job.error ? 'bad' : 'soft', role: 'status' }, job.error ?? (job.running ? (p ? `${p.current}. Còn tối đa ${left} phút.` : 'Đang khởi động') : job.logs.at(-1) ?? ''))),
    job.running ? el('button', { className: 'alt', disabled: job.stopping, onclick: () => { post('/api/stop', {}); job.stopping = true; drawJob(); } }, 'Dừng và xem phần đã lấy')
      : job.id ? el('button', { onclick: () => { location.hash = `#/xem/${job.id}`; } }, 'Mở báo cáo') : null);
    const phases = el('div', { className: 'phases' }, ...['main', 'related', 'page', 'inside'].map((k) => {
      const s = steps.filter((x) => x.kind === k), d = s.filter((x) => x.state === 'done' || x.state === 'fail').length;
      return el('div', {}, KIND[k], el('b', {}, `${d}/${s.length}`), track(d, s.length));
    }));
    const pick = el('select', { ariaLabel: 'Lọc bước quét', onchange: (e) => { filter = e.target.value; drawJob(); } }, ...[['all', 'Mọi bước'], ...Object.entries(KIND)].map(([v, t]) => el('option', { value: v, selected: v === filter }, t)));
    const rows = steps.filter((s) => filter === 'all' || s.kind === filter).map((s) => {
      const [c, t] = STEP[s.state === 'done' && s.got < s.total ? 'part' : s.state === 'wait' && s.got ? 'more' : s.state];
      return el('tr', { 'data-kind': s.kind }, el('td', {}, s.label, s.kind === 'inside' || s.kind === 'slice' ? el('span', { className: 'soft small' }, ` ${s.name}`) : null), el('td', { className: 'soft', style: 'white-space:nowrap' }, KIND[s.kind]), el('td', {}, track(s.got ?? 0, s.total ?? 0)), el('td', { className: 'n' }, s.total == null ? '–' : `${s.got}/${s.total}`), el('td', { className: `state ${c}` }, t));
    });
    const old = box.querySelector('details'), log = el('details', { open: old?.open ?? false }, el('summary', {}, 'Nhật ký chi tiết'), el('pre', {}, job.logs.join('\n')));
    box.replaceChildren(head, phases, p ? el('p', { className: 'soft' }, `${p.ads} quảng cáo khớp từ khóa cho tới lúc này.`) : null, steps.length ? el('div', { className: 'head', style: 'margin-top:16px' }, el('h3', {}, 'Từng bước'), pick) : null,
      steps.length ? table('steps', [['Nhánh'], ['Loại'], ['Đã đọc'], ['Quảng cáo', 'n'], ['Trạng thái']], rows) : null, job.logs.length ? log : null);
  }

  async function poll() {
    clearTimeout(timer);
    try {
      const was = job?.running; job = await get('/api/job');
      $('#busy').textContent = job.running ? '●' : ''; $('#busy').title = job.running ? 'Đang quét' : '';
      if (was && !job.running) reports = null;
      const open = document.activeElement?.tagName === 'SELECT'; if (!open) drawJob();
      if (job.running) timer = setTimeout(poll, 1500);
    } catch { timer = setTimeout(poll, 4000); }
  }

  /* ---- Page bán hàng ---- */
  const list = async () => (reports ??= await get('/api/reports'));
  async function pagesView(id, pageId) {
    const all = await list();
    if (!all.length) return show(false, el('h1', {}, 'Page bán hàng'), el('p', { className: 'soft' }, 'Chưa có dữ liệu. Hãy quét một sản phẩm trước.'));
    const r = await get(`/api/reports/${id ?? all[0].id}`);
    const sel = el('select', { ariaLabel: 'Chọn báo cáo', onchange: (e) => { location.hash = `#/page/${e.target.value}`; } }, ...all.map((x) => el('option', { value: x.id, selected: x.id === r.id }, `${x.keywords[0]}, ${new Date(x.time).toLocaleString('vi-VN', { dateStyle: 'short', timeStyle: 'short' })}`)));
    const q = el('input', { type: 'search', placeholder: 'Tìm page', ariaLabel: 'Tìm page' }), box = el('div'), detail = el('section');
    const pick = (p) => {
      for (const b of box.children) b.setAttribute('aria-pressed', b.dataset.id === p.id);
      const ads = r.ads.filter((a) => a.pageId === p.id).sort((a, b) => (a.start ?? '9').localeCompare(b.start ?? '9'));
      detail.replaceChildren(el('div', { className: 'head' }, el('h2', {}, p.name), el('a', { href: `https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=${r.country}&search_type=page&view_all_page_id=${encodeURIComponent(p.id)}`, target: '_blank', rel: 'noopener noreferrer' }, 'Xem trên Facebook')),
        el('div', { className: 'facts' }, el('div', {}, el('b', {}, n(p.ads)), 'quảng cáo sản phẩm này'), p.total != null ? el('div', {}, el('b', {}, n(p.total)), 'quảng cáo cả page') : null, el('div', {}, el('b', {}, n(p.likes)), 'lượt thích'), p.oldest ? el('div', {}, el('b', {}, `${n(days(p.oldest, r.date))} ngày`), 'chạy lâu nhất') : null),
        ...ads.map((a) => el('article', { className: 'ad' }, el('div', { className: 'head' }, el('span', { className: 'soft small' }, `${a.media === 'video' ? 'Video' : 'Ảnh'}${a.start ? `, chạy ${n(days(a.start, r.date))} ngày` : ''}`), el('a', { className: 'small', href: a.url, target: '_blank', rel: 'noopener noreferrer' }, 'Mở quảng cáo')), el('p', {}, a.text || 'Không có nội dung chữ'))));
    };
    const draw = () => {
      const t = q.value.trim().toLowerCase();
      box.replaceChildren(...r.pages.filter((p) => p.name.toLowerCase().includes(t)).map((p) => el('button', { type: 'button', 'data-id': p.id, onclick: () => pick(p) }, p.name, el('b', {}, n(p.ads)), el('small', {}, p.oldest ? `chạy ${n(days(p.oldest, r.date))} ngày` : 'chưa rõ ngày chạy'))));
    };
    q.oninput = draw; draw();
    show(false, el('div', { className: 'head' }, el('div', {}, el('h1', {}, 'Page bán hàng'), el('p', { className: 'soft' }, `${r.pages.length} page đang quảng cáo sản phẩm này. Chọn một page để đọc quảng cáo của họ.`)), sel), el('div', { className: 'split' }, el('section', { className: 'plist' }, q, box), detail));
    const first = r.pages.find((p) => p.id === pageId) ?? r.pages[0];
    first ? pick(first) : detail.replaceChildren(el('p', { className: 'soft' }, 'Báo cáo này chưa có page nào.'));
  }

  /* ---- Báo cáo ---- */
  async function reportsView() {
    const all = await list();
    show(false, el('h1', {}, 'Báo cáo'), el('p', { className: 'soft' }, 'Mỗi lượt quét tạo một báo cáo. Chạy lại cùng từ khóa để bổ sung phần còn thiếu.'),
      el('section', {}, all.length ? table('', [['Sản phẩm'], ['Thời gian'], ['Quảng cáo', 'n'], ['Page', 'n'], ['Dữ liệu']], all.map((r) => {
        const [c, t] = STATUS[r.status] ?? ['soft', r.status];
        return el('tr', {}, el('td', {}, el('a', { href: `#/xem/${r.id}` }, r.keywords.join(', '))), el('td', { style: 'white-space:nowrap' }, new Date(r.time).toLocaleString('vi-VN', { dateStyle: 'short', timeStyle: 'short' })), el('td', { className: 'n' }, n(r.ads)), el('td', { className: 'n' }, n(r.pages)), el('td', { className: `state ${c}` }, t));
      })) : el('p', { className: 'soft' }, 'Chưa có báo cáo nào.')));
  }
  function reportView(id) {
    const f = el('iframe', { title: 'Báo cáo' });
    if (window.DEMO_REPORT) f.srcdoc = window.DEMO_REPORT; else f.src = `/bao-cao/${id}`;
    show(true, el('div', { className: 'crumb head' }, el('a', { href: '#/bao-cao' }, '← Tất cả báo cáo'), el('a', { href: `#/page/${id}` }, 'Xem theo page')), f);
  }

  const route = async () => {
    nav();
    const [v, id] = location.hash.slice(2).split('/');
    try { await (v === 'page' ? pagesView(id) : v === 'bao-cao' ? reportsView() : v === 'xem' ? reportView(id) : scanView()); } catch (e) { error(e); }
  };
  addEventListener('hashchange', route);
  route(); poll();
}

const body = (extra = '', demo = '') => `${demo}<nav id="side" aria-label="Chính"><b>Nghiên cứu sản phẩm</b><a href="#/quet">Quét sản phẩm <span id="busy" class="good"></span></a><a href="#/page">Page bán hàng</a><a href="#/bao-cao">Báo cáo</a><p class="soft small">Dữ liệu lưu trên máy này</p></nav><main id="main"></main>${extra}<script>(${client})()</script>`;

export const APP = page('Nghiên cứu sản phẩm', CSS, body());

/** Bản dùng thử trong một file: cùng giao diện, dữ liệu của một báo cáo thật, không gọi mạng. */
export function demoPage({ item, report, html }) {
  const data = JSON.stringify({ item, report, html }).replace(/</g, '\\u003c');
  const mock = `<script>(()=>{const D=${data};window.DEMO_REPORT=D.html;
const idle={running:false,logs:[],id:null,progress:null,error:null,stopping:false};let start=0,stop=0;const S=D.report.steps,order=['main','related','page','inside','slice'],seq=S.filter(s=>order.includes(s.kind)).sort((a,b)=>order.indexOf(a.kind)-order.indexOf(b.kind)),T=700;
const job=()=>{if(!start)return idle;const i=Math.floor(((stop||Date.now())-start)/T),end=stop||i>=seq.length;
return{...idle,running:!end,id:end?D.item.id:null,logs:[...seq.slice(0,i).filter(s=>s.total!=null).map(s=>s.label+' ['+s.name+']: '+s.got+'/'+s.total),...(end?['Mô phỏng xong. Báo cáo dùng dữ liệu của lượt quét thật.']:[])],progress:{current:seq[Math.min(i,seq.length-1)]?.label??'',deadline:start+20*6e4,ads:Math.round(D.report.ads.length*Math.min(1,i/seq.length)),steps:seq.map((s,x)=>x<i?s:{...s,state:x===i&&!end?'run':'wait',got:null,total:null})}}};
window.fetch=async(u,o)=>{const ok=x=>new Response(JSON.stringify(x),{status:200});if(o?.method==='POST'){if(u==='/api/job'){start=Date.now();stop=0}else stop=Date.now();return ok({})}return ok(u==='/api/job'?job():u==='/api/reports'?[D.item]:D.report)}})()</script>`;
  return page('Nghiên cứu sản phẩm, bản dùng thử', CSS, body(mock, '<p id="demo" class="small">Bản dùng thử: số liệu là của một lượt quét thật, còn phần quét chỉ mô phỏng nhanh, không gọi Facebook.</p>')).replace('<body>', '<body class="demo">');
}
