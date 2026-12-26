import { countPhrases, matchesAny, normalize } from '../text.js';

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
export const isRateLimited = (s) => s.includes('"code":1675004') || s.includes('Rate limit exceeded');

/** Gom quảng cáo và tổng số kết quả từ một khối JSON bất kỳ của Ad Library. */
export function collect(json) {
  const ads = [];
  let total = null, next = null; // next = false: Facebook báo đã hết danh sách
  const walk = (o) => {
    if (!o || typeof o !== 'object') return;
    if (typeof o.search_results_connection?.count === 'number') total = o.search_results_connection.count;
    if (typeof o.search_results_connection?.page_info?.has_next_page === 'boolean') next = o.search_results_connection.page_info.has_next_page;
    if (o.ad_archive_id && o.snapshot) return void ads.push(toAd(o));
    for (const k in o) walk(o[k]);
  };
  walk(json);
  return { ads, total, next };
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
  let total = null, next = null;
  for (const m of html.matchAll(/<script type="application\/json"[^>]*>(.*?)<\/script>/gs)) {
    if (!m[1].includes('search_results_connection')) continue;
    try {
      const r = collect(JSON.parse(m[1]));
      ads.push(...r.ads);
      total = r.total ?? total;
      next = r.next ?? next;
    } catch { /* khối không phải JSON hợp lệ */ }
  }
  return { ads, total, next };
}

