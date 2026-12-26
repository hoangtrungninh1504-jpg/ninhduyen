import { matchesAny, normalize } from '../text.js';

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
export const isRateLimited = (s) => s.includes('"code":1675004') || s.includes('Rate limit exceeded');

/** Gom quảng cáo và tổng số kết quả từ một khối JSON bất kỳ của Ad Library. */
export function collect(json) {
  const ads = [];
  let total = null;
  const walk = (o) => {
    if (!o || typeof o !== 'object') return;
    if (typeof o.search_results_connection?.count === 'number') total = o.search_results_connection.count;
    if (o.ad_archive_id && o.snapshot) return void ads.push(toAd(o));
    for (const k in o) walk(o[k]);
  };
  walk(json);
  return { ads, total };
}

function toAd(o) {
  const s = o.snapshot;
  const cards = s.cards ?? [];
  const text = [s.title, s.body?.text, s.link_description, ...cards.flatMap((c) => [c.title, c.body])]
    .filter(Boolean).join('\n');
  return {
    id: String(o.ad_archive_id),
    pageId: String(o.page_id ?? s.page_id ?? ''),
    page: o.page_name ?? s.page_name ?? '',
    pageLikes: s.page_like_count ?? null,
    text,
    link: s.link_url ?? cards.find((c) => c.link_url)?.link_url ?? null,
    start: o.start_date ? new Date(o.start_date * 1000).toISOString().slice(0, 10) : null,
    platforms: o.publisher_platform ?? [],
    media: s.videos?.length || cards.some((c) => c.video_hd_url || c.video_sd_url) ? 'video' : 'ảnh',
    url: `https://www.facebook.com/ads/library/?id=${o.ad_archive_id}`,
  };
}

export function parseHtml(html) {
  const ads = [];
  let total = null;
  for (const m of html.matchAll(/<script type="application\/json"[^>]*>(.*?)<\/script>/gs)) {
    if (!m[1].includes('search_results_connection')) continue;
    try {
      const r = collect(JSON.parse(m[1]));
      ads.push(...r.ads);
      total = r.total ?? total;
    } catch { /* khối không phải JSON hợp lệ */ }
  }
  return { ads, total };
}

export function parseGraphql(body) {
  const ads = [];
  for (const line of body.split('\n')) {
    try { ads.push(...collect(JSON.parse(line)).ads); } catch { /* bỏ qua dòng hỏng */ }
  }
  return ads;
}

const DAY = 864e5;
const LIVE = 36 * 36e5; // chỉ coi là đang chạy nếu vừa thấy trong 36 giờ
const isoDay = (t) => new Date(t).toISOString().slice(0, 10);

/** Các bộ lọc chia nhỏ một từ khóa; mỗi lát cho ra một danh sách đầu khác nhau. */
export function slicesFor(keyword, now = Date.now()) {
  const out = [{ name: 'tất cả', main: true, scroll: true }];
  const before = (d) => isoDay(now - d * DAY);
  const add = (name, { days, media, platform } = {}) => out.push({
    name, days, platform,
    maxStart: days ? before(days) : null,
    params: {
      ...(days && { 'start_date[max]': before(days) }),
      ...(media && { media_type: media }),
      ...(platform && { 'publisher_platforms[0]': platform }),
    },
  });
  for (const d of [90, 30, 14, 60, 180, 365]) add(`có từ trước ${d} ngày`, { days: d });
  for (const p of ['threads', 'instagram', 'messenger', 'audience_network']) add(p, { platform: p });
  for (const m of ['image', 'video']) {
    add(m, { media: m });
    for (const d of [30, 90]) add(`${m}, trước ${d} ngày`, { media: m, days: d });
  }
  return out.map((s) => ({
    ...s, keyword, label: keyword, key: `kw|${normalize(keyword)}|${s.name}`,
    params: { search_type: 'keyword_exact_phrase', q: keyword, ...s.params },
  }));
}

const coresOf = (keywords) =>
  keywords.map((k) => k.trim().split(/\s+/)).filter((w) => w.length >= 4).map((w) => w.slice(0, 3).join(' '));

/** Page bán đúng sản phẩm: tên page hoặc ít nhất một quảng cáo khớp từ khóa. */
export const sellerPages = (ads, keywords) =>
  new Map(ads.filter((a) => matchesAny(a.text, keywords) || matchesAny(a.page, keywords)).map((a) => [a.pageId, a.page]));

/**
 * relevant: nội dung khớp cụm từ khóa, hoặc thuộc page bán đúng sản phẩm và có nhắc phần đầu từ khóa.
 * unsure: Meta trả về cho từ khóa này nhưng chữ trong quảng cáo không đủ để kết luận.
 */
