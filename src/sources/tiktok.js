import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdir, readdir, readFile, rename, writeFile } from 'node:fs/promises';
import { coresOf } from './metaAds.js';
import { matchesAny } from '../text.js';

const HANDLE = /^[A-Za-z0-9_.]{2,24}$/;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/** "@kenh", "kenh" hoặc link kênh/video TikTok → "kenh". Không hợp lệ → null. */
export function parseHandle(s) {
  const t = String(s ?? '').trim();
  const h = t.match(/^(?:https?:\/\/)?(?:www\.|m\.)?tiktok\.com\/@([^/?#]+)/i)?.[1] ?? t.replace(/^@/, '');
  return HANDLE.test(h) && !h.endsWith('.') ? h.toLowerCase() : null;
}

/** Kênh TikTok mà các page bán hàng tự ghi trong quảng cáo Facebook. */
export function handlesFromAds(ads) {
  const out = new Map();
  for (const a of ads) {
    for (const m of `${a.text ?? ''}\n${a.link ?? ''}`.matchAll(/tiktok\.com\/@([\w.]+)|tik\s?tok[^\n@]{0,20}@([\w.]+)/gi)) {
      const h = parseHandle((m[1] ?? m[2]).replace(/\.+$/, ''));
      if (h && !out.has(h)) out.set(h, a.page);
    }
  }
  return out;
}

const count = (n) => (Number.isFinite(n) ? n : null);

/** Một dòng JSON của yt-dlp → video. */
export function fromYtdlp(d, handle) {
  return {
    id: String(d.id), handle, name: d.channel || handle, text: d.description || d.title || '',
    date: d.timestamp ? new Date(d.timestamp * 1000).toISOString().slice(0, 10) : null, seconds: count(d.duration),
    views: count(d.view_count), likes: count(d.like_count), comments: count(d.comment_count), shares: count(d.repost_count), saves: count(d.save_count),
    url: `https://www.tiktok.com/@${handle}/video/${d.id}`,
  };
}

/** Video trong phản hồi tìm kiếm của trang TikTok. */
export function fromSearch(json) {
  const out = [];
  const walk = (o) => {
    if (!o || typeof o !== 'object') return;
    const h = parseHandle(o.author?.uniqueId);
    if (h && o.id && typeof o.desc === 'string') {
      const s = o.statsV2 ?? o.stats ?? {}, c = (v) => (v == null ? null : count(Number(v)));
      out.push({
        id: String(o.id), handle: h, name: o.author.nickname || h, text: o.desc,
        date: o.createTime ? new Date(o.createTime * 1000).toISOString().slice(0, 10) : null, seconds: count(o.video?.duration),
        views: c(s.playCount), likes: c(s.diggCount), comments: c(s.commentCount), shares: c(s.shareCount), saves: c(s.collectCount),
        url: `https://www.tiktok.com/@${h}/video/${o.id}`,
      });
      return;
    }
    for (const k in o) walk(o[k]);
  };
  walk(json);
  return out;
}

const YTDLP = () => process.env.YTDLP_PATH || [`bin/yt-dlp${process.platform === 'win32' ? '.exe' : ''}`].find(existsSync) || 'yt-dlp';
export const NO_YTDLP = 'Chưa cài yt-dlp. Xem mục TikTok trong README để cài';

const BROKEN = 'yt-dlp không chạy được trên máy này. Xem mục TikTok trong README';

/** Tắt cả tiến trình con: trên Windows, yt-dlp.exe chạy phần chính trong một tiến trình con riêng. */
function killTree(p) {
  if (process.platform === 'win32') spawn('taskkill', ['/pid', String(p.pid), '/T', '/F'], { windowsHide: true }).on('error', () => p.kill());
  else p.kill();
}

/** Chạy yt-dlp không qua shell. Trả về { code, out, err }. */
function ytdlp(args, { signal = {}, timeout = 180000 } = {}) {
  return new Promise((resolve, reject) => {
    const p = spawn(YTDLP(), ['--no-config', ...args], { windowsHide: true });
    let out = '', err = '', timedOut = false, killedAt = 0;
    const t0 = Date.now();
    const finish = (code) => { clearInterval(watch); resolve({ code, out, err: timedOut ? 'Quá thời gian chờ' : err }); };
    const watch = setInterval(() => {
      if (killedAt) { if (Date.now() - killedAt > 3000) { p.stdout.destroy(); p.stderr.destroy(); finish(1); } return; }
      timedOut = Date.now() - t0 > timeout;
      if (signal.stop || timedOut) { killedAt = Date.now(); killTree(p); }
    }, 300);
    p.stdout.setEncoding('utf8').on('data', (d) => { out += d; });
    p.stderr.setEncoding('utf8').on('data', (d) => { err = (err + d).slice(-4000); });
    p.on('error', (e) => { clearInterval(watch); reject(new Error(e.code === 'ENOENT' ? NO_YTDLP : BROKEN)); });
    p.on('close', (code, sig) => {
      if (sig && !killedAt) { clearInterval(watch); reject(new Error(BROKEN)); } // macOS chặn thì hệ điều hành tắt ngay
      else finish(code);
    });
  });
}

const reason = (err) => {
  if (/private/i.test(err)) return 'Kênh để riêng tư';
  if (/not find|unable to find|404|does not exist|secondary user ID/i.test(err)) return 'Không tìm thấy kênh hoặc kênh bị giới hạn';
  if (/403|429|captcha|blocked|rate/i.test(err)) return 'TikTok từ chối hoặc giới hạn tốc độ';
  return err.match(/ERROR: (.*)/)?.[1]?.slice(0, 160) || 'TikTok không trả dữ liệu';
};

export async function listChannel(handle, { limit, signal }) {
  const r = await ytdlp(['--flat-playlist', '--ignore-errors', '-I', `1:${limit}`, '-j', '--', `https://www.tiktok.com/@${handle}`], { signal });
  const videos = r.out.split('\n').flatMap((l) => { try { return [fromYtdlp(JSON.parse(l), handle)]; } catch { return []; } });
  return { videos, error: videos.length || signal?.stop ? (r.code && !signal?.stop ? reason(r.err) : null) : reason(r.err) };
}

const downloading = new Map(); // bấm tải hai lần thì dùng chung một lượt, tránh ghi đè cùng một file
export function downloadVideo(video, dir = 'data/video', get = ytdlp) {
  if (!downloading.has(video.id)) downloading.set(video.id, fetchVideo(video, dir, get).finally(() => downloading.delete(video.id)));
  return downloading.get(video.id);
}

async function fetchVideo(video, dir, get) {
  await mkdir(dir, { recursive: true });
  const done = async () => (await readdir(dir)).find((f) => f.startsWith(`${video.id}.`) && !/\.(part|ytdl|temp)$/.test(f));
  const have = await done();
  if (have) return `${dir}/${have}`;
  const r = await get(['--no-playlist', '-f', 'b[ext=mp4]/b', '--max-filesize', '500M', '-o', `${dir}/${video.id}.%(ext)s`, '--', video.url]);
  const f = await done();
  if (r.code || !f) throw new Error(reason(r.err));
  return `${dir}/${f}`;
}

/**
 * Tìm kênh theo từ khóa bằng cửa sổ trình duyệt mà người dùng tự đăng nhập và tự giải captcha.
 * App chỉ đọc kết quả trang hiện ra, phiên đăng nhập nằm ở data/tiktok-trinh-duyet trên máy này.
 */
export async function searchInBrowser(chromium, { keywords, log, signal, wait = 240000, scrolls = 8, delay = 4000 }) {
  const ctx = await chromium.launchPersistentContext('data/tiktok-trinh-duyet', { headless: false, locale: 'vi-VN', viewport: null });
  const found = new Map();
  try {
    const page = ctx.pages()[0] ?? await ctx.newPage();
    page.on('response', async (r) => {
      if (!/\/api\/search\/(item|general)/.test(r.url())) return;
      const j = await r.json().catch(() => null);
      for (const v of fromSearch(j)) found.set(v.id, v);
    });
    let opened = 0, lastError = null;
    for (const [i, k] of keywords.entries()) {
      if (signal.stop || page.isClosed()) break;
      const start = found.size;
      try {
        // Trang tải chậm hay lỗi vẫn chờ tiếp, vì người dùng có thể đang đăng nhập.
        await page.goto(`https://www.tiktok.com/search/video?q=${encodeURIComponent(k)}`, { timeout: 45000, waitUntil: 'domcontentloaded' })
          .then(() => { opened++; }, (e) => { lastError = e; });
        if (!i) log('Cửa sổ TikTok đã mở. Nếu được hỏi, anh đăng nhập hoặc giải captcha trong đó, app sẽ tự chạy tiếp');
        const until = Date.now() + (i ? 60000 : wait);
        while (found.size === start && Date.now() < until && !signal.stop && !page.isClosed()) await sleep(1000);
        for (let n = 0, idle = 0; n < scrolls && idle < 2 && found.size > start && !signal.stop && !page.isClosed(); n++) {
          const before = found.size;
          await page.mouse.wheel(0, 4000);
          await sleep(delay);
          idle = found.size > before ? 0 : idle + 1;
        }
      } catch (e) { lastError = e; }
      log(`Tìm "${k}": ${found.size - start} video mới`);
    }
    if (page.isClosed()) log('Cửa sổ TikTok đã đóng, dừng tìm kênh mới');
    if (!found.size && !opened && lastError) throw lastError;
  } finally {
    await ctx.close().catch(() => {});
  }
  return [...found.values()];
}

export async function openTiktokStore(dir = 'data') {
  const file = `${dir}/kho-tiktok.json`;
  let data = { videos: {} };
  try { data = JSON.parse(await readFile(file, 'utf8')); } catch (e) { if (e.code !== 'ENOENT') throw e; }
  return {
    ...data,
    /** Lưu video, giữ lại số view các lần trước để thấy tăng trưởng. */
    add(videos, now = new Date().toISOString()) {
      let fresh = 0;
      for (const v of videos) {
        const old = data.videos[v.id], day = now.slice(0, 10);
        if (!old) fresh++;
        const history = (old?.history ?? []).filter((h) => h.day !== day);
        if (v.views != null) history.push({ day, views: v.views });
        data.videos[v.id] = { ...v, firstSeen: old?.firstSeen ?? now, lastSeen: now, history: history.slice(-60) };
      }
      return fresh;
    },
    async save() {
      await mkdir(dir, { recursive: true });
      await writeFile(`${file}.tmp`, JSON.stringify(data));
      // Windows đôi khi khóa file trong chốc lát (phần mềm diệt virus), thử lại vài lần.
      for (let i = 0; ; i++) {
        try { return await rename(`${file}.tmp`, file); } catch (e) {
          if (i >= 5 || !['EPERM', 'EACCES', 'EBUSY'].includes(e.code)) throw e;
          await sleep(200 * (i + 1));
        }
      }
    },
  };
}

/** Video nói đúng sản phẩm: khớp cụm từ khóa, hoặc có phần đầu từ khóa ở kênh đã có video khớp. Kênh nhập tay không được tin sẵn. */
export function relevantVideos(videos, keywords) {
  const good = new Set([...videos.filter((v) => matchesAny(`${v.text}\n${v.name}`, keywords)).map((v) => v.handle)]);
  const cores = coresOf(keywords);
  return videos.filter((v) => matchesAny(v.text, keywords) || (good.has(v.handle) && matchesAny(v.text, cores)));
}

const engagement = (v) => (v.views ? ((v.likes ?? 0) + (v.comments ?? 0) + (v.shares ?? 0) + (v.saves ?? 0)) / v.views : null);

export async function scanTiktok({
  keywords, channels = [], ads = [], limit = 100, delay = 5000, store, search = null,
  log = () => {}, onProgress = () => {}, signal = {}, list = listChannel,
}) {
  const queue = new Map(); // kênh → nguồn tìm ra
  for (const h of channels) queue.set(h, 'Anh nhập');
  for (const [h, page] of handlesFromAds(ads)) if (!queue.has(h)) queue.set(h, `Quảng cáo Facebook của ${page}`);
  for (const v of relevantVideos(Object.values(store.videos), keywords)) if (!queue.has(v.handle)) queue.set(v.handle, 'Đã biết từ lần trước');

  const ids = new Set();
  const save = () => store.save().catch((e) => log(`Chưa lưu được dữ liệu: ${e.message}`));
  let searchError = null, searched = 0;
  if (search && !signal.stop) {
    onProgress({ current: 'Tìm kênh mới trên TikTok', steps: [], ads: 0 });
    try {
      const xs = await search({ keywords, log, signal });
      searched = xs.length;
      store.add(xs);
      xs.forEach((v) => ids.add(v.id));
      await save();
      for (const v of relevantVideos(xs, keywords)) if (!queue.has(v.handle)) queue.set(v.handle, 'Tìm theo từ khóa');
    } catch (e) { searchError = e.message.split('\n')[0]; log(`Không tìm được kênh mới: ${searchError}`); }
  }

  const steps = [...queue].map(([handle, source]) => ({ kind: 'channel', label: `@${handle}`, handle, name: source, state: 'wait', got: null, total: null }));
  let failed = 0, stopped = null;
  const tell = (current) => onProgress({ current, steps: steps.map((s) => ({ ...s })), ads: relevantVideos([...ids].map((i) => store.videos[i]), keywords).length });
  for (const s of steps) {
    if (signal.stop) break;
    s.state = 'run'; tell(s.label);
    let r;
    try { r = await list(s.handle, { limit, signal }); } catch (e) { r = { videos: [], error: e.message, fatal: [NO_YTDLP, BROKEN].includes(e.message) }; }
    const fresh = store.add(r.videos);
    r.videos.forEach((v) => ids.add(v.id));
    Object.assign(s, { state: r.videos.length ? 'done' : 'fail', got: r.videos.length, total: r.videos.length, error: r.error, capped: r.videos.length >= limit });
    log(`${s.label}: ${r.videos.length} video, ${fresh} mới${r.error ? `, ${r.error}` : ''}`);
    if (r.videos.length) await save();
    if (r.fatal) { stopped = r.error; break; }
    failed = /từ chối|giới hạn tốc độ/.test(r.error ?? '') ? failed + 1 : 0;
    if (failed >= 3) { stopped = 'TikTok từ chối liên tục'; break; }
    tell(s.label);
    if (s !== steps.at(-1)) for (let t = 0; t < delay && !signal.stop; t += 250) await sleep(250);
  }
  if (signal.stop) stopped = 'Người dùng dừng';

  if (ids.size) await save();
  const all = [...ids].map((i) => store.videos[i]);
  const videos = relevantVideos(all, keywords).map((v) => {
    const first = v.history[0], last = v.history.at(-1);
    return { ...v, history: undefined, rate: engagement(v), growth: first && first.day !== last.day ? { since: first.day, views: last.views - first.views } : null };
  }).sort((a, b) => (b.views ?? 0) - (a.views ?? 0));
  return {
    keywords, date: new Date().toISOString(), limit, stopped, searchError, searched, usedSearch: Boolean(search), read: all.length, videos,
    channels: steps.map((s) => {
      const mine = videos.filter((v) => v.handle === s.handle);
      return { handle: s.handle, name: all.find((v) => v.handle === s.handle)?.name ?? s.handle, source: s.name, state: s.state, error: s.error ?? null, read: s.got ?? 0, capped: Boolean(s.capped), relevant: mine.length, views: mine.reduce((n, v) => n + (v.views ?? 0), 0) };
    }).sort((a, b) => b.relevant - a.relevant || b.views - a.views),
  };
}