export function parseGraphql(body) {
  const ads = [];
  let next = null;
  for (const line of body.split('\n')) {
    try {
      const r = collect(JSON.parse(line));
      ads.push(...r.ads);
      next = r.next ?? next;
    } catch { /* bỏ qua dòng hỏng */ }
  }
  return { ads, next };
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

export const coresOf = (keywords) =>
  keywords.map((k) => k.trim().split(/\s+/)).filter((w) => w.length >= 4).map((w) => w.slice(0, 3).join(' '));

/**
 * Từ khóa liên quan, học từ chính quảng cáo của các page bán đúng sản phẩm: "máy rửa bát" + 1-3 chữ đi sau.
 * Phải có ít nhất 2 page khác nhau cùng dùng, để không lấy câu chữ riêng của một shop.
 */
export function relatedKeywords(ads, keywords, limit = 8) {
  const sellers = sellerPages(ads, keywords);
  const cores = coresOf(keywords);
  const own = ads.filter((a) => sellers.has(a.pageId));
  const all = countPhrases(own.map((a) => ({ group: a.pageId, text: a.text })), cores).filter((p) => p.groups >= 2);
  const out = [];
  const add = (p) => { if (out.length < limit && ![...keywords, ...out].some((k) => p.includes(normalize(k)))) out.push(p); };
  for (const { phrase, groups } of all.sort((a, b) => b.groups - a.groups || a.phrase.length - b.phrase.length)) {
    // "máy rửa bát sóng siêu" gần như luôn đi với "âm": lấy cụm dài hơn nếu phần lớn page cùng dùng.
    const full = all.filter((p) => p.phrase.startsWith(`${phrase} `) && p.groups >= groups * 0.6).sort((a, b) => b.phrase.length - a.phrase.length)[0]?.phrase ?? phrase;
    add(full);
    // Cùng ý với cách gọi khác: "máy rửa bát ..." và "máy rửa chén ...".
    for (const c of cores.map(normalize)) {
      const from = cores.map(normalize).find((x) => full.startsWith(`${x} `));
      if (from && c !== from) add(c + full.slice(from.length));
    }
  }
  return out;
}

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
async function openSlice(ctx, slice, { country, delay, max, scroll }) {
  const found = new Map();
  let total = null, limited = false, scrollLimited = false, scrolling = false, error = null, next = null, page;
  try {
    page = await ctx.newPage(); // dùng chung một phiên trình duyệt như người dùng bình thường
    page.on('response', async (r) => {
      if (!r.url().includes('/api/graphql')) return;
      const body = await r.text().catch(() => '');
      if (isRateLimited(body)) {
        if (scrolling) scrollLimited = true; else limited = true;
      } else {
        const g = parseGraphql(body);
        for (const a of g.ads) found.set(a.id, a);
        if (scrolling) next = g.next ?? next;
      }
    });
    const q = new URLSearchParams({ active_status: 'active', ad_type: 'all', country, media_type: 'all', ...slice.params });
    await page.goto(`https://www.facebook.com/ads/library/?${q}`, { timeout: 45000 });
    await page.waitForFunction(
      () => /ID thư viện|Library ID|Không có quảng cáo nào|No ads match/.test(document.body?.innerText ?? ''),
      null, { timeout: 15000 }).catch(() => {});
    const first = parseHtml(await page.content());
    total = first.total;
    next = first.next;
    for (const a of first.ads) found.set(a.id, a);
    let idle = 0;
    while (scroll && next !== false && found.size && found.size < Math.min(max, total ?? max) && idle < 3 && !scrollLimited) {
      const before = found.size;
      scrolling = true;
      await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
      for (let t = 0; t < delay && !scrollLimited; t += 250) await sleep(250);
      idle = found.size > before ? 0 : idle + 1;
    }
  } catch (e) {
    error = e.message.split('\n')[0];
  } finally {
    await page?.close().catch(() => {}); // đóng ngay để trang không tự gọi lại khi đang bị giới hạn
  }
  // Số tổng của Meta đếm cả các bản trùng bị gộp, nên hết danh sách mới là dấu hiệu đã đọc đủ.
  const end = next === false && found.size > 0 && !limited && !scrollLimited && !error;
  return { total, ads: [...found.values()], limited, scrollLimited, error, end };
}

export async function metaAds(ctx, {
  keywords, country, store, max = 2000, delay = 6000, cooldown = 45000, minutes = 20,
  log = () => {}, onProgress = () => {}, open = openSlice, signal = {}, now = Date.now,
}) {
  const deadline = now() + minutes * 60000;
  const active = () => now() < deadline && !signal.stop;
  const pause = async (ms) => { for (let t = 0; t < ms && active(); t += 250) await sleep(Math.min(250, ms - t)); };
  const live = (id) => store.ads[id] && now() - new Date(store.ads[id].lastSeen) < LIVE;
  const liveAds = () => Object.values(store.ads).filter((a) => live(a.id));

  const slices = keywords.flatMap((k) => slicesFor(k, now()));
  // Gồm cả quảng cáo tìm ra qua page mà nội dung có nguyên cụm từ khóa. Không tính hashtag viết liền vì chưa rõ Meta có tính hay không.
  const idsOf = (k) => new Set([
    ...slices.filter((s) => s.keyword === k).flatMap((s) => store.slices[s.key]?.ids ?? []).filter(live),
    ...liveAds().filter((a) => normalize(a.text).includes(normalize(k))).map((a) => a.id),
  ]);
  const totalOf = (k) => {
    const e = store.slices[slices.find((s) => s.keyword === k && s.main).key];
    return e && now() - new Date(e.at) < LIVE ? e.total : null;
  };
  const ended = (k) => totalOf(k) !== null && Boolean(store.slices[slices.find((s) => s.keyword === k && s.main).key].end);
  const covered = (k) => ended(k) || totalOf(k) !== null && idsOf(k).size >= Math.min(totalOf(k), max);

  /** Số 0 là đáng ngờ nếu trái với quảng cáo đã biết. */
  const contradicted = (s) => {
    if (s.core) return liveAds().some((a) => a.pageId === s.pageId && matchesAny(a.text, [s.core]));
    if (s.related) return liveAds().some((a) => matchesAny(a.text, [s.keyword]));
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
    if (fresh && (e.end || got >= e.total)) return void tasks.set(s.key, { s, done: true });
    // Lát chưa quét đi trước, lát mới lấy được một phần trong 24 giờ qua để sau.
    tasks.set(s.key, { s, rank: rank + (fresh ? 30 : 0), tries: 0, done: false });
  };
  for (const k of keywords) slicesFor(k, now()).forEach((s, i) => addTask(s, s.main ? 0 : 200 + i));
  const addPages = () => {
    for (const [id, page] of sellerPages(liveAds(), keywords))
      addTask({ key: `page|${id}`, pageId: id, name: 'cả page', label: page, scroll: true, params: { search_type: 'page', view_all_page_id: id } }, 20);
  };
  const doneSlice = (key) => {
    const e = store.slices[key];
    if (!e || now() - new Date(e.at) >= LIVE) return null;
    const got = e.ids.filter(live).length;
    return { total: e.total, got, full: e.total > 0 && (Boolean(e.end) || got >= e.total) };
  };
  const cores = coresOf(keywords);
  // Page có quá nhiều quảng cáo: tìm riêng sản phẩm bên trong page thay vì đọc hết.
  const addInsidePages = () => {
    for (const t of [...tasks.values()].filter((x) => x.s.pageId && !x.s.core)) {
      const e = doneSlice(t.s.key);
      if (!e || e.full) continue;
      for (const core of cores.length ? cores : keywords) addTask({
        key: `page|${t.s.pageId}|${normalize(core)}`, pageId: t.s.pageId, core, name: `tìm "${core}" trong page`, label: t.s.label, scroll: true,
        params: { search_type: 'keyword_exact_phrase', q: core, view_all_page_id: t.s.pageId },
      }, 30);
    }
  };
  // Nhánh từ khóa liên quan chỉ dùng để tìm thêm page, không tính vào độ phủ của từ khóa chính.
  const related = new Set();
  const addRelated = () => {
    for (const k of relatedKeywords(liveAds(), keywords)) {
      if (related.size >= 8 || related.has(k)) continue;
      related.add(k);
      addTask({ key: `kw|${k}|tất cả`, keyword: k, related: true, name: 'từ khóa liên quan', label: k, scroll: true, params: { search_type: 'keyword_exact_phrase', q: k } }, 10);
    }
  };
  const next = () => {
    addPages();
    addInsidePages();
    addRelated();
    return [...tasks.values()]
      .filter((t) => !t.done && (t.s.main || t.s.pageId || t.s.related || (totalOf(t.s.keyword) !== null && !covered(t.s.keyword))))
      .sort((a, b) => a.rank - b.rank)[0];
  };
  const save = () => store.save().catch((e) => log(`Không lưu được dữ liệu: ${e.message}`));

  let strikes = 0, netErrors = 0, scrollBlocks = 0, stopped = null, visits = 0, fresh = 0;
  const started = now();
  /** Danh sách bước để giao diện vẽ từng nhánh. Lát chia nhỏ chỉ hiện khi đã chạy. */
  const steps = (running) => [...tasks.values()].filter((t) => t.tries || t.done || t === running || t.s.main || t.s.pageId || t.s.related).map((t) => {
    const d = doneSlice(t.s.key);
    return {
      kind: t.s.core ? 'inside' : t.s.pageId ? 'page' : t.s.related ? 'related' : t.s.main ? 'main' : 'slice',
      label: t.s.label, name: t.s.name, state: t === running ? 'run' : t.done ? (d ? 'done' : 'fail') : t.tries ? 'retry' : 'wait',
      got: d?.got ?? null, total: d?.total ?? null, full: Boolean(d?.full),
    };
  });
  const report = (current, running) => {
    const pages = [...tasks.values()].filter((t) => t.s.pageId && !t.s.core);
    onProgress({
      current, started, deadline, steps: steps(running), ads: liveAds().filter((a) => matchesAny(a.text, keywords)).length,
      searches: keywords.map((k) => ({ keyword: k, total: totalOf(k), got: idsOf(k).size, end: ended(k) })),
      pagesDone: pages.filter((t) => t.done).length, pagesTotal: pages.length,
    });
  };
  while (active() && !stopped) {
    const t = next();
    if (!t) break;
    report(`${t.s.label}, ${t.s.name}`, t);
    const { s } = t;
    visits++;
    const r = await open(ctx, s, { country, delay, max, scroll: s.scroll && scrollBlocks < 2 });
    const added = store.add(r.ads, new Date(now()).toISOString());
    fresh += added;
    t.tries++;
    if (r.scrollLimited) scrollBlocks++; // cuộn bị từ chối hai lần thì thôi cuộn trong lượt này
    const total = r.total === null && r.ads.length ? r.ads.length : r.total;
    const old = store.slices[s.key];
    const badZero = total === 0 && (r.limited || contradicted(s) || (s.main && (t.tries < 3 || old?.total > 0)));

    if (total === null || badZero) {
      t.rank += 50; // thử lại sau, không chặn các lát khác
      if (r.limited) t.tries--; // lỗi do giới hạn tốc độ, không phải do lát này: còn giờ thì còn thử
      if (t.tries >= 3) t.done = true;
      if (r.error) {
        log(`${s.label} [${s.name}]: lỗi kết nối, ${r.error}`);
        if (++netErrors >= 4) stopped = 'Không kết nối được Facebook';
        else await pause(Math.min(delay, 5000));
        continue;
      }
      if (++strikes >= 10) { stopped = 'Facebook giới hạn liên tục'; break; }
      // Càng bị từ chối càng nghỉ lâu, tối đa 30 phút. Gọi dồn lúc này chỉ làm bị giới hạn lâu hơn.
      const wait = Math.min(cooldown * 2 ** (strikes - 1), 30 * 60000);
      if (wait > deadline - now()) { stopped = 'Facebook đang giới hạn, hãy quét lại sau vài giờ'; break; }
      log(`${s.label} [${s.name}]: Facebook không trả kết quả thật, nghỉ ${Math.round(wait / 1000)} giây rồi thử lại sau`);
      await pause(wait);
      continue;
    }

    netErrors = strikes = 0;
    t.done = true;
    const ids = [...new Set([...(old?.ids ?? []), ...r.ads.map((a) => a.id)])].filter(live);
    store.slices[s.key] = { total, ids, at: new Date(now()).toISOString(), end: Boolean(r.end) };
    await save();
    log(`${s.label} [${s.name}]: ${ids.length}/${total}${r.end ? ' (hết danh sách)' : ''}, thêm ${added} mới (tổng ${liveAds().length})`);
    await pause(r.scrollLimited ? cooldown : delay);
  }
  if (visits) await save();
  if (!stopped && signal.stop) stopped = 'Người dùng dừng';
  if (!stopped && next()) stopped = 'Hết thời gian quét';

  const searches = keywords.map((k) => ({ keyword: k, total: totalOf(k), got: idsOf(k).size, end: ended(k), complete: covered(k) }));
  const pages = [...tasks.values()].filter((t) => t.s.pageId && !t.s.core).map((t) => {
    const e = doneSlice(t.s.key);
    const inside = [...tasks.values()].filter((x) => x.s.core && x.s.pageId === t.s.pageId);
    const ids = [t, ...inside].flatMap((x) => store.slices[x.s.key]?.ids ?? []).filter(live);
    // Đọc hết cả page, hoặc đọc hết phần nhắc tới sản phẩm trong page.
    const productDone = inside.length > 0 && inside.every((x) => { const d = doneSlice(x.s.key); return d && (d.full || d.got >= d.total); });
    return { id: t.s.pageId, page: t.s.label, total: e?.total || null, got: e?.got ?? 0, complete: Boolean(e?.full || productDone), ids };
  });
  const keywordIds = new Set(keywords.flatMap((k) => [...idsOf(k)]));
  const relatedIds = [...related].flatMap((k) => store.slices[`kw|${k}|tất cả`]?.ids ?? []).filter(live);
  const wanted = new Set([...keywordIds, ...relatedIds, ...pages.flatMap((p) => p.ids)]);
  const ads = markRelevant(liveAds().filter((a) => wanted.has(a.id) || matchesAny(a.text, keywords)), keywords, keywordIds);
  const older = keywords.map((k) => {
    const e = store.slices[slices.find((s) => s.keyword === k && s.name === 'có từ trước 90 ngày').key];
    return { keyword: k, total: totalOf(k), older90: e && now() - new Date(e.at) < LIVE ? e.total : null };
  });
  // Thay đổi gần đây. Chỉ coi là đã dừng khi page được đọc hết sau lần cuối thấy quảng cáo mà không còn thấy nó.
  const since = now() - 7 * DAY, stored = Object.values(store.ads), begun = Math.min(now(), ...stored.map((a) => +new Date(a.firstSeen ?? a.lastSeen)));
  const known = markRelevant(stored, keywords).filter((a) => a.relevant);
  const brief = (a) => ({ id: a.id, page: a.page, text: a.text.slice(0, 160), start: a.start, url: a.url, firstSeen: a.firstSeen, lastSeen: a.lastSeen });
  const changes = {
    since: isoDay(Math.max(since, begun)), tracked: now() - begun >= DAY,
    fresh: known.filter((a) => live(a.id) && +new Date(a.firstSeen) > Math.max(since, begun + DAY)).map(brief),
    ended: known.filter((a) => {
      const e = store.slices[`page|${a.pageId}`];
      return e && (e.end || e.ids.length >= e.total) && !e.ids.includes(a.id) && new Date(e.at) > new Date(a.lastSeen) && +new Date(e.at) > since;
    }).map(brief),
  };
  const complete = searches.every((s) => s.complete) && pages.every((p) => p.complete);
  const status = complete ? (ads.length ? 'ok' : 'empty') : ads.length ? 'partial' : 'blocked';
  return { status, changes, stopped, visits, fresh, related: [...related], steps: steps(), searches, older, pages: pages.map(({ ids, ...p }) => p), ads };
}
