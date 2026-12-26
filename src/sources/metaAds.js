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
const isoDay = (t) => new Date(t).toISOString().slice(0, 10);

/** Các bộ lọc chia nhỏ một từ khóa. Ngày kết thúc càng lùi về trước thì chỉ còn quảng cáo cũ, nên mỗi lát ra danh sách khác nhau. */
export function slicesFor(keyword, now = Date.now()) {
  const out = [{ name: 'tất cả', params: {}, scroll: true }];
  const until = (d) => ({ 'start_date[max]': isoDay(now - d * DAY) });
  for (const d of [30, 90, 14, 180, 60, 365]) out.push({ name: `có từ trước ${d} ngày`, params: until(d) });
  for (const m of ['image', 'video']) {
    out.push({ name: m, params: { media_type: m } });
    for (const d of [30, 90]) out.push({ name: `${m}, trước ${d} ngày`, params: { media_type: m, ...until(d) } });
  }
  for (const p of ['instagram', 'messenger', 'audience_network', 'threads']) out.push({ name: p, params: { 'publisher_platforms[0]': p } });
  return out.map((s) => ({ ...s, key: `kw|${normalize(keyword)}|${s.name}`, params: { search_type: 'keyword_exact_phrase', q: keyword, ...s.params } }));
}

export const isRelevant = (a, keywords) => matchesAny(`${a.page}\n${a.text}`, keywords);

/** Quảng cáo đúng sản phẩm: khớp nguyên cụm từ khóa, hoặc thuộc page đã có quảng cáo khớp và có nhắc phần đầu từ khóa (vd "máy rửa bát"). */
export function markRelevant(ads, keywords) {
  const pages = new Set(ads.filter((a) => isRelevant(a, keywords)).map((a) => a.pageId));
  const cores = keywords.map((k) => k.trim().split(/\s+/)).filter((w) => w.length >= 4).map((w) => w.slice(0, 3).join(' '));
  return ads.map((a) => ({ ...a, relevant: isRelevant(a, keywords) || (pages.has(a.pageId) && matchesAny(a.text, cores)) }));
}

/** Mở một trang kết quả. total = null nghĩa là không đọc được, khác với 0 kết quả. */
async function openSlice(browser, slice, { country, delay, max }) {
  const ctx = await browser.newContext({ locale: 'vi-VN', viewport: { width: 1300, height: 1000 } });
  try {
    const page = await ctx.newPage();
    const found = new Map();
    let limited = false; // chỉ tính lỗi của truy vấn kết quả, không tính các truy vấn phụ của giao diện
    page.on('response', async (r) => {
      if (!r.url().includes('/api/graphql')) return;
      const body = await r.text().catch(() => '');
      if (isRateLimited(body)) limited ||= (r.request().headers()['x-fb-friendly-name'] ?? '').includes('Search');
      else for (const a of parseGraphql(body)) found.set(a.id, a);
    });
    const q = new URLSearchParams({ active_status: 'active', ad_type: 'all', country, media_type: 'all', ...slice.params });
    await page.goto(`https://www.facebook.com/ads/library/?${q}`, { timeout: 45000 });
    await page.waitForFunction(
      () => /ID thư viện|Library ID|Không có quảng cáo nào|No ads match/.test(document.body?.innerText ?? ''),
      null, { timeout: 15000 }).catch(() => {});
    const first = parseHtml(await page.content());
    for (const a of first.ads) found.set(a.id, a);
    let idle = 0;
    while (slice.scroll && found.size && found.size < Math.min(max, first.total ?? max) && idle < 3 && !limited) {
      const before = found.size;
      await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
      for (let t = 0; t < delay && !limited; t += 250) await sleep(250);
      idle = found.size > before ? 0 : idle + 1;
    }
    return { total: first.total, ads: [...found.values()], limited };
  } finally {
    await ctx.close(); // đóng ngay để trang không tự gọi lại khi đang bị giới hạn
  }
}

