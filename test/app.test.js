import test from 'node:test';
import assert from 'node:assert/strict';
import { extractOffers, extractPrices, matchesAny, median } from '../src/text.js';
import { parseHtml, parseGraphql, isRateLimited, markRelevant, metaAds, relatedKeywords } from '../src/sources/metaAds.js';
import { mkdtemp, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { lockScan } from '../src/store.js';
import { analyze } from '../src/analyze.js';
import { downloadVideo, fromSearch, fromYtdlp, handlesFromAds, parseHandle, relevantVideos, scanTiktok } from '../src/sources/tiktok.js';
import { REGIONS, explainError, findTopics, openYoutubeStore, scanYoutube, searchCost, youtubeApi } from '../src/sources/youtube.js';
import { isDue } from '../src/schedule.js';
import { demoPage } from '../src/app.js';
import { renderReport } from '../src/report.js';

const kw = ['máy rửa bát công nghiệp'];
const raw = (id, text, start = 1767225600) => ({ ad_archive_id: id, page_id: 'p' + id, page_name: 'Shop <b>', start_date: start, snapshot: { body: { text }, cards: [], videos: [] } });

test('dò giá', () => {
  assert.deepEqual(extractPrices('chỉ hơn #10triệu, bản lớn 12.500.000đ'), [10e6, 12.5e6]);
  assert.deepEqual(extractPrices('10tr5 và 8,5 triệu'), [10.5e6, 8.5e6]);
  assert.deepEqual(extractPrices('máy 220v, gọi 0912.345.678, 5 trạm'), []);
  assert.equal(median([3, 1, 2, 10]), 2.5);
});
test('không nhầm lương và tiền tiết kiệm thành giá', () => {
  const p = (s) => extractOffers(s).map((o) => o.price);
  assert.deepEqual(p('tráng rời giá chỉ với hơn #10triệu🔥'), [10e6]);
  assert.deepEqual(p('trăm triệu/năm chỉ với chi phí đầu tư hơn 15triệu.'), [15e6]);
  assert.deepEqual(p('Tiết kiệm ngay 100Tr/năm với Baviwash'), []);
  assert.deepEqual(p('MỖI THÁNG TRẢ 8–10 TRIỆU TIỀN LƯƠNG'), []);
});
test('khớp chữ kiểu và dấu tổ hợp', () => {
  assert.ok(matchesAny('𝗠𝗮́𝘆 𝗿𝘂̛̉𝗮 𝗯𝗮́𝘁 công nghiệp', kw));
  assert.ok(matchesAny('MÁY RỬA BÁT CÔNG NGHIỆP'.normalize('NFD'), kw));
  assert.ok(!matchesAny('Máy rửa bát Bosch', kw));
});
test('đọc trang và GraphQL của Ad Library', () => {
  const data = { search_results_connection: { count: 73, edges: [{ node: { collated_results: [raw('1', 'a')] } }] } };
  const r = parseHtml(`<script type="application/json" data-x>${JSON.stringify(data)}</script>`);
  assert.equal(r.total, 73);
  assert.equal(r.ads[0].id, '1');
  assert.equal(parseGraphql(JSON.stringify({ data }) + '\n{"x":1}').ads.length, 1);
  assert.ok(isRateLimited('{"errors":[{"message":"Rate limit exceeded","code":1675004}]}'));
});
test('báo cáo: lọc nhiễu, escape HTML, không chấm điểm khi thiếu dữ liệu', () => {
  const { ads } = parseHtml(`<script type="application/json">${JSON.stringify({ search_results_connection: { count: 2, e: [raw('1', 'Máy rửa bát công nghiệp <script>x</script> giá 20 triệu'.replaceAll('</', '<\\/')), raw('2', 'thuốc trừ sâu')] } })}</script>`);
  const meta = { status: 'partial', searches: [{ keyword: kw[0], total: null, got: 2 }], older: [], pages: [], ads: ads.map((a) => ({ ...a, relevant: matchesAny(a.text, kw) })) };
  const r = analyze({ keywords: kw, country: 'VN', meta });
  assert.equal(r.ads.length, 1);
  assert.equal(r.adPrice.median, 20e6);
  assert.equal(r.signals[0].level, 'chưa đủ dữ liệu');
  const html = renderReport(r);
  assert.equal(html.split('<script').length, 3); // chỉ có script chọn nền và script của báo cáo
  assert.ok(!html.includes('<script>x') && !html.includes('Shop <b>'));
});

const ad = (id, pageId, text, start = '2026-12-01') => ({ id, pageId, page: 'Shop ' + pageId, text, start, platforms: ['FACEBOOK'], media: 'ảnh' });
const fakeStore = (slices = {}, ads = {}) => ({ ads, slices, add(xs, now) { let n = 0; for (const a of xs) { if (!this.ads[a.id]) n++; this.ads[a.id] = { ...a, lastSeen: now }; } return n; }, async save() {} });
const res = (total, ads = [], x = {}) => ({ total, ads, limited: false, scrollLimited: false, error: null, ...x });
const scan = (open, store = fakeStore(), o = {}) => metaAds(null, { keywords: kw, country: 'VN', store, delay: 0, cooldown: 0, open, ...o });
const MAIN = 'kw|máy rửa bát công nghiệp|tất cả';
const A1 = ad('1', 'A', kw[0], '2020-01-01');

test('giá: từ gợi ý gần nhất quyết định', () => {
  const p = (s) => extractOffers(s).map((o) => o.price);
  assert.deepEqual(p('Giảm sốc chỉ còn 12 triệu'), [12e6]);
  assert.deepEqual(p('giảm giá 2 triệu'), []);
  assert.deepEqual(p('Giá niêm yết 30 triệu, giá 25 triệu'), [25e6]);
  assert.deepEqual(p('giá: 12.500.000'), [12.5e6]);
  assert.deepEqual(p('giá tốt liên hệ ngay hotline 098.765.432'), []);
});
test('khớp hashtag không dấu và vị trí dấu khác nhau', () => {
  assert.ok(matchesAny('Sale #MayRuaBatCongNghiep', kw));
  assert.ok(matchesAny('Điều hoà cây', ['điều hòa']));
  assert.ok(!matchesAny('may rua bat cong nghiep', kw));
});
test('phân loại: đúng, chưa xác định, sản phẩm khác', () => {
  const r = markRelevant([ad('1', 'A', 'Máy rửa bát công nghiệp'), ad('2', 'A', 'máy rửa bát băng chuyền'), ad('3', 'A', 'nồi phở'), ad('4', 'B', 'máy rửa bát Bosch'), ad('5', 'B', '{{product.name}}')], kw, new Set(['1', '5']));
  assert.deepEqual(r.map((a) => a.relevant), [true, true, false, false, false]);
  assert.deepEqual(r.map((a) => a.unsure), [false, false, false, false, true]);
});
test('gom đủ qua các lát và page', async () => {
  const r = await scan(async (_, s) => s.pageId ? res(3, [A1, ad('2', 'A', kw[0]), ad('9', 'A', 'máy rửa bát băng chuyền')])
    : s.main ? res(2, [A1], { scrollLimited: true }) : res(1, [ad('2', 'A', kw[0])]));
  assert.equal(r.status, 'ok');
  assert.deepEqual(r.ads.map((a) => a.id).sort(), ['1', '2', '9']);
});
test('số 0 giả không được ghi là đã quét', async () => {
  const store = fakeStore();
  const r = await scan(async (_, s) => (s.main ? res(5, [A1]) : res(0)), store);
  assert.equal(r.status, 'partial');
  // Trái với quảng cáo chạy từ 2020 trên Facebook thì không lưu; 0 ở nền tảng khác thì có thể là thật.
  assert.ok(!Object.keys(store.slices).some((k) => /có từ trước|page/.test(k)));
  assert.equal(store.slices[MAIN].total, 5);
});
test('chạy lại gặp số 0 giả vẫn giữ số tổng cũ', async () => {
  const at = new Date().toISOString();
  const store = fakeStore({ [MAIN]: { total: 73, ids: ['1'], at } }, { 1: { ...A1, lastSeen: at } });
  const r = await scan(async () => res(0), store);
  assert.equal(r.searches[0].total, 73);
  assert.equal(r.status, 'partial');
});
test('ID hết hạn không tính vào độ phủ', async () => {
  const old = new Date(Date.now() - 10 * 864e5).toISOString();
  const store = fakeStore({ [MAIN]: { total: 3, ids: ['7', '8'], at: old } }, { 7: { ...ad('7', 'A', kw[0]), lastSeen: old }, 8: { ...ad('8', 'A', kw[0]), lastSeen: old } });
  const r = await scan(async (_, s) => (s.pageId ? res(1, [A1]) : res(3, [A1])), store);
  assert.equal(r.searches[0].got, 1);
  assert.equal(r.status, 'partial');
});
test('page mới đọc một phần thì không báo đủ', async () => {
  const r = await scan(async (_, s) => (s.pageId ? res(200, [A1]) : res(1, [A1])));
  assert.equal(r.status, 'partial');
  assert.equal(r.pages[0].total, 200);
});
test('bị giới hạn, mất mạng và không có kết quả là ba chuyện khác nhau', async () => {
  let n = 0;
  const two = { keywords: [...kw, 'b', 'c', 'd'] };
  const lim = await scan(async () => (n++, res(0, [], { limited: true })), fakeStore(), two);
  assert.equal(lim.status, 'blocked'); assert.equal(n, 10); assert.match(lim.stopped, /giới hạn/);
  const net = await scan(async () => res(null, [], { error: 'net::ERR' }), fakeStore(), two);
  assert.match(net.stopped, /kết nối/);
  assert.equal((await scan(async () => res(0))).status, 'empty');
});
test('mọi từ khóa được quét trước khi chia lát; dừng giữa chừng vẫn có kết quả', async () => {
  const seen = [], signal = {};
  const r = await scan(async (_, s) => { seen.push(s.name); if (seen.length === 3) signal.stop = true; return res(50, [ad(s.key, 'P', s.keyword ?? '')]); }, fakeStore(), { keywords: ['aaa bbb', 'ccc ddd'], signal });
  assert.deepEqual(seen.slice(0, 2), ['tất cả', 'tất cả']);
  assert.equal(seen.length, 3); assert.equal(r.stopped, 'Người dùng dừng'); assert.equal(r.ads.length, 3);
});
test('quét một phần thì không chấm cạnh tranh thấp', () => {
  const r = analyze({ keywords: kw, country: 'VN', meta: { status: 'partial', stopped: null, older: [{ total: 73, older90: 30 }], pages: [], searches: [{ keyword: kw[0], total: 73, got: 5 }], ads: [{ ...A1, relevant: true }] } });
  assert.equal(r.signals[1].level, 'chưa đủ dữ liệu');
  assert.equal(r.signals[0].level, 'tích cực');
  assert.match(renderReport(r), /CHƯA ĐỦ/);
});
test('không cho hai lượt quét chạy cùng lúc, khóa cũ thì bỏ qua', async () => {
  const dir = await mkdtemp(`${tmpdir()}/khoa-`);
  const unlock = await lockScan(dir);
  await assert.rejects(lockScan(dir), /lượt quét khác/);
  await unlock();
  await writeFile(`${dir}/dang-quet.lock`, '999999999');
  await (await lockScan(dir))();
});
test('từ khóa liên quan học từ nhiều page, bỏ cụm của riêng một page', () => {
  const x = [ad('1', 'A', kw[0]), ad('2', 'A', 'Máy rửa bát sóng siêu âm giá tốt'), ad('3', 'B', kw[0]), ad('4', 'B', 'máy rửa bát sóng siêu âm, rửa nhanh'), ad('5', 'B', 'máy rửa bát thần kỳ'), ad('6', 'C', 'máy rửa bát Bosch'), ad('7', 'D', 'máy rửa bát Bosch')];
  assert.deepEqual(relatedKeywords(x, kw), ['máy rửa bát sóng siêu âm']);
});
test('từ khóa liên quan có biến thể theo cách gọi khác', () => {
  const x = [ad('1', 'A', `${kw[0]}. máy rửa bát siêu âm`), ad('2', 'B', `${kw[0]}. máy rửa bát siêu âm`)];
  assert.deepEqual(relatedKeywords(x, [...kw, 'máy rửa chén công nghiệp']), ['máy rửa bát siêu âm', 'máy rửa chén siêu âm']);
});
test('thứ tự: từ khóa, từ khóa liên quan, page, tìm trong page lớn', async () => {
  const seen = [];
  const r = await scan(async (_, s) => {
    seen.push(s.core ? 'trong page' : s.pageId ? 'page' : s.related ? 'liên quan' : s.main ? 'chính' : 'lát');
    if (s.core) return res(1, [ad('8', s.pageId, 'máy rửa bát băng chuyền')]);
    if (s.pageId) return s.pageId === 'A' ? res(100, [A1]) : res(1, [ad('b', s.pageId, kw[0])]);
    if (s.related) return res(1, [ad('c', 'C', kw[0])]);
    return s.main ? res(2, [ad('1', 'A', `${kw[0]}. máy rửa bát siêu âm`), ad('b', 'B', `${kw[0]}. máy rửa bát siêu âm`)]) : res(0);
  });
  assert.deepEqual(seen, ['chính', 'liên quan', 'page', 'page', 'page', 'trong page']);
  assert.equal(r.status, 'ok');
  assert.ok(r.ads.find((a) => a.id === '8').relevant && r.ads.some((a) => a.id === 'c'));
});
test('bản dùng thử không để dữ liệu quảng cáo chen được mã', () => {
  const html = demoPage({ item: { id: '1' }, report: { ads: [{ text: '</script><script>alert(1)</script>' }] }, html: '<!DOCTYPE html></script>' });
  assert.equal(html.split('</script>').length, 4);
  assert.ok(!html.includes('<script>alert'));
});

const vid = (id, handle, text, views = 1000) => ({ id, handle, name: handle, text, date: '2026-12-01', views, likes: 10, comments: 0, shares: 0, saves: 0 });
const ttStore = () => ({ videos: {}, add(xs, now = new Date().toISOString()) { let k = 0; for (const v of xs) { if (!this.videos[v.id]) k++; this.videos[v.id] = { ...v, history: [{ day: now.slice(0, 10), views: v.views }] }; } return k; }, async save() {} });
test('TikTok: đọc tên kênh và chặn chuỗi lạ', () => {
  for (const x of ['@Shop.A', 'shop.a', 'https://www.tiktok.com/@shop.a?lang=vi', 'tiktok.com/@shop.a/video/123']) assert.equal(parseHandle(x), 'shop.a');
  for (const x of ['--exec', '@a b', 'https://evil.com/@shop', '', '@x;rm', null]) assert.equal(parseHandle(x), null);
});
test('TikTok: lấy kênh ghi trong quảng cáo Facebook', () => {
  assert.deepEqual([...handlesFromAds([{ page: 'UTC', text: 'Tiktok: @utc_dishwasher.' }, { page: 'B', text: 'mail a@b.com', link: 'https://www.tiktok.com/@kenhb?x=1' }])], [['utc_dishwasher', 'UTC'], ['kenhb', 'B']]);
});
test('TikTok: đọc dữ liệu yt-dlp và kết quả tìm kiếm', () => {
  assert.equal(fromYtdlp({ id: '1', timestamp: 1797978234, view_count: 5, description: 'x' }, 'a').date, '2026-12-22');
  const v = fromSearch({ item_list: [{ id: '9', desc: 'd', createTime: 1797978234, author: { uniqueId: 'Kenh', nickname: 'K' }, stats: { playCount: 7 }, video: { duration: 3 } }, { id: '8', desc: 'x', author: { uniqueId: 'a/../b' } }] });
  assert.equal(v.length, 1); assert.equal(v[0].views, 7); assert.equal(v[0].url, 'https://www.tiktok.com/@kenh/video/9');
});
test('TikTok: kênh nhập tay bán máy gia đình không bị tính', () => {
  assert.deepEqual(relevantVideos([vid('1', 'a', 'máy rửa bát Bosch'), vid('2', 'b', kw[0]), vid('3', 'b', 'máy rửa bát băng chuyền')], kw).map((v) => v.id), ['2', '3']);
});
test('TikTok: quét kênh, kênh lỗi không bị ghi là 0 video, từ chối liên tục thì dừng', async () => {
  const list = async (h) => (h === 'loi' ? { videos: [], error: 'Kênh để riêng tư' } : { videos: [vid('1', h, kw[0])], error: null });
  const r = await scanTiktok({ keywords: kw, channels: ['tot', 'loi'], store: ttStore(), delay: 0, list, limit: 1 });
  assert.equal(r.videos.length, 1);
  assert.equal(r.channels.find((c) => c.handle === 'loi').error, 'Kênh để riêng tư');
  assert.ok(r.channels[0].capped);
  let k = 0;
  const s = await scanTiktok({ keywords: kw, channels: ['c1', 'c2', 'c3', 'c4', 'c5'], store: ttStore(), delay: 0, list: async () => (k++, { videos: [], error: 'TikTok từ chối hoặc giới hạn tốc độ' }) });
  assert.equal(k, 3); assert.match(s.stopped, /từ chối/);
});
test('TikTok: tìm kênh mới hỏng thì vẫn quét kênh đã có', async () => {
  const r = await scanTiktok({ keywords: kw, channels: ['a1'], store: ttStore(), delay: 0, list: async (h) => ({ videos: [vid('1', h, kw[0])], error: null }), search: async () => { throw new Error('không mở được'); } });
  assert.equal(r.videos.length, 1); assert.equal(r.searchError, 'không mở được');
});
test('TikTok: video tìm theo từ khóa được giữ khi kênh không đọc được', async () => {
  const st = ttStore(); let saved = 0; st.save = async () => { saved++; throw new Error('EPERM'); };
  const r = await scanTiktok({ keywords: kw, store: st, delay: 0, search: async () => [vid('5', 'k5', kw[0])], list: async () => ({ videos: [], error: 'Kênh để riêng tư' }) });
  assert.deepEqual(r.videos.map((v) => v.id), ['5']);
  assert.ok(saved > 0); // lưu lỗi không làm hỏng lượt quét
});
test('TikTok: bấm tải hai lần chỉ tải một lượt', async () => {
  const dir = await mkdtemp(`${tmpdir()}/video-`); let n = 0;
  const get = async () => { n++; await writeFile(`${dir}/77.mp4`, 'x'); return { code: 0, err: '' }; };
  const v = { id: '77', url: 'https://www.tiktok.com/@a1/video/77' };
  assert.deepEqual(await Promise.all([downloadVideo(v, dir, get), downloadVideo(v, dir, get)]), [`${dir}/77.mp4`, `${dir}/77.mp4`]);
  assert.equal(n, 1);
});
test('độ phủ từ khóa tính cả quảng cáo tìm ra qua page', async () => {
  const r = await scan(async (_, s) => (s.pageId ? res(2, [A1, ad('2', 'A', kw[0])]) : s.main ? res(4, [A1]) : res(1, [A1])));
  assert.equal(r.searches[0].got, 2);
});
test('bị giới hạn thì nghỉ lâu dần, không gọi dồn tới hết giờ', async () => {
  let n = 0; const t0 = Date.now();
  const r = await scan(async () => (n++, res(0, [], { limited: true })), fakeStore(), { cooldown: 40, minutes: 0.005 });
  assert.ok(n <= 4, `gọi ${n} lần`); assert.match(r.stopped, /quét lại sau/); assert.ok(Date.now() - t0 < 1500);
});
test('lịch quét: đúng giờ, một lần mỗi ngày, chạy bù khi mở muộn', () => {
  const s = { enabled: true, keywords: 'a', time: '02:00', last: '2026-12-25' };
  assert.ok(!isDue(s, new Date(2026, 11, 26, 1, 59))); assert.ok(isDue(s, new Date(2026, 11, 26, 9, 5)));
  assert.ok(!isDue({ ...s, last: '2026-12-26' }, new Date(2026, 11, 26, 9, 5))); assert.ok(!isDue({ ...s, enabled: false }, new Date(2026, 11, 26, 9, 5)));
});
test('quảng cáo đã dừng chỉ được kết luận khi page đọc hết', async () => {
  const ago = (d) => new Date(Date.now() - d * 864e5).toISOString();
  const mk = () => fakeStore({}, { 0: { ...ad('0', 'Z', 'x'), firstSeen: ago(20), lastSeen: ago(20) }, 7: { ...ad('7', 'A', kw[0]), firstSeen: ago(10), lastSeen: ago(3) } });
  const go = (total) => scan(async (_, s) => (s.pageId ? res(total, [A1]) : res(1, [A1])), mk());
  assert.deepEqual((await go(1)).changes.ended.map((a) => a.id), ['7']);
  assert.deepEqual((await go(9)).changes.ended, []);
});
test('hết danh sách là đủ, dù Meta đếm cả bản trùng; không quét thêm lát thừa', async () => {
  const seen = [];
  const r = await scan(async (_, s) => (seen.push(s.name), res(73, [A1], { end: true })));
  assert.equal(r.status, 'ok'); assert.ok(r.searches[0].end); assert.deepEqual(seen, ['tất cả', 'cả page']);
  assert.equal(analyze({ keywords: kw, country: 'VN', meta: r }).coverage, 1);
  const c = (n) => `<script type="application/json">${JSON.stringify({ search_results_connection: { count: 9, page_info: { has_next_page: n } } })}</script>`;
  assert.equal(parseHtml(c(false)).next, false); assert.equal(parseHtml(c(true)).next, true);
});

const NOW = Date.parse('2026-12-20T00:00:00Z');
const yv = (id, title, channelId, views, { hours = 10, tags = [] } = {}) => ({ id, snippet: { title, channelId, channelTitle: channelId, publishedAt: new Date(NOW - hours * 36e5).toISOString(), tags, categoryId: '24' }, statistics: { viewCount: String(views) }, contentDetails: { duration: 'PT1M5S' } });
const ytApi = (videos, over = {}) => {
  const calls = [];
  const api = async (path, p) => {
    calls.push([path, p]);
    if (over[path]) { const r = over[path](p); if (r) return r; }
    if (path === 'search') return { items: videos.map((v) => ({ id: { videoId: v.id } })) };
    if (path === 'videos') return { items: p.chart ? videos : videos.filter((v) => p.id.split(',').includes(v.id)) };
    return { items: p.id.split(',').map((id) => ({ id, snippet: { title: id, country: 'VN' }, statistics: { subscriberCount: '1000', viewCount: '5', videoCount: '1' } })) };
  };
  return Object.assign(api, { calls });
};
const ytStore = async () => openYoutubeStore(await mkdtemp(`${tmpdir()}/yt-`));

test('YouTube: quét từ khóa theo nước, tính tốc độ và tỷ lệ với đăng ký', async () => {
  const api = ytApi([yv('a', 'Pickleball cho người mới', 'c1', 5000)]), store = await ytStore();
  const r = await scanYoutube({ api, store, keywords: ['pickleball'], region: 'VN', days: 7, now: NOW });
  const s = api.calls.filter(([p]) => p === 'search').map(([, p]) => p);
  assert.deepEqual(s.map((p) => p.order), ['viewCount', 'relevance']);
  assert.equal(s[0].regionCode, 'VN'); assert.equal(s[0].relevanceLanguage, 'vi'); assert.equal(s[0].publishedAfter, '2026-12-13T00:00:00.000Z');
  assert.equal(r.videos[0].speed, 500); assert.equal(r.videos[0].boost, 5); assert.equal(r.videos[0].seconds, 65); assert.equal(store.searches(), 2);
});
test('YouTube: quét xu hướng thế giới đọc bảng mọi nước, nước lỗi không làm hỏng cả lượt', async () => {
  const api = ytApi([yv('a', 'x', 'c1', 10)], { videos: (p) => { if (p.chart && p.regionCode === 'LA') throw explainError(400, { error: { message: 'bad region' } }); } });
  const r = await scanYoutube({ api, store: await ytStore(), now: NOW });
  assert.equal(r.videos[0].regions.length, REGIONS.length - 1); assert.deepEqual(r.failed.map((f) => f.label), ['LA']);
  assert.equal(api.calls.filter(([p]) => p === 'search').length, searchCost([], 1)); assert.ok(!('regionCode' in api.calls.find(([p]) => p === 'search')[1]));
});
test('YouTube: hết lượt tìm thì ngừng tìm nhưng giữ phần đã đọc; mã sai thì dừng hẳn', async () => {
  const quota = explainError(403, { error: { errors: [{ reason: 'quotaExceeded' }] } }), key = explainError(400, { error: { message: 'API key not valid. Please pass a valid API key.', details: [{ reason: 'API_KEY_INVALID' }] } });
  assert.equal(quota.kind, 'quota'); assert.equal(key.kind, 'key');
  const api = ytApi([yv('a', 'x', 'c1', 10)], { search: () => { throw quota; } });
  const r = await scanYoutube({ api, store: await ytStore(), region: 'VN', now: NOW });
  assert.equal(r.read, 1); assert.match(r.stopped, /hết hạn mức/); assert.equal(api.calls.filter(([p]) => p === 'search').length, 1);
  await assert.rejects(scanYoutube({ api: ytApi([], { videos: () => { throw key; } }), store: await ytStore(), region: 'VN', now: NOW }), /Mã API/);
});
test('YouTube: chủ đề cần nhiều kênh, gộp có dấu và không dấu, bỏ nhãn chung', () => {
  const v = (id, c, title, tags = [], speed = 100) => ({ id, channelId: c, channel: c, title, tags, speed, views: 10 });
  const { topics } = findTopics([v('1', 'a', 'Cơn sốt trà mãng cầu #shorts', ['tra mang cau']), v('2', 'b', 'Làm trà mãng cầu tại nhà', ['viral']), v('3', 'c', 'Riêng một kênh nói', [], 1e6), v('4', 'c', 'Riêng một kênh nói', [], 1e6)]);
  assert.equal(topics.length, 1); assert.match(topics[0].phrase, /mãng cầu/); assert.equal(topics[0].channels, 2);
  const jp = findTopics([v('1', 'a', '東京タワー 観光'), v('2', 'b', '東京タワー 夜景')]).topics.map((t) => t.phrase);
  assert.ok(jp.some((p) => p.includes('東京')), jp.join());
});
test('YouTube: tăng trưởng và chủ đề mới so với lần trước, dữ liệu cũ bị xóa', async () => {
  const store = await ytStore(), go = (videos, now) => scanYoutube({ api: ytApi(videos), store, keywords: ['x'], now });
  const first = await go([yv('a', 'x robot hút bụi', 'c1', 100), yv('b', 'x robot hút bụi', 'c2', 100)], NOW);
  assert.equal(first.videos[0].growth, null); assert.ok(first.topics.every((t) => t.fresh === null));
  const next = await go([yv('a', 'x robot hút bụi', 'c1', 700), yv('b', 'x robot hút bụi', 'c2', 100), yv('d', 'x ghế gấp gọn', 'c3', 1), yv('e', 'x ghế gấp gọn', 'c4', 1)], NOW + 6 * 36e5);
  assert.equal(next.videos[0].growth.gained, 600);
  assert.deepEqual(next.topics.map((t) => [/robot/.test(t.phrase), t.fresh]).sort(), [[false, true], [true, false]]);
  await store.prune(NOW + 40 * 864e5); assert.deepEqual(store.data.videos, {}); assert.deepEqual(store.data.topics, {});
});
test('YouTube: thử lại khi quá tốc độ, mã API không nằm trong địa chỉ', async () => {
  let n = 0; const seen = [];
  const f = async (url, o) => { seen.push([url, o.headers['x-goog-api-key']]); return n++ ? { ok: true, json: async () => ({ items: [] }) } : { ok: false, status: 429, json: async () => ({}) }; };
  await youtubeApi('BIMAT', { fetch: f, wait: 1 })('videos', { id: 'a', q: undefined });
  assert.equal(n, 2); assert.ok(!seen[0][0].includes('BIMAT') && !seen[0][0].includes('undefined')); assert.equal(seen[0][1], 'BIMAT');
});
