import { ICONS, LOGO, icon, page } from './ui.js';
import { REGIONS, searchCost } from './sources/youtube.js';

const CSS = `
body{height:100vh;height:100dvh;display:grid;grid-template-columns:224px minmax(0,1fr);overflow:hidden}
#side{background:var(--card);border-right:1px solid var(--line);padding:10px;display:flex;flex-direction:column;gap:4px;overflow:auto}
.brand{display:flex;align-items:center;gap:10px;padding:8px 8px 20px}.brand span{display:grid;place-items:center;width:34px;height:34px;flex:none;border-radius:8px;background:#fff;border:1px solid var(--line)}.brand img{width:24px}.brand b{display:block;line-height:1.3}.brand small{color:var(--mute)}
#side nav a{display:flex;align-items:center;gap:12px;padding:9px 12px;border-radius:6px;color:var(--soft);text-decoration:none;font-weight:500}#side nav a .ic{color:var(--mute)}#side nav a:hover{background:var(--hover);color:var(--ink)}
#side nav a[aria-current]{background:var(--hover);color:var(--ink);box-shadow:inset 2px 0 0 var(--accent)}#side nav a[aria-current] .ic{color:var(--accent)}
.grow{margin-top:auto}#theme{border:0;justify-content:flex-start;gap:12px;color:var(--soft);background:none}#mini{border:1px solid var(--line);border-radius:6px;padding:10px 12px;display:grid;gap:6px;color:inherit;text-decoration:none}
#mini.on{border-color:var(--accent);background:color-mix(in srgb,var(--accent) 7%,transparent)}
#main{overflow:auto;padding:20px 24px 36px}#main.flush{padding:0;overflow:hidden}.view{max-width:1240px;margin:auto;display:grid;gap:14px}.view>*{min-width:0}
#main.flush .view{max-width:none;height:100%;gap:0;grid-template-rows:auto minmax(0,1fr)}iframe{border:0;width:100%;height:100%}.crumb{padding:10px 20px;background:var(--card);border-bottom:1px solid var(--line)}
.head{display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;justify-content:space-between}.acts{display:flex;flex-wrap:wrap;gap:8px}.t2{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:14px;align-items:start}.t2>*{min-width:0}
label{display:block;font-size:12.5px;font-weight:600;color:var(--soft);margin-bottom:4px}form{display:grid;grid-template-columns:minmax(0,1fr) 80px 136px 84px auto;gap:12px;align-items:end}form input{width:100%}form p{grid-column:1/-1}
.plan{display:flex;flex-wrap:wrap;gap:8px 10px;align-items:center;padding:12px 16px;border-top:1px solid var(--line)}.plan label{display:flex;gap:8px;align-items:center;margin:0;font-size:14px;color:var(--ink)}.plan input[type=checkbox]{width:16px;height:16px;accent-color:var(--fill)}.plan input[type=number]{width:80px}.changes p{padding:9px 16px;border-top:1px solid var(--line)}
.phases{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}.phase{padding:14px 16px;display:grid;gap:8px}.phase div{display:flex;align-items:center;gap:8px;font-weight:600}.phase .ic{color:var(--c)}.phase .pill{margin-left:auto;font-size:12.5px}.phase b{font-size:26px;line-height:1.1;color:var(--c)}.phase b small{font-size:15px;color:var(--mute);font-weight:500}.phase.now{border-color:var(--c)}
.box{max-height:430px;overflow:auto}.box thead th{position:sticky;top:0;z-index:1}.steps td:nth-child(2){width:26%;min-width:90px}.steps .sub{color:var(--mute);font-size:12.5px;display:block}
.log{font-size:12.5px;padding:10px 16px;display:grid;gap:5px}.log p{overflow-wrap:anywhere}
.split{display:grid;grid-template-columns:330px minmax(0,1fr);gap:14px;align-items:start}.plist{padding:8px}.plist input{width:100%;margin-bottom:6px}.plist>div{max-height:calc(100vh - 190px);overflow:auto}
.plist button{display:grid;grid-template-columns:1fr auto;gap:0 10px;width:100%;text-align:left;background:none;border:0;font-weight:500;padding:9px 10px;border-radius:6px;cursor:pointer}.plist button:hover{background:var(--hover)}.plist button[aria-pressed=true]{background:color-mix(in srgb,var(--page) var(--tint),transparent);box-shadow:inset 2px 0 0 var(--page)}.plist small{grid-column:1/-1;color:var(--mute)}
.facts{display:flex;flex-wrap:wrap;gap:10px 34px;padding:14px 16px;border-bottom:1px solid var(--line);color:var(--soft)}.facts b{display:block;font-size:22px;line-height:1.2;color:var(--c,var(--ink))}
.ad{padding:12px 16px;border-top:1px solid var(--line)}.ad:first-of-type{border-top:0}.ad>p{white-space:pre-line;overflow-wrap:anywhere;margin-top:4px;max-width:90ch}
.ads td:nth-child(2) p{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;max-width:70ch;overflow-wrap:anywhere}.ads td:first-child{width:26%;font-weight:500}.tools{display:flex;flex-wrap:wrap;gap:10px;align-items:center;padding:12px 16px;border-bottom:1px solid var(--line)}.tools input{flex:1 1 220px;min-width:0}
.sig>div{display:grid;gap:2px;padding:11px 16px;border-top:1px solid var(--line)}.sig>div:first-child{border-top:0}.sig .head{gap:4px 12px}
.tt{grid-template-columns:minmax(0,3fr) minmax(0,3fr) 120px auto}.tt .check{grid-column:1/-1;display:flex;gap:8px;align-items:center;margin:0;font-size:14px;font-weight:500;color:var(--ink)}.tt .check input{width:16px;height:16px;accent-color:var(--fill)}#tlive:empty,#terr:empty,#err:empty{display:none}.vids td:nth-child(1){width:auto;font-weight:400}.vids td:first-child p{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere;max-width:70ch}.vids td:nth-child(2) p{max-width:none}.plist button small.bad{color:var(--bad)}
.yt{grid-template-columns:minmax(0,1fr) 190px 140px 110px auto}.yt select,.key input{width:100%}.yt>p{grid-column:1/-1}.key{grid-template-columns:minmax(0,1fr) auto}.key>p{grid-column:1/-1}.key p:empty,#ylive:empty,#yerr:empty{display:none}details>.key{border-top:1px solid var(--line)}
.past{max-width:320px}.tabs{display:flex;flex-wrap:wrap;gap:8px}.tabs [aria-pressed=true]{border-color:var(--accent);color:var(--accent)}.vid{display:flex;gap:12px;align-items:center}.vid img{border-radius:4px;object-fit:cover;background:var(--hover);flex:none}.vid a{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere}.ads.yvids td:first-child{width:44%}.topics .acts{flex-wrap:nowrap;justify-content:flex-end}
.empty{padding:44px 20px;text-align:center;display:grid;gap:14px;justify-items:center;color:var(--soft)}
#demo{grid-column:1/-1;background:var(--card);padding:7px 20px;border-bottom:1px solid var(--line)}body.demo{grid-template-rows:auto minmax(0,1fr)}
@media(max-width:1050px){.t2{grid-template-columns:minmax(0,1fr)}}
@media(max-width:860px){body{grid-template-columns:minmax(0,1fr);grid-template-rows:minmax(0,1fr) auto}body.demo{grid-template-rows:auto minmax(0,1fr) auto}#side{order:3;flex-direction:row;justify-content:space-around;gap:0;padding:4px;border:0;border-top:1px solid var(--line)}.brand,.grow,#theme,#mini{display:none}#side nav a{flex-direction:column;gap:2px;padding:6px 4px;font-size:11.5px}#side nav a[aria-current]{box-shadow:inset 0 2px 0 var(--accent)}
#main{padding:16px 14px 28px}form,.tt{grid-template-columns:1fr 1fr 1fr}.yt{grid-template-columns:repeat(2,minmax(0,1fr))}.yt>div:nth-of-type(2){grid-column:1/-1}.key{grid-template-columns:minmax(0,1fr)}.past{max-width:100%}.tt>div{grid-column:1/-1}.vids td:nth-child(2){display:inline-block!important}form>div:first-child,form .btn{grid-column:1/-1}.stats,.phases{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.phase{padding:12px}.phase .pill{display:none}.stat{grid-template-columns:1fr;gap:6px;padding:12px}.stat>span{grid-row:auto;width:34px;height:34px}.stat b{font-size:24px}.split{grid-template-columns:minmax(0,1fr)}.plist>div{max-height:240px}
.bars>div{grid-template-columns:1fr auto;gap:4px 12px}.bars .track{grid-column:1/-1;grid-row:2}.steps th:nth-child(2),.steps td:nth-child(2){display:none}.ads thead{display:none}.ads tr{display:block;padding:10px 0;border-bottom:1px solid var(--line)}.ads td{display:inline-block;border:0;padding:2px 14px;width:auto!important}.ads td:nth-child(-n+2){display:block}}`;

