import test from 'node:test';
import assert from 'node:assert/strict';
import { extractOffers, extractPrices, matchesAny, median } from '../src/text.js';
import { parseHtml, parseGraphql, isRateLimited } from '../src/sources/metaAds.js';
import { parseSearch } from '../src/sources/tiki.js';
import { analyze } from '../src/analyze.js';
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
  assert.equal(parseGraphql(JSON.stringify({ data }) + '\n{"x":1}').length, 1);
  assert.ok(isRateLimited('{"errors":[{"message":"Rate limit exceeded","code":1675004}]}'));
});
test('báo cáo: lọc nhiễu, escape HTML, không chấm điểm khi thiếu dữ liệu', () => {
  const { ads } = parseHtml(`<script type="application/json">${JSON.stringify({ search_results_connection: { count: 2, e: [raw('1', 'Máy rửa bát công nghiệp <script>x</script> giá 20 triệu'.replaceAll('</', '<\\/')), raw('2', 'thuốc trừ sâu')] } })}</script>`);
  const meta = { status: 'partial', searches: [{ keyword: kw[0], total: null, got: 2 }], ads: ads.map((a) => ({ ...a, relevant: matchesAny(a.text, kw) })) };
  const tiki = { status: 'ok', products: parseSearch({ data: [{ id: 1, name: 'Máy rửa bát công nghiệp X', price: 7e7, review_count: 0, rating_average: 0 }, { id: 2, name: 'Máy rửa bát Bosch', price: 2e7 }] }, kw) };
  const r = analyze({ keywords: kw, country: 'VN', meta, tiki });
  assert.equal(r.ads.length, 1);
  assert.equal(r.products.length, 1);
  assert.equal(r.adPrice.median, 20e6);
  assert.equal(r.signals[0].level, 'chưa đủ dữ liệu');
  const blocked = analyze({ keywords: kw, country: 'VN', meta, tiki: { status: 'blocked', products: [] } });
  assert.match(renderReport(blocked), /chưa lấy được dữ liệu/);
  const html = renderReport(r);
  assert.ok(!html.includes('<script') && !html.includes('Shop <b>'));
});
