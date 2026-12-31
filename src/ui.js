import { readFileSync } from 'node:fs';

export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
export const num = (n) => (n == null ? '–' : Math.round(n).toLocaleString('vi-VN'));
export const LOGO = `data:image/png;base64,${readFileSync(new URL('../assets/logo.png', import.meta.url)).toString('base64')}`;

// Nét vẽ theo bộ biểu tượng Lucide (giấy phép ISC), cùng bộ NTV APP đang dùng.
export const ICONS = {
  home: '<rect width="7" height="9" x="3" y="3" rx="1"/><rect width="7" height="5" x="14" y="3" rx="1"/><rect width="7" height="9" x="14" y="12" rx="1"/><rect width="7" height="5" x="3" y="16" rx="1"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  store: '<path d="M4 11v9h16v-9M2 7l3-4h14l3 4v1a3 3 0 0 1-5 2 3 3 0 0 1-5 0 3 3 0 0 1-5 0 3 3 0 0 1-5-2zM9 20v-5h6v5"/>',
  ad: '<path d="m3 11 18-5v12L3 14zM11.6 16.8a3 3 0 1 1-5.8-1.6"/>',
  file: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7zM14 2v5h5M8 13h8M8 17h8"/>',
  clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
  price: '<path d="M12.6 2.6A2 2 0 0 0 11.2 2H4a2 2 0 0 0-2 2v7.200a2 2 0 0 0 .6 1.400l8.700 8.700a2.400 2.400 0 0 0 3.400 0l6.600-6.600a2.400 2.400 0 0 0 0-3.400z"/><circle cx="7.500" cy="7.500" r=".5"/>',
  link: '<path d="M10 13a5 5 0 0 0 7.500.500l3-3a5 5 0 0 0-7-7l-1.700 1.700M14 11a5 5 0 0 0-7.500-.500l-3 3a5 5 0 0 0 7 7l1.700-1.700"/>',
  zoom: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.300-4.300M11 8v6M8 11h6"/>',
  moon: '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9"/>',
  play: '<path d="m6 3 14 9-14 9z"/>', stop: '<rect width="14" height="14" x="5" y="5" rx="2"/>',
  video: '<path d="m22 8-6 4 6 4z"/><rect width="14" height="12" x="2" y="6" rx="2"/>', eye: '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12"/><circle cx="12" cy="12" r="3"/>', heart: '<path d="M19 14c1.500-1.500 3-3.200 3-5.500A5.500 5.500 0 0 0 12 5a5.500 5.500 0 0 0-10 3.500c0 2.300 1.500 4 3 5.500l7 7z"/>',
  globe: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20 15 15 0 0 1 0-20"/>', trend: '<path d="m22 7-8.500 8.500-5-5L2 17"/><path d="M16 7h6v6"/>',
  gauge: '<path d="m12 14 4-4M3.300 19a10 10 0 1 1 17.400 0"/>', cover: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
};
export const icon = (name) => `<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name]}</svg>`;

/* Bảng màu và thành phần theo NTV APP. Mỗi loại số liệu có một màu cố định ở mọi màn hình:
   t-ad quảng cáo, t-page page bán hàng, t-long thời gian chạy, t-price giá. */