export function markRelevant(ads, keywords, keywordIds = new Set()) {
  const pages = sellerPages(ads, keywords);
  const cores = coresOf(keywords);
  return ads.map((a) => {
    const relevant = matchesAny(a.text, keywords) || (pages.has(a.pageId) && matchesAny(a.text, cores));
    return { ...a, relevant, unsure: !relevant && keywordIds.has(a.id) };
  });
}

/** Mở một trang kết quả. total = null: không đọc được. error: lỗi mạng, giữ lại phần đã đọc. */
async function openSlice(browser, slice, { country, delay, max, scroll }) {
  const found = new Map();
  let total = null, limited = false, scrollLimited = false, scrolling = false, error = null, ctx;
  try {
    ctx = await browser.newContext({ locale: 'vi-VN', viewport: { width: 1300, height: 1000 } });
    const page = await ctx.newPage();
    page.on('response', async (r) => {
      if (!r.url().includes('/api/graphql')) return;
      const body = await r.text().catch(() => '');
      if (isRateLimited(body)) {
        if (scrolling) scrollLimited = true; else limited = true;
      } else for (const a of parseGraphql(body)) found.set(a.id, a);
    });
    const q = new URLSearchParams({ active_status: 'active', ad_type: 'all', country, media_type: 'all', ...slice.params });
    await page.goto(`https://www.facebook.com/ads/library/?${q}`, { timeout: 45000 });
    await page.waitForFunction(
      () => /ID thư viện|Library ID|Không có quảng cáo nào|No ads match/.test(document.body?.innerText ?? ''),
      null, { timeout: 15000 }).catch(() => {});
    const first = parseHtml(await page.content());
    total = first.total;
    for (const a of first.ads) found.set(a.id, a);
    let idle = 0;
    while (scroll && found.size && found.size < Math.min(max, total ?? max) && idle < 3 && !scrollLimited) {
      const before = found.size;
      scrolling = true;
      await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
      for (let t = 0; t < delay && !scrollLimited; t += 250) await sleep(250);
      idle = found.size > before ? 0 : idle + 1;
    }
  } catch (e) {
    error = e.message.split('\n')[0];
  } finally {
    await ctx?.close().catch(() => {}); // đóng ngay để trang không tự gọi lại khi đang bị giới hạn
  }
  return { total, ads: [...found.values()], limited, scrollLimited, error };
}