export async function metaAds(browser, {
  keywords, country, store, max = 2000, delay = 6000, cooldown = 45000, minutes = 20, log = () => {}, open = openSlice,
}) {
  const deadline = Date.now() + minutes * 60000;
  const inTime = () => Date.now() < deadline;
  let strikes = 0, stopped = null;

  const visit = async (slice) => {
    const old = store.slices[slice.key];
    if (old && Date.now() - new Date(old.at) < DAY && (old.got >= old.total || !slice.scroll)) return old; // đã quét trong 24 giờ
    for (let attempt = 1; attempt <= 3 && inTime() && !stopped; attempt++) {
      let r;
      try { r = await open(browser, slice, { country, delay, max }); }
      catch (e) { log(`Lỗi mở trang: ${e.message.split('\n')[0]}`); r = { total: null, ads: [], limited: false }; }
      const fresh = store.add(r.ads);
      const bad = r.total === null || (r.total === 0 && !old && slice.scroll && attempt < 3);
      if (!bad) {
        const res = { total: r.total, got: r.ads.length, ids: r.ads.map((a) => a.id), at: new Date().toISOString() };
        // Lần này thấy ít hơn lần trước thì vẫn giữ các ID đã biết.
        if (old) res.ids = [...new Set([...old.ids, ...res.ids])];
        store.slices[slice.key] = res;
        await store.save();
        log(`${slice.label ?? slice.params.q} [${slice.name}]: ${r.ads.length}/${r.total}, thêm ${fresh} mới`);
      }
      if (r.limited || bad) {
        strikes++;
        if (strikes >= 6) { stopped = 'Facebook giới hạn liên tục'; break; }
        const wait = Math.min(cooldown * 2 ** Math.min(strikes - 1, 2), Math.max(0, deadline - Date.now()));
        log(`Facebook báo quá nhanh hoặc không trả kết quả, nghỉ ${Math.round(wait / 1000)} giây`);
        await sleep(wait);
      } else {
        strikes = 0;
        await sleep(delay);
      }
      if (!bad) return store.slices[slice.key];
    }
    return null;
  };

  const seen = new Map(keywords.map((k) => [k, { total: null, ids: new Set() }]));
  for (const k of keywords) {
    const s = seen.get(k);
    for (const slice of slicesFor(k)) {
      if (stopped || !inTime()) break;
      const r = await visit(slice);
      if (!r) continue;
      r.ids.forEach((id) => s.ids.add(id));
      if (slice.scroll) s.total = r.total;
      if (s.total !== null && s.ids.size >= Math.min(s.total, max)) break; // đã đủ, không cần chia thêm
    }
  }

  // Quét tiếp từng page bán đúng sản phẩm để bắt quảng cáo không ghi nguyên cụm từ khóa.
  const current = () => Object.values(store.ads).filter((a) => Date.now() - new Date(a.lastSeen) < 3 * DAY);
  const targets = new Map(current().filter((a) => isRelevant(a, keywords)).map((a) => [a.pageId, a.page]));
  let pagesDone = 0;
  for (const [id, page] of targets) {
    if (stopped || !inTime()) break;
    if (await visit({ key: `page|${id}`, name: 'cả page', label: page, scroll: false, params: { search_type: 'page', view_all_page_id: id } })) pagesDone++;
  }
  if (!stopped && !inTime()) stopped = 'Hết thời gian quét';

  const searches = keywords.map((k) => ({ keyword: k, total: seen.get(k).total, got: seen.get(k).ids.size }));
  const ads = markRelevant(current(), keywords);
  const complete = !stopped && pagesDone === targets.size && searches.every((s) => s.total !== null && s.got >= s.total);
  return {
    status: complete ? (ads.some((a) => a.relevant) ? 'ok' : 'empty') : ads.length ? 'partial' : 'blocked',
    stopped, searches, pagesDone, pagesTotal: targets.size, ads,
  };
}