/* Chạy trong trình duyệt. Dữ liệu lấy từ quảng cáo chỉ được đưa vào bằng textContent. */
function client(ICONS, REGIONS, CATS) {
  const $ = (s) => document.querySelector(s);
  const el = (tag, props, ...kids) => {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(props ?? {})) k in e ? (e[k] = v) : e.setAttribute(k, v);
    e.append(...kids.flat().filter((x) => x != null && x !== false));
    return e;
  };
  const ic = (name) => { const t = document.createElement('template'); t.innerHTML = `<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name]}</svg>`; return t.content.firstChild; };
  const get = async (u) => { const r = await fetch(u); if (!r.ok) throw new Error(await r.text()); return r.json(); };
  const post = (u, d) => fetch(u, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(d) });
  const n = (x) => (x == null ? '–' : Math.round(x).toLocaleString('vi-VN'));
  const money = (x) => (x == null ? '–' : x >= 1e6 ? `${(x / 1e6).toLocaleString('vi-VN', { maximumFractionDigits: 1 })} triệu` : `${n(x)}đ`);
  const when = (t) => new Date(t).toLocaleString('vi-VN', { dateStyle: 'short', timeStyle: 'short' });
  const days = (d, at) => Math.max(0, Math.floor((new Date(at) - new Date(d)) / 864e5));
  const track = (a, b) => { const i = el('i'); i.style.width = `${b ? Math.min(100, (100 * a) / b) : 0}%`; return el('span', { className: 'track' }, i); };
  const pill = (tone, text) => el('span', { className: `pill ${tone}` }, text);
  const btn = (text, icon, cls, onclick) => el('button', { type: 'button', className: `btn ${cls ?? ''}`, onclick }, icon && ic(icon), text);
  const go = (h) => () => { location.hash = h; };
  const card = (tone, icon, title, right, ...kids) => el('section', { className: `card ${tone}` }, el('header', {}, el('h2', {}, ic(icon), title), right), ...kids);
  const stat = (tone, icon, value, text, least) => el('div', { className: `card stat ${tone}` }, el('span', {}, ic(icon)), el('b', {}, least && el('small', {}, 'từ '), value), el('p', {}, text));
  const table = (cls, heads, rows) => el('div', { className: 'scroll' }, el('table', { className: cls }, el('thead', {}, el('tr', {}, heads.map(([t, c]) => el('th', { className: c ?? '' }, t)))), el('tbody', {}, rows)));
  const out = (href, text) => el('a', { href, target: '_blank', rel: 'noopener noreferrer' }, text);
  const libUrl = (r, id) => `https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=${r.country}&search_type=page&view_all_page_id=${encodeURIComponent(id)}`;
  const title = (t, sub, ...right) => el('div', { className: 'head' }, el('div', {}, el('h1', {}, t), el('p', { className: 'soft' }, sub)), el('div', { className: 'acts' }, right));
  const show = (flush, ...kids) => { $('#main').className = flush ? 'flush' : ''; $('#main').scrollTop = 0; $('#main').replaceChildren(el('div', { className: 'view' }, ...kids)); };
  const STATUS = { ok: ['good', 'Đủ dữ liệu'], partial: ['warn', 'Chưa đủ'], blocked: ['bad', 'Bị chặn'], empty: ['off', 'Không có quảng cáo'] };
  const STEP = { run: ['run', 'Đang quét'], done: ['good', 'Xong'], part: ['warn', 'Một phần'], more: ['warn', 'Đọc tiếp sau'], retry: ['warn', 'Sẽ thử lại'], fail: ['bad', 'Chưa đọc được'], wait: ['off', 'Đang chờ'] };
  const KIND = { main: ['Từ khóa chính', 'search', 't-ad'], related: ['Từ khóa liên quan', 'link', 't-price'], page: ['Page bán hàng', 'store', 't-page'], inside: ['Trong page lớn', 'zoom', 't-long'], slice: ['Chia nhỏ từ khóa', 'search', 't-ad'] };
  const LEVEL = { 'tích cực': 'good', 'trung bình': 'warn', 'chưa rõ': 'off', thấp: 'good', cao: 'bad', 'chưa đủ dữ liệu': 'off' };
  const APPS = { facebook: ['Facebook', '#/quet', 'quảng cáo'], tiktok: ['TikTok', '#/tiktok', 'video'], youtube: ['YouTube', '#/youtube', 'video'] };
  let job = null, reports = null, timer = 0, filter = 'all';

  const list = async () => (reports ??= await get('/api/reports'));
  const load = async (id) => { const all = await list(); return all.length ? { all, r: await get(`/api/reports/${id || all[0].id}`) } : null; };
  const picker = (all, r, view) => el('select', { ariaLabel: 'Chọn báo cáo', onchange: (e) => { location.hash = `#/${view}/${e.target.value}`; } }, all.map((x) => el('option', { value: x.id, selected: x.id === r.id }, `${x.keywords[0]}, ${when(x.time)}`)));
  const empty = (t) => show(false, el('h1', {}, t), el('div', { className: 'card empty' }, el('p', {}, 'Chưa có dữ liệu. Quét một sản phẩm để xem kết quả ở đây.'), btn('Quét sản phẩm', 'play', 'main', go('#/quet'))));

  /* Tổng quan */
  async function homeView(id) {
    const d = await load(id); if (!d) return empty('Tổng quan');
    const { all, r } = d, least = r.status === 'partial', [tone, text] = STATUS[r.status] ?? ['bad', r.status];
    show(false, title(r.keywords[0][0].toUpperCase() + r.keywords[0].slice(1), `Thị trường ${r.country}, quét ngày ${r.date.split('-').reverse().join('/')}`, pill(tone, text), picker(all, r, 'tong-quan'), btn('Mở báo cáo', 'file', 'main', go(`#/bao-cao/${r.id}`))),
      el('div', { className: 'stats' }, stat('t-ad', 'ad', n(r.ads.length), 'quảng cáo đúng sản phẩm', least), stat('t-page', 'store', n(r.pages.length), 'page đang quảng cáo', least), stat('t-long', 'clock', n(r.long), 'quảng cáo chạy ≥ 90 ngày', least), stat('t-price', 'price', money(r.price?.median), r.price ? `giá trung vị, ${r.price.n} mức giá` : 'chưa thấy giá')),
      el('div', { className: 't2' },
        card('t-page', 'store', 'Page quảng cáo nhiều nhất', btn('Xem tất cả', null, '', go(`#/page/${r.id}`)), el('div', { className: 'pad bars' }, r.pages.slice(0, 8).map((p) => el('div', {}, el('span', {}, p.name), track(p.ads, r.pages[0].ads), el('b', {}, n(p.ads)))))),
        el('div', { style: 'display:grid;gap:14px' },
          card('', 'gauge', 'Đánh giá tiềm năng', null, el('div', { className: 'sig' }, r.signals.map((s) => el('div', {}, el('div', { className: 'head' }, el('h3', {}, s.name), pill(LEVEL[s.level] ?? 'off', s.level[0].toUpperCase() + s.level.slice(1))), el('p', { className: 'soft small' }, s.evidence))))),
          r.changes && card('t-ad', 'ad', 'Thay đổi 7 ngày qua', null, el('div', { className: 'facts' }, r.changes.tracked ? [el('div', { className: 't-long' }, el('b', {}, `+${n(r.changes.fresh.length)}`), 'quảng cáo mới thấy'), el('div', { className: 't-price' }, el('b', {}, n(r.changes.ended.length)), 'quảng cáo đã dừng')] : 'Cần quét ít nhất hai ngày khác nhau để so sánh.'),
            el('div', { className: 'changes' }, r.changes.fresh.slice(0, 4).map((a) => el('p', {}, pill('good', 'Mới'), ' ', out(a.url, a.page))), r.changes.ended.slice(0, 4).map((a) => el('p', {}, pill('off', 'Dừng'), ' ', out(a.url, a.page))))),
          card('t-ad', 'cover', 'Độ phủ theo từ khóa', btn('Quét tiếp', 'play', '', go('#/quet')), el('div', { className: 'pad bars' }, r.searches.map((s) => el('div', {}, el('span', {}, s.keyword), track(s.end ? 1 : s.got, s.end ? 1 : s.total ?? 0), el('b', {}, s.total == null ? 'chưa rõ' : s.end ? `${s.got} ✓` : `${s.got}/${s.total}`))))))));
  }

  /* Quét */
  function scanView() {
    const field = (id, label, attrs) => el('div', {}, el('label', { htmlFor: id }, label), el('input', { id, ...attrs }));
    const form = el('form', { className: 'pad' },
      field('k', 'Từ khóa, cách nhau bằng dấu phẩy', { required: true, value: 'máy rửa bát công nghiệp, máy rửa chén công nghiệp' }),
      field('c', 'Quốc gia', { required: true, value: 'VN', maxLength: 2, pattern: '[A-Za-z]{2}' }),
      field('p', 'Bỏ giá dưới (đ)', { type: 'number', min: 0, value: '5000000' }),
      field('m', 'Số phút', { type: 'number', min: 0, max: 720, required: true, value: '20' }),
      el('button', { id: 'go', className: 'btn main' }, ic('play'), 'Bắt đầu quét'),
      el('p', { className: 'soft small' }, 'App tự tìm thêm từ khóa liên quan. Quét lâu và quét nhiều ngày sẽ đọc được nhiều hơn. Đặt 0 phút để chỉ dựng báo cáo từ dữ liệu đã lưu.'));
    const on = el('input', { type: 'checkbox' }), at = el('input', { type: 'time', value: '02:00', ariaLabel: 'Giờ quét' }), long = el('input', { type: 'number', min: 10, max: 720, value: '240', ariaLabel: 'Số phút mỗi ngày' }), note = el('span', { className: 'soft small', role: 'status' });
    const plan = el('div', { className: 'plan' }, el('label', {}, on, 'Tự quét mỗi ngày lúc'), at, 'trong', long, 'phút', note);
    const say = (s) => { note.textContent = s.enabled ? `Đã bật cho: ${s.keywords}. Cần để app mở.` : 'Đang tắt. Khi bật sẽ dùng từ khóa ở trên.'; };
    get('/api/lich').then((s) => { on.checked = s.enabled; at.value = s.time; long.value = s.minutes; say(s); }).catch(() => {});
    on.onchange = at.onchange = long.onchange = async () => {
      const s = { enabled: on.checked, time: at.value, minutes: long.value, keywords: $('#k').value, country: $('#c').value, minPrice: $('#p').value };
      const x = await post('/api/lich', s).catch(() => null);
      if (x?.ok) say(s); else { note.textContent = x ? await x.text() : 'Không lưu được lịch.'; on.checked = false; }
    };
    form.onsubmit = async (e) => {
      e.preventDefault(); $('#go').disabled = true; $('#err').textContent = '';
      const r = await post('/api/job', { keywords: $('#k').value, country: $('#c').value, minPrice: $('#p').value, minutes: $('#m').value }).catch(() => null);
      if (!r?.ok) { $('#err').textContent = r ? await r.text() : 'Không kết nối được với app.'; $('#go').disabled = false; return; }
      job = { kind: 'facebook', running: true, logs: [] }; poll();
    };
    show(false, title('Quét sản phẩm', 'Từ khóa tìm ra page bán hàng, rồi app đọc quảng cáo của từng page.', el('span', { id: 'state' })), el('section', { className: 'card' }, form, plan), el('p', { id: 'err', className: 'bad', role: 'alert' }), el('div', { id: 'phases', className: 'phases' }), el('div', { id: 'work', className: 't2' }));
    drawJob();
  }

  function drawJob() {
    if (!$('#phases')) return;
    const other = job && job.kind && job.kind !== 'facebook', j = other ? { logs: [] } : job ?? { logs: [] }, p = j.progress, steps = p?.steps ?? [];
    $('#go').disabled = Boolean(job?.running); $('#err').textContent = j.error ?? '';
    const left = p ? Math.max(0, Math.ceil((p.deadline - Date.now()) / 6e4)) : 0;
    $('#state').className = 'acts';
    $('#state').replaceChildren(...[job?.running && other && el('a', { href: APPS[job.kind][1] }, `Đang quét ${APPS[job.kind][0]}, chờ xong mới quét được`), j.running && pill('run', j.stopping ? 'Đang dừng' : `Đang quét, còn tối đa ${left} phút`), j.running && Object.assign(btn('Dừng và xem', 'stop', 'stop', () => { post('/api/stop', {}); j.stopping = true; drawJob(); }), { disabled: j.stopping }), !j.running && j.id && pill('good', 'Đã quét xong'), !j.running && j.id && btn('Mở báo cáo', 'file', 'main', go(`#/bao-cao/${j.id}`))].filter(Boolean));
    $('#phases').replaceChildren(...['main', 'related', 'page', 'inside'].map((k) => {
      const s = steps.filter((x) => x.kind === k), d = s.filter((x) => x.state === 'done' || x.state === 'fail').length, now = s.some((x) => x.state === 'run'), [name, icon, tone] = KIND[k];
      return el('div', { className: `card phase ${tone}${now ? ' now' : ''}` }, el('div', {}, ic(icon), name, s.length ? pill(now ? 'run' : d === s.length ? 'good' : 'off', now ? 'Đang chạy' : d === s.length ? 'Xong' : 'Chờ') : null), el('b', {}, n(d), el('small', {}, ` / ${s.length}`)), track(d, s.length));
    }));
    const pos = [...document.querySelectorAll('#work .box')].map((b) => b.scrollTop);
    const pick = el('select', { ariaLabel: 'Lọc bước quét', onchange: (e) => { filter = e.target.value; e.target.blur(); drawJob(); } }, [['all', ['Mọi bước']], ...Object.entries(KIND)].map(([v, [t]]) => el('option', { value: v, selected: v === filter }, t)));
    const rows = steps.filter((s) => filter === 'all' || s.kind === filter).map((s) => {
      const [tone, text] = STEP[s.state === 'done' && !s.full && s.got < s.total ? 'part' : s.state === 'wait' && s.got && !s.full ? 'more' : s.state];
      return el('tr', { className: KIND[s.kind][2] }, el('td', {}, s.label, el('span', { className: 'sub' }, s.kind === 'inside' || s.kind === 'slice' ? s.name : KIND[s.kind][0])), el('td', {}, track(s.full ? 1 : s.got ?? 0, s.full ? 1 : s.total ?? 0)), el('td', { className: 'n num', title: s.full && s.got < s.total ? `Đã đọc hết danh sách. Meta đếm ${s.total} vì tính cả các bản trùng` : '' }, s.total == null ? '–' : `${s.got}/${s.total}`), el('td', {}, pill(tone, text)));
    });
    $('#work').replaceChildren(
      card('', 'cover', 'Từng bước quét', pick, rows.length ? el('div', { className: 'box' }, table('steps', [['Nhánh'], ['Đã đọc'], ['Quảng cáo', 'n'], ['Trạng thái']], rows)) : el('p', { className: 'empty' }, 'Bấm Bắt đầu quét để xem từng nhánh chạy ở đây.')),
      card('', 'file', 'Nhật ký trực tiếp', p ? el('span', {}, el('span', { className: 'num t-ad' }, n(p.ads)), ' quảng cáo khớp') : null, el('div', { className: 'box log' }, j.logs.length ? [...j.logs].reverse().map((l) => el('p', { className: /giới hạn|không trả|lỗi/i.test(l) ? 'warn' : /thêm [1-9]/.test(l) ? 'good' : 'soft' }, l)) : el('p', { className: 'soft' }, 'Chưa có hoạt động.'))));
    document.querySelectorAll('#work .box').forEach((b, i) => { b.scrollTop = pos[i] ?? 0; });
  }

  async function poll() {
    clearTimeout(timer);
    try {
      const was = job?.running; job = await get('/api/job');
      const p = job.progress, s = p?.steps ?? [], d = s.filter((x) => x.state === 'done' || x.state === 'fail').length;
      $('#mini').className = job.running ? 'on' : ''; $('#mini').href = (APPS[job.kind] ?? APPS.facebook)[1];
      $('#mini').replaceChildren(job.running ? pill('run', 'Đang quét') : pill('off', 'Sẵn sàng quét'), ...(job.running ? [track(d, s.length), el('span', { className: 'soft small' }, `${n(p?.ads ?? 0)} ${APPS[job.kind][2]}, ${d}/${s.length} bước`)] : []));
      if (was && !job.running) { reports = null; if (location.hash.startsWith('#/tiktok') && job.kind === 'tiktok') route(); if (location.hash.startsWith('#/youtube') && job.kind === 'youtube' && job.id) { if (location.hash === '#/youtube') route(); else location.hash = '#/youtube'; } }
      if (document.activeElement?.closest?.('#work')?.id !== 'work' || document.activeElement.tagName !== 'SELECT') drawJob();
      drawTiktokJob(); drawYoutubeJob();
      if (job.running) timer = setTimeout(poll, 1500);
    } catch { $('#mini').className = ''; $('#mini').replaceChildren(pill('bad', 'Mất kết nối với app')); timer = setTimeout(poll, 4000); }
  }

  /* Page bán hàng */
  async function pagesView(id) {
    const d = await load(id); if (!d) return empty('Page bán hàng');
    const { all, r } = d, q = el('input', { type: 'search', placeholder: 'Tìm page', ariaLabel: 'Tìm page' }), box = el('div'), detail = el('section', { className: 'card' });
    const pick = (p) => {
      for (const b of box.children) b.setAttribute('aria-pressed', b.dataset.id === p.id);
      const ads = r.ads.filter((a) => a.pageId === p.id).sort((a, b) => (a.start ?? '9').localeCompare(b.start ?? '9'));
      const fact = (tone, v, t) => el('div', { className: tone }, el('b', {}, v), t);
      detail.replaceChildren(el('header', { className: 't-page' }, el('h2', {}, ic('store'), p.name), out(libUrl(r, p.id), 'Xem trên Facebook')),
        el('div', { className: 'facts' }, fact('t-ad', n(p.ads), 'quảng cáo sản phẩm này'), p.total != null && fact('', n(p.total), 'quảng cáo cả page'), p.oldest && fact('t-long', `${n(days(p.oldest, r.date))} ngày`, 'chạy lâu nhất'), fact('', n(p.likes), 'lượt thích')),
        ...ads.map((a) => el('article', { className: 'ad' }, el('div', { className: 'head small' }, el('span', { className: 'soft' }, a.media === 'video' ? 'Video' : 'Ảnh', a.start && [', chạy ', el('span', { className: 'num t-long' }, `${n(days(a.start, r.date))} ngày`)]), out(a.url, 'Mở quảng cáo')), el('p', {}, a.text || 'Không có nội dung chữ'))));
    };
    const draw = () => {
      const t = q.value.trim().toLowerCase();
      box.replaceChildren(...r.pages.filter((p) => p.name.toLowerCase().includes(t)).map((p) => el('button', { type: 'button', 'data-id': p.id, onclick: () => pick(p) }, p.name, el('span', { className: 'num t-ad' }, n(p.ads)), el('small', {}, p.oldest ? `chạy ${n(days(p.oldest, r.date))} ngày` : 'chưa rõ ngày chạy'))));
    };
    q.oninput = draw; draw();
    show(false, title('Page bán hàng', `${r.pages.length} page đang quảng cáo sản phẩm này.`, picker(all, r, 'page')), el('div', { className: 'split' }, el('section', { className: 'card plist' }, q, box), detail));
    r.pages[0] ? pick(r.pages[0]) : detail.replaceChildren(el('p', { className: 'empty' }, 'Báo cáo này chưa có page nào.'));
  }

  /* Quảng cáo */
  async function adsView(id) {
    const d = await load(id); if (!d) return empty('Quảng cáo');
    const { all, r } = d, name = new Map(r.pages.map((p) => [p.id, p.name]));
    const opt = (label, xs) => el('select', { ariaLabel: label }, xs.map(([v, t]) => el('option', { value: v }, t)));
    const q = el('input', { type: 'search', placeholder: 'Tìm nội dung hoặc page', ariaLabel: 'Tìm quảng cáo' }), type = opt('Loại', [['', 'Mọi loại'], ['video', 'Video'], ['ảnh', 'Ảnh']]), age = opt('Thời gian chạy', [['0', 'Mọi thời gian'], ['30', 'Trên 30 ngày'], ['90', 'Trên 90 ngày'], ['365', 'Trên 1 năm']]), sort = opt('Sắp xếp', [['old', 'Chạy lâu nhất trước'], ['new', 'Mới nhất trước']]);
    const count = el('span', { className: 'soft', role: 'status' }), body = el('div');
    const draw = () => {
      const t = q.value.trim().toLowerCase(), old = (a) => (a.start ? days(a.start, r.date) : -1);
      const xs = r.ads.filter((a) => (!t || `${name.get(a.pageId)} ${a.text}`.normalize('NFKC').toLowerCase().includes(t)) && (!type.value || a.media === type.value) && old(a) >= Number(age.value || 0) - (age.value === '0' ? 1 : 0)).sort((a, b) => (sort.value === 'new' ? old(a) - old(b) : old(b) - old(a)));
      count.replaceChildren(el('span', { className: 'num t-ad' }, n(xs.length)), ` / ${r.ads.length} quảng cáo`);
      body.replaceChildren(xs.length ? table('ads', [['Page'], ['Nội dung'], ['Loại'], ['Đã chạy', 'n'], ['']], xs.map((a) => el('tr', {}, el('td', {}, name.get(a.pageId) ?? '–'), el('td', {}, el('p', { title: a.text }, a.text || 'Không có nội dung chữ')), el('td', {}, a.media === 'video' ? 'Video' : 'Ảnh'), el('td', { className: 'n num t-long' }, a.start ? `${n(old(a))} ngày` : '–'), el('td', { className: 'n' }, out(a.url, 'Mở'))))) : el('p', { className: 'empty' }, 'Không có quảng cáo nào khớp bộ lọc.'));
    };
    for (const c of [q, type, age, sort]) c.addEventListener('input', draw);
    draw();
    show(false, title('Quảng cáo', 'Lọc và đọc mọi quảng cáo đúng sản phẩm.', picker(all, r, 'quang-cao')), el('section', { className: 'card' }, el('div', { className: 'tools' }, q, type, age, sort, count), body));
  }

  /* TikTok */
  const SRC = 'https://www.tiktok.com/@';
  const big = (x) => (x == null ? '–' : x >= 1e9 ? `${(x / 1e9).toLocaleString('vi-VN', { maximumFractionDigits: 1 })} tỷ` : x >= 1e6 ? `${(x / 1e6).toLocaleString('vi-VN', { maximumFractionDigits: 1 })} tr` : x >= 1e4 ? `${Math.round(x / 1e3)}k` : n(x));
  const pct = (x) => (x == null ? '–' : `${(x * 100).toLocaleString('vi-VN', { maximumFractionDigits: 1 })}%`);
  async function tiktokView() {
    const r = await get('/api/tiktok');
    const kw = el('input', { id: 'tk', required: true, value: r?.keywords.join(', ') ?? 'máy rửa bát công nghiệp, máy rửa chén công nghiệp' });
    const ch = el('input', { id: 'tc', placeholder: '@kenh1, @kenh2 hoặc dán link kênh' });
    const lim = el('input', { id: 'tl', type: 'number', min: 1, max: 1000, value: r?.limit ?? 100, required: true });
    const br = el('input', { id: 'tb', type: 'checkbox' });
    const form = el('form', { className: 'pad tt' }, el('div', {}, el('label', { htmlFor: 'tk' }, 'Từ khóa sản phẩm'), kw), el('div', {}, el('label', { htmlFor: 'tc' }, 'Thêm kênh TikTok'), ch), el('div', {}, el('label', { htmlFor: 'tl' }, 'Video mỗi kênh'), lim), el('button', { id: 'tgo', className: 'btn main' }, ic('play'), 'Quét TikTok'),
      el('label', { className: 'check' }, br, 'Tìm thêm kênh mới theo từ khóa (mở cửa sổ TikTok để anh đăng nhập)'),
      el('p', { className: 'soft small' }, 'App tự lấy kênh mà các page ghi trong quảng cáo Facebook, cùng các kênh đã biết từ lần trước.'));
    form.onsubmit = async (e) => {
      e.preventDefault(); $('#tgo').disabled = true; $('#terr').textContent = '';
      const x = await post('/api/tiktok', { keywords: kw.value, channels: ch.value, limit: lim.value, useBrowser: br.checked }).catch(() => null);
      if (!x?.ok) { $('#terr').textContent = x ? await x.text() : 'Không kết nối được với app.'; $('#tgo').disabled = false; return; }
      job = { kind: 'tiktok', running: true, logs: [] }; poll();
    };
    const parts = [title('TikTok', r ? `Quét lúc ${when(r.date)}, ${n(r.read)} video đã đọc.` : 'Xem kênh nào đang làm nội dung về sản phẩm và video nào được xem nhiều.', el('span', { id: 'tstate', className: 'acts' })), el('section', { className: 'card' }, form), el('p', { id: 'terr', className: 'bad', role: 'alert' }), el('div', { id: 'tlive' })];
    if (r) {
      const views = r.videos.reduce((a, v) => a + (v.views ?? 0), 0), rates = r.videos.filter((v) => v.views >= 1000).map((v) => v.rate).sort((a, b) => a - b), mid = rates.length ? rates[rates.length >> 1] : null, active = r.channels.filter((c) => c.relevant);
      const notes = [r.stopped && `Lượt quét dừng vì: ${r.stopped.toLowerCase()}.`, r.searchError && `Tìm kênh mới không chạy được: ${r.searchError}.`, !r.usedSearch && 'Chưa tìm kênh mới trên TikTok, nên có thể còn nhiều kênh khác.', r.channels.some((c) => !c.read) && `${r.channels.filter((c) => !c.read).length} kênh chưa đọc được.`, r.channels.some((c) => c.capped) && `Mỗi kênh chỉ đọc ${r.limit} video mới nhất.`].filter(Boolean);
      let handle = '';
      const sort = el('select', { ariaLabel: 'Sắp xếp video' }, [['views', 'Nhiều lượt xem nhất'], ['rate', 'Tương tác cao nhất'], ['date', 'Mới nhất']].map(([v, t]) => el('option', { value: v }, t)));
      const q = el('input', { type: 'search', placeholder: 'Tìm trong nội dung video', ariaLabel: 'Tìm video' }), body = el('div'), cnt = el('span', { className: 'soft', role: 'status' }), chans = el('div');
      const draw = () => {
        const t = q.value.trim().toLowerCase(), key = sort.value;
        const xs = r.videos.filter((v) => (!handle || v.handle === handle) && (!t || v.text.normalize('NFKC').toLowerCase().includes(t)) && (key !== 'rate' || v.views >= 1000)).sort((a, b) => (key === 'date' ? (b.date ?? '').localeCompare(a.date ?? '') : (b[key] ?? 0) - (a[key] ?? 0)));
        cnt.replaceChildren(el('span', { className: 'num t-ad' }, n(xs.length)), ` / ${r.videos.length} video`, key === 'rate' ? ', chỉ xét từ 1.000 lượt xem' : '');
        for (const b of chans.children) b.setAttribute('aria-pressed', b.dataset.id === handle);
        body.replaceChildren(xs.length ? table('ads vids', [['Nội dung'], ['Lượt xem', 'n'], ['Tương tác', 'n'], ['Lưu', 'n'], ['Ngày đăng', 'n'], ['']], xs.slice(0, 300).map((v) => el('tr', {}, el('td', {}, el('p', { title: v.text }, v.text || 'Không có mô tả'), el('span', { className: 'soft small' }, `@${v.handle}`)), el('td', { className: 'n num t-view', title: v.views == null ? '' : `${n(v.views)} lượt xem` }, big(v.views), v.growth && v.growth.views > 0 && el('small', { className: 'good', style: 'display:block' }, `+${big(v.growth.views)}`)), el('td', { className: 'n num t-react' }, pct(v.rate)), el('td', { className: 'n' }, big(v.saves)), el('td', { className: 'n' }, v.date ? v.date.split('-').reverse().join('/') : '–'), el('td', { className: 'n' }, out(v.url, 'Xem'), ' ', window.DEMO_REPORT ? null : el('a', { href: `/video/${v.id}`, download: '' }, 'Tải'))))) : el('p', { className: 'empty' }, 'Không có video nào khớp.'), xs.length > 300 ? el('p', { className: 'pad soft' }, 'Đang hiện 300 video đầu. Chọn kênh hoặc tìm kiếm để xem tiếp.') : '');
      };
      chans.replaceChildren(...[{ handle: '', name: 'Tất cả kênh', relevant: r.videos.length, views, source: '' }, ...r.channels].map((c) => el('button', { type: 'button', 'data-id': c.handle, onclick: () => { handle = c.handle; draw(); } }, c.name, el('span', { className: 'num t-ad' }, c.handle && !c.read ? '–' : n(c.relevant)), el('small', { className: c.error ? 'bad' : '' }, c.error ?? (c.state === 'wait' ? 'Chưa quét' : c.state === 'fail' ? 'Chưa đọc được' : null) ?? [c.handle && `@${c.handle}`, `${big(c.views)} lượt xem`, c.source].filter(Boolean).join(', ')))));
      q.oninput = sort.oninput = draw; draw();
      parts.push(el('div', { className: 'stats' }, stat('t-ad', 'video', n(r.videos.length), 'video đúng sản phẩm', true), stat('t-page', 'store', n(active.length), 'kênh làm về sản phẩm', true), stat('t-view', 'eye', big(views), 'tổng lượt xem'), stat('t-react', 'heart', pct(mid), 'tương tác giữa (video ≥ 1.000 xem)')),
        notes.length ? el('p', { className: 'soft' }, notes.join(' ')) : null,
        el('div', { className: 'split' }, el('section', { className: 'card plist' }, chans), el('section', { className: 'card' }, el('div', { className: 'tools' }, q, sort, cnt), body)));
    }
    if (!location.hash.startsWith('#/tiktok')) return;
    show(false, ...parts.filter(Boolean)); drawTiktokJob();
  }
  function drawTiktokJob() {
    const box = $('#tlive'); if (!box) return;
    const j = job?.kind === 'tiktok' ? job : null, steps = j?.progress?.steps ?? [];
    $('#tgo').disabled = Boolean(job?.running); if (j?.error) $('#terr').textContent = j.error;
    $('#tstate').replaceChildren(...(j?.running ? [pill('run', j.stopping ? 'Đang dừng' : j.progress?.current ?? 'Đang khởi động'), Object.assign(btn('Dừng và xem', 'stop', 'stop', () => { post('/api/stop', {}); j.stopping = true; drawTiktokJob(); }), { disabled: j.stopping })] : job?.running ? [el('a', { href: APPS[job.kind][1] }, `Đang quét ${APPS[job.kind][0]}, chờ xong mới quét được`)] : []));
    box.replaceChildren(...(j?.running ? [card('t-page', 'cover', 'Đang quét TikTok', el('span', {}, el('span', { className: 'num t-ad' }, n(j.progress?.ads ?? 0)), ' video khớp'), steps.length ? table('steps', [['Kênh'], ['Video', 'n'], ['Trạng thái']], steps.map((s) => el('tr', {}, el('td', {}, s.label, el('span', { className: 'sub' }, s.error ?? s.name)), el('td', { className: 'n num t-ad' }, n(s.got)), el('td', {}, pill(...STEP[s.state]))))) : null, el('div', { className: 'log' }, j.logs.slice(-6).reverse().map((l) => el('p', { className: 'soft' }, l))))] : []));
  }

  /* YouTube */
  const country = new Intl.DisplayNames(['vi'], { type: 'region' });
  const land = (c) => (c === 'ALL' ? 'Toàn thế giới' : country.of(c) ?? c);
  const range = (d) => (d === 1 ? '24 giờ qua' : `${d} ngày qua`);
  const ytTube = (id) => `https://www.youtube.com/watch?v=${encodeURIComponent(id)}`;
  let ytTab = 'topics';
  function keyForm(done) {
    const k = el('input', { id: 'yk', type: 'password', required: true, autocomplete: 'off', placeholder: 'AIza...' }), msg = el('p', { className: 'bad', role: 'alert' }), b = el('button', { className: 'btn main' }, 'Kiểm tra và lưu');
    const f = el('form', { className: 'pad key' }, el('p', {}, 'Cần một mã API YouTube miễn phí của Google. Mở ', out('https://console.cloud.google.com/apis/library/youtube.googleapis.com', 'trang YouTube Data API v3'), ', bấm Enable, rồi vào ', out('https://console.cloud.google.com/apis/credentials', 'Credentials'), ', chọn Create credentials, API key.'), el('div', {}, el('label', { htmlFor: 'yk' }, 'Mã API'), k), b, el('p', { className: 'soft small' }, 'Mã chỉ lưu trên máy này, trong thư mục data. Đừng gửi mã cho ai.'), msg);
    f.onsubmit = async (e) => {
      e.preventDefault(); b.disabled = true; msg.textContent = '';
      const x = await post('/api/youtube/key', { key: k.value }).catch(() => null);
      if (x?.ok) return done();
      msg.textContent = x ? await x.text() : 'Không kết nối được với app.'; b.disabled = false;
    };
    return f;
  }
  async function youtubeView(id) {
    const at = location.hash, d = await get(`/api/youtube${id ? `/${id}` : ''}`), r = d.result;
    const opts = (xs, v) => xs.map(([k, t]) => el('option', { value: k, selected: String(k) === String(v) }, t));
    const kw = el('input', { id: 'yq', value: r?.keywords.join(', ') ?? '', placeholder: 'Để trống để quét xu hướng chung' });
    const rg = el('select', { id: 'yr' }, opts([['ALL', land('ALL')], ...REGIONS.map((c) => [c, land(c)]).sort((a, b) => a[1].localeCompare(b[1], 'vi'))], r?.region ?? 'ALL'));
    const dy = el('select', { id: 'yd' }, opts([1, 3, 7, 30, 90].map((x) => [x, range(x)]), r?.days ?? 7));
    const pg = el('select', { id: 'yp' }, opts([[1, 'Nhanh'], [2, 'Kỹ'], [3, 'Rất kỹ']], r?.pages ?? 1));
    const cost = el('p', { className: 'soft small', role: 'status' });
    const say = () => {
      const k = new Set(kw.value.split(',').map((s) => s.trim()).filter(Boolean)).size, use = (k ? Math.min(10, k) * 2 : CATS) * pg.value;
      cost.className = `small ${use + d.searches > 100 ? 'warn' : 'soft'}`;
      cost.textContent = `${k ? 'Tìm video theo từ khóa.' : 'Đọc bảng thịnh hành và video nhiều view nhất của từng thể loại.'} Lượt này dùng tối đa ${use} lượt tìm. Hôm nay đã dùng ${d.searches} trên 100 lượt Google cho miễn phí.`;
    };
    kw.oninput = pg.onchange = say; say();
    const field = (x, t) => el('div', {}, el('label', { htmlFor: x.id }, t), x);
    const form = el('form', { className: 'pad yt' }, field(kw, 'Từ khóa, cách nhau bằng dấu phẩy'), field(rg, 'Khu vực'), field(dy, 'Video đăng trong'), field(pg, 'Độ kỹ'), el('button', { id: 'ygo', className: 'btn main' }, ic('play'), 'Quét YouTube'), cost);
    form.onsubmit = async (e) => {
      e.preventDefault(); $('#ygo').disabled = true; $('#yerr').textContent = '';
      const x = await post('/api/youtube', { keywords: kw.value, region: rg.value, days: dy.value, pages: pg.value }).catch(() => null);
      if (!x?.ok) { $('#yerr').textContent = x ? await x.text() : 'Không kết nối được với app.'; $('#ygo').disabled = false; return; }
      job = { kind: 'youtube', running: true, logs: [] }; poll();
    };
    const name = (s) => `${s.keywords.length ? s.keywords.join(', ') : 'Xu hướng'}, ${land(s.region)}, ${when(s.date)}`;
    const old = d.scans.length > 1 && el('select', { ariaLabel: 'Chọn lượt quét', className: 'past', onchange: (e) => { location.hash = `#/youtube/${e.target.value}`; } }, opts(d.scans.map((s) => [s.id, name(s)]), r?.id));
    const parts = [title('YouTube', r ? `${r.keywords.length ? `Từ khóa: ${r.keywords.join(', ')}` : 'Xu hướng chung'}. ${land(r.region)}, ${range(r.days)}, quét lúc ${when(r.date)}.` : 'Tìm chủ đề mới nổi, kênh lớn và video đang được xem nhiều.', el('span', { id: 'ystate', className: 'acts' }), old),
      el('section', { className: 'card' }, d.hasKey ? form : keyForm(route), d.hasKey && el('details', {}, el('summary', {}, 'Đổi mã API'), keyForm(route))), el('p', { id: 'yerr', className: 'bad', role: 'alert' }), el('div', { id: 'ylive' })];
    if (r) {
      const notes = [r.stopped && `Lượt quét chưa đủ: ${r.stopped}.`, !r.stopped && r.failed.length && `${r.failed.length} bước không đọc được (${r.failed.slice(0, 5).map((f) => f.label).join(', ')}).`, r.missed > 0 && `${r.missed} video thiếu số liệu nên không tính.`, r.missedChannels > 0 && `${r.missedChannels} kênh chưa đọc được số người đăng ký.`].filter(Boolean);
      let topic = null, channel = null;
      const cnt = el('span', { className: 'soft', role: 'status' }), tools = el('div', { className: 'tools' }), body = el('div');
      const q = el('input', { type: 'search', placeholder: 'Tìm trong kết quả', ariaLabel: 'Tìm trong kết quả' });
      const pickOf = (label, xs) => el('select', { ariaLabel: label }, opts(xs));
      const vs = pickOf('Sắp xếp video', [['views', 'Nhiều lượt xem nhất'], ['speed', 'Lên view nhanh nhất'], ['boost', 'Vượt cỡ kênh nhất'], ['date', 'Mới nhất']]);
      const len = pickOf('Độ dài', [['', 'Mọi độ dài'], ['s', 'Từ 3 phút trở xuống'], ['l', 'Trên 3 phút']]);
      const cs = pickOf('Sắp xếp kênh', [['views', 'Video vừa quét nhiều view nhất'], ['subs', 'Nhiều người đăng ký nhất'], ['totalViews', 'Tổng view kênh cao nhất'], ['speed', 'Đang lên view nhanh nhất'], ['gain', 'Tăng người đăng ký nhanh nhất']]);
      const size = pickOf('Cỡ kênh', [['', 'Mọi cỡ kênh'], ['big', 'Từ 1 triệu đăng ký'], ['mid', '100 nghìn đến 1 triệu'], ['small', 'Dưới 100 nghìn']]);
      const from = pickOf('Nước của kênh', [['', 'Kênh mọi nước'], ...[...new Set(r.channels.map((c) => c.country).filter(Boolean))].map((c) => [c, land(c)]).sort((a, b) => a[1].localeCompare(b[1], 'vi'))]);
      const tabs = el('div', { className: 'tabs', role: 'group', ariaLabel: 'Loại kết quả' }, [['topics', 'trend', 'Chủ đề mới nổi'], ['channels', 'store', 'Kênh'], ['videos', 'video', 'Video']].map(([k, i, t]) => el('button', { type: 'button', className: 'btn', 'data-id': k, onclick: () => { ytTab = k; topic = channel = null; q.value = ''; draw(); } }, ic(i), t)));
      const has = (s, t) => s.normalize('NFKC').toLowerCase().includes(t), only = (t) => { ytTab = 'videos'; q.value = ''; from.value = size.value = len.value = ''; draw(); };
      const fits = (c) => (!from.value || c.country === from.value) && (!size.value || (c.subs != null && (size.value === 'big' ? c.subs >= 1e6 : size.value === 'mid' ? c.subs >= 1e5 && c.subs < 1e6 : c.subs < 1e5)));
      const say2 = (a, b, unit) => cnt.replaceChildren(el('span', { className: 'num t-ad' }, n(a)), ` / ${n(b)} ${unit}`);
      const none = () => el('p', { className: 'empty' }, 'Không có kết quả nào khớp.');
      const rest = (xs) => (xs.length > 200 ? el('p', { className: 'pad soft' }, 'Đang hiện 200 dòng đầu. Lọc hoặc tìm kiếm để xem tiếp.') : '');
      const byId = new Map(r.videos.map((v) => [v.id, v]));
      const draw = () => {
        for (const b of tabs.children) b.setAttribute('aria-pressed', b.dataset.id === ytTab);
        const t = q.value.trim().normalize('NFKC').toLowerCase();
        const chip = topic ? `Chủ đề: ${topic.phrase}` : channel ? `Kênh: ${channel.name}` : null;
        const want = [q, ...(ytTab === 'topics' ? [] : ytTab === 'channels' ? [cs, size, from] : [vs, len, size, from]), chip && ytTab === 'videos' && btn(`${chip} ✕`, null, '', () => { topic = channel = null; draw(); }), cnt].filter(Boolean);
        const focus = document.activeElement; tools.replaceChildren(...want); if (want.includes(focus)) focus.focus();
        if (ytTab === 'topics') {
          const xs = r.topics.filter((x) => !t || has(x.phrase, t)); say2(xs.length, r.topics.length, 'chủ đề');
          return body.replaceChildren(xs.length ? table('ads topics', [['Chủ đề'], ['Video tiêu biểu'], ['Kênh cùng làm', 'n'], ['Lượt xem', 'n'], ['View mỗi giờ', 'n'], ['']], xs.map((x) => {
            const best = x.ids.map((i) => byId.get(i)).filter(Boolean).sort((a, b) => (b.speed ?? 0) - (a.speed ?? 0))[0];
            return el('tr', {}, el('td', {}, x.phrase, ' ', x.fresh && pill('good', 'Mới')), el('td', {}, best && el('p', {}, out(ytTube(best.id), best.title))), el('td', { className: 'n num t-page' }, n(x.channels)), el('td', { className: 'n num t-view' }, big(x.views)), el('td', { className: 'n num t-long' }, big(x.speed)), el('td', { className: 'n' }, el('div', { className: 'acts' }, btn(`${x.ids.length} video`, null, '', () => { topic = x; channel = null; only(); }), d.hasKey && btn('Quét sâu', 'search', '', () => { kw.value = x.phrase; say(); kw.focus(); $('#main').scrollTop = 0; }))));
          })) : el('p', { className: 'empty' }, r.topics.length ? 'Không có chủ đề nào khớp.' : 'Chưa thấy chủ đề nào được nhiều kênh cùng làm. Thử khoảng ngày dài hơn hoặc quét kỹ hơn.'));
        }
        if (ytTab === 'channels') {
          const val = (c) => (cs.value === 'gain' ? c.growth?.perDay ?? -Infinity : c[cs.value] ?? -1);
          const xs = r.channels.filter((c) => fits(c) && (!t || has(c.name, t))).sort((a, b) => val(b) - val(a)); say2(xs.length, r.channelsRead, 'kênh');
          return body.replaceChildren(xs.length ? table('ads chans', [['Kênh'], ['Nước'], ['Đăng ký', 'n'], ['Tổng view kênh', 'n'], ['View video vừa quét', 'n'], ['']], xs.slice(0, 200).map((c) => el('tr', {}, el('td', {}, out(`https://www.youtube.com/channel/${encodeURIComponent(c.id)}`, c.name)), el('td', {}, c.country ? land(c.country) : 'Không ghi', c.regions > 1 && el('small', { className: 'soft', style: 'display:block' }, `Thịnh hành ở ${c.regions} nước`)), el('td', { className: 'n num t-page' }, c.subs == null ? 'Ẩn' : big(c.subs), c.growth?.gained > 0 && el('small', { className: 'good', style: 'display:block', title: `Từ ${when(c.growth.since)}` }, `+${big(c.growth.gained)}`)), el('td', { className: 'n' }, big(c.totalViews)), el('td', { className: 'n num t-view' }, big(c.views)), el('td', { className: 'n' }, btn(`${c.found} video`, null, '', () => { channel = c; topic = null; only(); }))))) : none(), rest(xs));
        }
        const inTopic = topic && new Set(topic.ids), key = vs.value;
        const xs = r.videos.filter((v) => (!inTopic || inTopic.has(v.id)) && (!channel || v.channelId === channel.id) && fits(v) && (!len.value || (v.seconds > 0 && (len.value === 's') === (v.seconds <= 180))) && (key !== 'boost' || v.views >= 1000) && (!t || has(`${v.title} ${v.channel}`, t))).sort((a, b) => (key === 'date' ? b.date.localeCompare(a.date) : (b[key] ?? -1) - (a[key] ?? -1)));
        say2(xs.length, r.videos.length, 'video');
        body.replaceChildren(xs.length ? table('ads yvids', [['Video'], ['Kênh'], ['Lượt xem', 'n'], ['View mỗi giờ', 'n'], ['So với đăng ký', 'n'], ['Ngày đăng', 'n']], xs.slice(0, 200).map((v) => el('tr', {}, el('td', {}, el('div', { className: 'vid' }, el('img', { src: `https://i.ytimg.com/vi/${encodeURIComponent(v.id)}/mqdefault.jpg`, alt: '', loading: 'lazy', width: 96, height: 54 }), out(ytTube(v.id), v.title))), el('td', {}, v.channel, el('small', { className: 'soft', style: 'display:block' }, [v.subs != null && `${big(v.subs)} đăng ký`, v.country && land(v.country)].filter(Boolean).join(', '))), el('td', { className: 'n num t-view', title: v.views == null ? '' : n(v.views) }, big(v.views), v.growth?.gained > 0 && el('small', { className: 'good', style: 'display:block', title: `Từ ${when(v.growth.since)}` }, `+${big(v.growth.gained)}`)), el('td', { className: 'n num t-long' }, big(v.speed)), el('td', { className: 'n' }, v.boost == null ? '–' : `${v.boost.toLocaleString('vi-VN', { maximumFractionDigits: v.boost < 10 ? 1 : 0 })} lần`), el('td', { className: 'n' }, new Date(v.date).toLocaleDateString('vi-VN'))))) : none(), rest(xs));
      };
      for (const c of [q, vs, len, cs, size, from]) c.addEventListener('input', draw);
      draw();
      parts.push(notes.length && el('p', { className: 'warn' }, notes.join(' ')),
        el('div', { className: 'stats' }, stat('t-price', 'trend', n(r.topics.length), 'chủ đề mới nổi'), stat('t-page', 'store', n(r.channelsRead), 'kênh'), stat('t-ad', 'video', n(r.read), 'video'), stat('t-view', 'eye', big(r.channels.reduce((a, c) => a + c.views, 0)), 'tổng lượt xem')),
        tabs, el('section', { className: 'card' }, tools, body));
    }
    if (location.hash !== at) return;
    show(false, ...parts.filter(Boolean)); drawYoutubeJob();
  }
  function drawYoutubeJob() {
    const box = $('#ylive'); if (!box) return;
    const j = job?.kind === 'youtube' ? job : null, steps = j?.progress?.steps ?? [];
    if ($('#ygo')) $('#ygo').disabled = Boolean(job?.running);
    if (j?.error) $('#yerr').textContent = j.error;
    const done = steps.filter((s) => s.state === 'done' || s.state === 'fail'), label = (s) => (s.kind === 'chart' ? land(s.label) : s.label);
    $('#ystate').replaceChildren(...(j?.running ? [pill('run', j.stopping ? 'Đang dừng' : 'Đang quét'), Object.assign(btn('Dừng và xem', 'stop', 'stop', () => { post('/api/stop', {}); j.stopping = true; drawYoutubeJob(); }), { disabled: j.stopping })] : job?.running ? [pill('run', `Đang quét ${APPS[job.kind][0]}, chờ xong mới quét được`)] : []));
    box.replaceChildren(...(j?.running ? [card('t-page', 'globe', `Đã xong ${done.length}/${steps.length} bước`, el('span', {}, el('span', { className: 'num t-ad' }, n(j.progress?.ads ?? 0)), ' video'), el('div', { className: 'pad' }, track(done.length, steps.length)), table('steps', [['Bước'], ['Video mới', 'n'], ['Trạng thái']], [...steps.filter((s) => s.state === 'run'), ...done.slice(-6).reverse()].map((s) => el('tr', {}, el('td', {}, label(s), el('span', { className: 'sub' }, s.error ?? s.name)), el('td', { className: 'n num t-ad' }, n(s.got)), el('td', {}, pill(...STEP[s.state]))))))] : []));
  }

  /* Báo cáo */
  async function reportsView(id) {
    if (id) {
      const f = el('iframe', { title: 'Báo cáo' });
      f.onload = paintFrame;
      if (window.DEMO_REPORT) f.srcdoc = window.DEMO_REPORT; else f.src = `/bao-cao/${id}`;
      return show(true, el('div', { className: 'crumb head' }, el('a', { href: '#/bao-cao' }, 'Tất cả báo cáo'), el('div', { className: 'acts' }, btn('Xem theo page', 'store', '', go(`#/page/${id}`)), btn('In hoặc lưu PDF', 'file', '', () => f.contentWindow.print()))), f);
    }
    const all = await list(); if (!all.length) return empty('Báo cáo');
    show(false, title('Báo cáo', 'Mỗi lượt quét tạo một báo cáo. Quét lại cùng từ khóa để bổ sung phần còn thiếu.'), el('section', { className: 'card' }, table('', [['Sản phẩm'], ['Thời gian'], ['Quảng cáo', 'n'], ['Page', 'n'], ['Dữ liệu']], all.map((r) => el('tr', {}, el('td', {}, el('a', { href: `#/bao-cao/${r.id}` }, r.keywords.join(', '))), el('td', { style: 'white-space:nowrap' }, when(r.time)), el('td', { className: 'n num t-ad' }, n(r.ads)), el('td', { className: 'n num t-page' }, n(r.pages)), el('td', {}, pill(...(STATUS[r.status] ?? ['bad', r.status]))))))));
  }

  const paintFrame = () => { try { $('iframe').contentDocument.documentElement.dataset.theme = document.documentElement.dataset.theme; } catch { /* không có khung báo cáo */ } };
  $('#theme').onclick = () => { const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'; document.documentElement.dataset.theme = t; try { localStorage.theme = t; } catch { /* trình duyệt chặn lưu */ } paintFrame(); };
  const VIEWS = { 'tong-quan': homeView, quet: scanView, page: pagesView, 'quang-cao': adsView, tiktok: tiktokView, youtube: youtubeView, 'bao-cao': reportsView };
  const route = async () => {
    const [v, id] = location.hash.slice(2).split('/'), key = VIEWS[v] ? v : 'tong-quan', at = location.hash;
    for (const a of document.querySelectorAll('#side nav a')) a.hash === `#/${key}` ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current');
    try { await VIEWS[key](id); } catch (e) { if (at === location.hash) show(false, el('h1', {}, 'Không tải được'), el('p', { className: 'bad' }, `${e.message}. Kiểm tra cửa sổ terminal của app còn chạy không.`)); }
  };
  addEventListener('hashchange', route);
  route(); poll();
}

