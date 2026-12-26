import { matchesAny } from '../text.js';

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

/** Quét một từ khóa. Kết quả 0 chỉ được tin khi không bị giới hạn và lặp lại ở mọi lần thử. */
async function scanKeyword(browser, { keyword, country, max, delay, log }) {
  let limited = false;
  for (let attempt = 1; attempt <= 3; attempt++) {
    const ctx = await browser.newContext({ locale: 'vi-VN', viewport: { width: 1300, height: 1000 } });
    try {
      const page = await ctx.newPage();
      const found = new Map();
      let hit = false;
      page.on('response', async (r) => {
        if (!r.url().includes('/api/graphql')) return;
        const body = await r.text().catch(() => '');
        if (isRateLimited(body)) hit = true;
        for (const a of parseGraphql(body)) found.set(a.id, a);
      });
      const q = new URLSearchParams({
        active_status: 'active', ad_type: 'all', country, media_type: 'all',
        search_type: 'keyword_exact_phrase', q: keyword,
      });
      await page.goto(`https://www.facebook.com/ads/library/?${q}`, { timeout: 45000 });
      await page.waitForFunction(
        () => /ID thư viện|Library ID|Không có quảng cáo nào|No ads match/.test(document.body?.innerText ?? ''),
        null, { timeout: 15000 }).catch(() => {});
      await sleep(1000);
      const first = parseHtml(await page.content());
      for (const a of first.ads) found.set(a.id, a);

      if (found.size) {
        let idle = 0;
        while (found.size < Math.min(max, first.total ?? max) && idle < 3 && !hit) {
          const before = found.size;
          await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
          await sleep(delay);
          idle = found.size > before ? 0 : idle + 1;
        }
        log(`Facebook "${keyword}": lấy ${found.size}/${first.total ?? '?'}${hit ? ' (bị giới hạn tốc độ)' : ''}`);
        return { keyword, total: first.total, ads: [...found.values()], limited: hit };
      }
      limited ||= hit;
      log(`Facebook "${keyword}": lần ${attempt} không thấy kết quả${hit ? ' (bị giới hạn tốc độ)' : ''}`);
    } finally {
      await ctx.close();
    }
    if (attempt < 3) await sleep(delay * 4 * attempt);
  }
  return { keyword, total: limited ? null : 0, ads: [], limited };
}

export async function metaAds(browser, { keywords, country, max = 300, delay = 4000, log = () => {} }) {
  const searches = [];
  const ads = new Map();
  for (const keyword of keywords) {
    const r = await scanKeyword(browser, { keyword, country, max, delay, log });
    for (const a of r.ads) ads.set(a.id, a);
    searches.push({ keyword, total: r.total, got: r.ads.length, limited: r.limited });
    if (r.limited && !r.ads.length) break; // đang bị giới hạn thì dừng, không gọi dồn thêm
    await sleep(delay);
  }
  const all = [...ads.values()];
  const complete = searches.length === keywords.length &&
    searches.every((s) => !s.limited && s.total !== null && s.got >= s.total);
  return {
    status: all.length ? (complete ? 'ok' : 'partial') : searches.some((s) => s.limited) ? 'blocked' : 'empty',
    searches,
    ads: all.map((a) => ({ ...a, relevant: matchesAny(a.text + ' ' + a.page, keywords) })),
  };
}
