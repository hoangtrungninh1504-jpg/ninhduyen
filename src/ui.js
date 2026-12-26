export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
export const num = (n) => (n == null ? '–' : Math.round(n).toLocaleString('vi-VN'));

const DARK = `color-scheme:dark;--plane:#0f1113;--card:#191b1e;--ink:#efefef;--soft:#a5abb3;--line:#303338;--field:#6b727b;--accent:#338ced;--link:#7db8f7;--btn:#1b64be;--track:#262b31;--good:#53c556;--warn:#fbb315;--bad:#f1797a`;
export const CSS = `
:root{color-scheme:light;--plane:#f5f6f8;--card:#fff;--ink:#191919;--soft:#5c636c;--line:#e2e5e9;--field:#858c95;--accent:#257de0;--link:#1757ac;--btn:#1757ac;--track:#e6edf5;--good:#006c10;--warn:#8a5a00;--bad:#b92526}
@media (prefers-color-scheme:dark){:root{${DARK}}}
*{box-sizing:border-box}html{scroll-padding-top:64px}
body{margin:0;font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;background:var(--plane);color:var(--ink)}
a{color:var(--link)}:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.wrap{max-width:1120px;margin:auto;padding:0 20px}
h1{font-size:28px;line-height:1.2;margin:0;text-wrap:balance}h2{font-size:19px;margin:0 0 4px}h3{font-size:15px;margin:0}
p{margin:0}.soft{color:var(--soft)}.small{font-size:13px}
section{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:20px;margin:16px 0}
section>.soft{margin-bottom:14px;max-width:75ch}
.state{font-weight:600;white-space:nowrap}.good{color:var(--good)}.warn{color:var(--warn)}.bad{color:var(--bad)}
.track{display:block;height:8px;background:var(--track);border-radius:4px;overflow:hidden}
.track>i{display:block;height:100%;background:var(--accent);border-radius:4px}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%}
th{font-size:13px;font-weight:600;color:var(--soft);text-align:left;white-space:nowrap}
th,td{padding:9px 12px 9px 0;border-bottom:1px solid var(--line);vertical-align:top}tr:last-child td{border-bottom:0}
.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
input,select,button{font:inherit;color:inherit}
input,select{padding:9px 10px;border:1px solid var(--field);border-radius:6px;background:var(--card)}
button{padding:10px 18px;border:1px solid var(--btn);border-radius:6px;background:var(--btn);color:#fff;font-weight:600;cursor:pointer}
button.alt{background:transparent;color:var(--link);border-color:var(--field)}button:disabled{opacity:.55;cursor:default}[hidden]{display:none!important}`;

export const bar = (value, max) =>
  `<span class="track" aria-hidden="true"><i style="width:${max > 0 ? Math.min(100, (value / max) * 100).toFixed(1) : 0}%"></i></span>`;

export const page = (title, css, body) => `<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(title)}</title><style>${CSS}${css}</style></head><body>${body}</body></html>`;