export async function metaAds(browser, {
  keywords, country, store, max = 2000, delay = 6000, cooldown = 45000, minutes = 20,
  log = () => {}, onProgress = () => {}, open = openSlice, signal = {}, now = Date.now,
}) {
  const deadline = now() + minutes * 60000;
  const active = () => now() < deadline && !signal.stop;
  const pause = async (ms) => { for (let t = 0; t < ms && active(); t += 250) await sleep(Math.min(250, ms - t)); };
  const live = (id) => store.ads[id] && now() - new Date(store.ads[id].lastSeen) < LIVE;
  const liveAds = () => Object.values(store.ads).filter((a) => live(a.id));

  const slices = keywords.flatMap((k) => slicesFor(k, now()));
  const idsOf = (k) => new Set(slices.filter((s) => s.keyword === k).flatMap((s) => store.slices[s.key]?.ids ?? []).filter(live));
  const totalOf = (k) => {
    const e = store.slices[slices.find((s) => s.keyword === k && s.main).key];
    return e && now() - new Date(e.at) < LIVE ? e.total : null;
  };
  const covered = (k) => totalOf(k) !== null && idsOf(k).size >= Math.min(totalOf(k), max);

  /** Số 0 là đáng ngờ nếu trái với quảng cáo đã biết. */
  const contradicted = (s) => {
    if (s.pageId) return true; // page chỉ được quét khi đã có quảng cáo đang chạy
    return [...idsOf(s.keyword)].some((id) => {
      const a = store.ads[id];
      return (!s.maxStart || (a.start && a.start < s.maxStart)) &&
        (!s.platform || a.platforms?.some((p) => p.toLowerCase() === s.platform)) &&
        !s.params.media_type;
    }) || (s.params.media_type && (totalOf(s.keyword) ?? 0) > 5);
  };
  // Kho cũ có thể chứa số 0 giả: bỏ đi để quét lại.
  for (const s of slices) if (store.slices[s.key]?.total === 0 && contradicted(s)) delete store.slices[s.key];

  const tasks = new Map();
  const addTask = (s, rank) => {
    if (tasks.has(s.key)) return;
    const e = store.slices[s.key];
    const fresh = e && now() - new Date(e.at) < DAY;
    const got = fresh ? e.ids.filter(live).length : 0;
    if (fresh && got >= e.total) return void tasks.set(s.key, { s, done: true });
    // Lát chưa quét đi trước, lát mới lấy được một phần trong 24 giờ qua để sau.
    tasks.set(s.key, { s, rank: rank + (fresh ? 30 : 0), tries: 0, done: false });
  };
  for (const k of keywords) slicesFor(k, now()).forEach((s, i) => addTask(s, s.main ? 0 : 10 + i));
  const addPages = () => {
    for (const [id, page] of sellerPages(liveAds(), keywords))
      addTask({ key: `page|${id}`, pageId: id, name: 'cả page', label: page, scroll: true, params: { search_type: 'page', view_all_page_id: id } }, 14.5);
  };
  const next = () => {
    addPages();
    return [...tasks.values()]
      .filter((t) => !t.done && (t.s.main || t.s.pageId || (totalOf(t.s.keyword) !== null && !covered(t.s.keyword))))
      .sort((a, b) => a.rank - b.rank)[0];
  };
  const save = () => store.save().catch((e) => log(`Không lưu được dữ liệu: ${e.message}`));

  let strikes = 0, netErrors = 0, scrollBlocks = 0, stopped = null, visits = 0, fresh = 0;
  const started = now();
  const report = (current) => {
    const pages = [...tasks.values()].filter((t) => t.s.pageId);
    onProgress({
      current, started, deadline, ads: liveAds().filter((a) => matchesAny(a.text, keywords)).length,
      searches: keywords.map((k) => ({ keyword: k, total: totalOf(k), got: idsOf(k).size })),
      pagesDone: pages.filter((t) => t.done).length, pagesTotal: pages.length,
    });
  };
  while (active() && !stopped) {
    const t = next();
    if (!t) break;
    report(`${t.s.label}, ${t.s.name}`);
    const { s } = t;
    visits++;
    const r = await open(browser, s, { country, delay, max, scroll: s.scroll && scrollBlocks < 2 });
    const added = store.add(r.ads, new Date(now()).toISOString());
    fresh += added;
    t.tries++;
    if (r.scrollLimited) scrollBlocks++; // cuộn bị từ chối hai lần thì thôi cuộn trong lượt này
    const total = r.total === null && r.ads.length ? r.ads.length : r.total;
    const old = store.slices[s.key];
    const badZero = total === 0 && (r.limited || contradicted(s) || (s.main && (t.tries < 3 || old?.total > 0)));

    if (total === null || badZero) {
      t.rank += 50; // thử lại sau, không chặn các lát khác
      if (t.tries >= 3) t.done = true;
      if (r.error) {
        log(`${s.label} [${s.name}]: lỗi kết nối, ${r.error}`);
        if (++netErrors >= 4) stopped = 'Không kết nối được Facebook';
        else await pause(Math.min(delay, 5000));
        continue;
      }
      if (++strikes >= 8) { stopped = 'Facebook giới hạn liên tục'; break; }
      const wait = cooldown * 2 ** Math.min(Math.floor((strikes - 1) / 2), 2);
      log(`${s.label} [${s.name}]: Facebook không trả kết quả thật, nghỉ ${Math.round(wait / 1000)} giây rồi thử lại sau`);
      await pause(wait);
      continue;
    }

    netErrors = strikes = 0;
    t.done = true;
    const ids = [...new Set([...(old?.ids ?? []), ...r.ads.map((a) => a.id)])].filter(live);
    store.slices[s.key] = { total, ids, at: new Date(now()).toISOString() };
    await save();
    log(`${s.label} [${s.name}]: ${ids.length}/${total}, thêm ${added} mới (tổng ${liveAds().length})`);
    await pause(r.scrollLimited ? cooldown : delay);
  }
  if (visits) await save();
  addPages();
  if (!stopped && signal.stop) stopped = 'Người dùng dừng';
  if (!stopped && next()) stopped = 'Hết thời gian quét';

  const searches = keywords.map((k) => ({ keyword: k, total: totalOf(k), got: idsOf(k).size, complete: covered(k) }));
  const pages = [...tasks.values()].filter((t) => t.s.pageId).map((t) => {
    const e = store.slices[t.s.key];
    const ids = (e?.ids ?? []).filter(live);
    return { id: t.s.pageId, page: t.s.label, total: e && ids.length ? e.total : null, got: ids.length, ids };
  });
  const keywordIds = new Set(keywords.flatMap((k) => [...idsOf(k)]));
  const wanted = new Set([...keywordIds, ...pages.flatMap((p) => p.ids)]);
  const ads = markRelevant(liveAds().filter((a) => wanted.has(a.id) || matchesAny(a.text, keywords)), keywords, keywordIds);
  const older = keywords.map((k) => {
    const e = store.slices[slices.find((s) => s.keyword === k && s.name === 'có từ trước 90 ngày').key];
    return { keyword: k, total: totalOf(k), older90: e && now() - new Date(e.at) < LIVE ? e.total : null };
  });
  const complete = searches.every((s) => s.complete) && pages.every((p) => p.total !== null && p.got >= p.total);
  const status = complete ? (ads.length ? 'ok' : 'empty') : ads.length ? 'partial' : 'blocked';
  return { status, stopped, visits, fresh, searches, older, pages: pages.map(({ ids, ...p }) => p), ads };
}