export const CSS = `
:root{color-scheme:light;--plane:#f7f9fb;--card:#fff;--ink:#0b1018;--soft:#4a535e;--mute:#6b7480;--line:#dfe3e8;--hover:#f1f4f7;--accent:#2563eb;--fill:#2563eb;--fill-h:#1d4ed8;--good:#15803d;--warn:#b45309;--bad:#dc2626;
--ad:#2563eb;--page:#7c3aed;--long:#15803d;--price:#c2410c;--view:#0f766e;--react:#be185d;--tint:9%}
:root[data-theme=dark]{color-scheme:dark;--plane:#1c1f24;--card:#22262c;--ink:#e7ebf0;--soft:#acb3bc;--mute:#969ea8;--line:#323740;--hover:#2d323a;--accent:#8cb0fa;--fill:#2d6de9;--fill-h:#3a7bf5;--good:#4ac97e;--warn:#ecb246;--bad:#f36e68;
--ad:#8cb0fa;--page:#b79cf8;--long:#4ac97e;--price:#f0a06a;--view:#4fc7bb;--react:#f28ab8;--tint:14%}
.t-ad{--c:var(--ad)}.t-page{--c:var(--page)}.t-long{--c:var(--long)}.t-price{--c:var(--price)}.t-view{--c:var(--view)}.t-react{--c:var(--react)}
*{box-sizing:border-box}html{scroll-padding-top:64px}
body{margin:0;font:14px/1.5 "Segoe UI Variable Text","Segoe UI",Inter,system-ui,sans-serif;background:var(--plane);color:var(--ink);font-feature-settings:"tnum" 1}
a{color:var(--accent)}:focus-visible{outline:2px solid var(--accent);outline-offset:2px}[hidden]{display:none!important}
h1{font-size:21px;line-height:1.3;font-weight:650;margin:0}h2{font-size:15px;font-weight:650;margin:0;display:flex;align-items:center;gap:8px}h3{font-size:14px;font-weight:600;margin:0}p{margin:0}
.ic{width:18px;height:18px;flex:none}h2 .ic{color:var(--c,var(--mute))}
.soft{color:var(--soft)}.small{font-size:12.5px}.num{color:var(--c);font-weight:700}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;min-width:0}.card>header{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;justify-content:space-between;padding:12px 16px;border-bottom:1px solid var(--line)}.pad{padding:16px}
.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}
.stat{padding:16px;display:grid;grid-template-columns:auto 1fr;gap:0 14px;align-content:start}.stat>span{grid-row:1/3;width:44px;height:44px;border-radius:8px;display:grid;place-items:center;color:var(--c);background:color-mix(in srgb,var(--c) var(--tint),transparent)}.stat .ic{width:22px;height:22px}
.stat>span{align-self:start}.stat b{font-size:28px;line-height:1.15;font-weight:700;color:var(--c)}.stat b small{font-size:14px;font-weight:500}.stat p{color:var(--soft)}
.pill{display:inline-flex;align-items:center;gap:6px;white-space:nowrap;font-weight:500}.pill::before{content:"";width:7px;height:7px;border-radius:50%;background:currentColor}.good{color:var(--good)}.warn{color:var(--warn)}.bad{color:var(--bad)}.run{color:var(--accent)}.off{color:var(--mute)}
.track{display:block;height:8px;border-radius:4px;overflow:hidden;background:color-mix(in srgb,var(--c,var(--accent)) 14%,transparent)}.track>i{display:block;height:100%;border-radius:4px;background:var(--c,var(--accent))}
.bars>div{display:grid;grid-template-columns:minmax(0,5fr) 6fr minmax(46px,auto);gap:14px;align-items:center;padding:6px 0}.bars b{text-align:right;color:var(--c)}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%}th{font-size:12.5px;font-weight:600;color:var(--soft);text-align:left;white-space:nowrap;background:var(--plane)}
th,td{padding:9px 14px;border-bottom:1px solid var(--line);vertical-align:middle}tbody tr:last-child td{border-bottom:0}tbody tr:hover{background:var(--hover)}.n{text-align:right;white-space:nowrap}
input,select,button{font:inherit;color:inherit}input,select{height:36px;padding:0 11px;border:1px solid var(--line);border-radius:6px;background:var(--card)}input::placeholder{color:var(--mute)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;height:36px;padding:0 14px;border:1px solid var(--line);border-radius:6px;background:var(--card);font-weight:600;cursor:pointer;text-decoration:none;color:var(--ink);white-space:nowrap}.btn:hover{background:var(--hover)}
.btn.main{background:var(--fill);border-color:var(--fill);color:#fff}.btn.main:hover{background:var(--fill-h)}.btn.stop{color:var(--bad)}.btn:disabled{opacity:.45;cursor:not-allowed}.btn .ic{width:16px;height:16px}
summary{cursor:pointer;color:var(--accent);padding:10px 16px}`;

const THEME = `<script>try{document.documentElement.dataset.theme=localStorage.theme||(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light')}catch{document.documentElement.dataset.theme='light'}</script>`;

export const bar = (value, max) =>
  `<span class="track" aria-hidden="true"><i style="width:${max > 0 ? Math.min(100, (value / max) * 100).toFixed(1) : 0}%"></i></span>`;

export const page = (title, css, body) => `<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(title)}</title>${THEME}<style>${CSS}${css}</style></head><body>${body}</body></html>`;