const NAV = [['tong-quan', 'home', 'Tổng quan'], ['quet', 'search', 'Quét'], ['page', 'store', 'Page'], ['quang-cao', 'ad', 'Quảng cáo'], ['tiktok', 'video', 'TikTok'], ['youtube', 'globe', 'YouTube'], ['bao-cao', 'file', 'Báo cáo']];
const body = (extra = '', demo = '') => `${demo}<aside id="side"><div class="brand"><span><img src="${LOGO}" alt=""></span><div><b>NTV</b><small>Nghiên cứu sản phẩm</small></div></div>
<nav aria-label="Chính" style="display:contents">${NAV.map(([h, i, t]) => `<a href="#/${h}">${icon(i)}${t}</a>`).join('')}</nav>
<div class="grow"></div><button id="theme" type="button" class="btn">${icon('moon')}Đổi nền sáng, tối</button><a id="mini" href="#/quet" role="status"></a></aside><main id="main"></main>${extra}<script>(${client})(${JSON.stringify(ICONS)}, ${JSON.stringify(REGIONS)}, ${searchCost([], 1)})</script>`;

export const APP = page('NTV, nghiên cứu sản phẩm', CSS, body());

/** Bản dùng thử trong một file: cùng giao diện, dữ liệu của một báo cáo thật, không gọi mạng. */
export function demoPage({ item, report, html, tiktok = null, youtube = null }) {
  const data = JSON.stringify({ item, report, html, tiktok, youtube }).replace(/</g, '\\u003c');
  const mock = `<script>(()=>{const D=${data};window.DEMO_REPORT=D.html;
const idle={running:false,logs:[],id:null,progress:null,error:null,stopping:false};let start=0,stop=0;const S=D.report.steps,order=['main','related','page','inside','slice'],seq=S.filter(s=>order.includes(s.kind)).sort((a,b)=>order.indexOf(a.kind)-order.indexOf(b.kind)),T=700;
const job=()=>{if(!start)return idle;const i=Math.floor(((stop||Date.now())-start)/T),end=stop||i>=seq.length;
return{...idle,running:!end,id:end?D.item.id:null,logs:[...seq.slice(0,i).filter(s=>s.total!=null).map(s=>s.label+' ['+s.name+']: '+s.got+'/'+s.total),...(end?['Mô phỏng xong. Báo cáo dùng dữ liệu của lượt quét thật.']:[])],progress:{current:seq[Math.min(i,seq.length-1)]?.label??'',deadline:start+20*6e4,ads:Math.round(D.report.ads.length*Math.min(1,i/seq.length)),steps:seq.map((s,x)=>x<i?s:{...s,state:x===i&&!end?'run':'wait',got:null,total:null})}}};
window.fetch=async(u,o)=>{const ok=x=>new Response(JSON.stringify(x),{status:200});if(o?.method==='POST'){if(u==='/api/tiktok'||u==='/api/lich'||u.startsWith('/api/youtube'))return new Response('Chỉ dùng được trong app thật.',{status:400});if(u==='/api/job'){start=Date.now();stop=0}else stop=Date.now();return ok({})}return ok(u==='/api/job'?job():u==='/api/reports'?[D.item]:u==='/api/tiktok'?D.tiktok:u.startsWith('/api/youtube')?{hasKey:true,searches:0,scans:[],result:D.youtube}:u==='/api/lich'?{enabled:false,time:'02:00',minutes:240}:D.report)}})()</script>`;
  return page('Nghiên cứu sản phẩm, bản dùng thử', CSS, body(mock, '<p id="demo" class="small">Bản dùng thử: số liệu là của một lượt quét thật, còn phần quét chỉ mô phỏng nhanh, không gọi Facebook.</p>')).replace('<body>', '<body class="demo">');
}
