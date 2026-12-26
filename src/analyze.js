import { extractOffers, median } from './text.js';

const days = (from, now) => Math.floor((now - new Date(from)) / 864e5);

export function analyze({ keywords, country, meta, tiki, minPrice = 0, now = new Date() }) {
  const ads = meta.ads.filter((a) => a.relevant);
  const pages = new Map();
  for (const a of ads) {
    const p = pages.get(a.pageId) ?? { name: a.page, likes: a.pageLikes, ads: 0, oldest: a.start, offers: [] };
    p.ads++;
    if (a.start && (!p.oldest || a.start < p.oldest)) p.oldest = a.start;
    p.offers.push(...extractOffers(a.text).filter((x) => x.price >= minPrice).map((x) => ({ ...x, page: a.page, url: a.url })));
    pages.set(a.pageId, p);
  }
  const ranked = [...pages.values()].sort((a, b) => b.ads - a.ads);
  const longRunning = ads.filter((a) => a.start && days(a.start, now) >= 90);
  const recent = ads.filter((a) => a.start && days(a.start, now) <= 30);
  // Mỗi page chỉ tính một lần cho mỗi mức giá.
  const offers = ranked.flatMap((p) => [...new Map(p.offers.map((o) => [o.price, o])).values()]);

  const products = tiki.products.filter((p) => p.relevant);
  const shopPrices = products.map((p) => p.price).filter(Boolean);
  const reviews = products.reduce((n, p) => n + p.reviews, 0);
  const rating = reviews ? products.reduce((n, p) => n + (p.rating ?? 0) * p.reviews, 0) / reviews : null;
  const range = (xs) => (xs.length ? { min: Math.min(...xs), median: median(xs), max: Math.max(...xs), n: xs.length } : null);

  const r = {
    keywords, country, date: now.toISOString().slice(0, 10), minPrice, meta, tiki,
    ads, pages: ranked, longRunning, recent, products, reviews, rating,
    adPrice: range(offers.map((o) => o.price)), offers, shopPrice: range(shopPrices),
    noise: meta.ads.length - ads.length,
  };
  r.signals = signals(r);
  return r;
}

// Mỗi tín hiệu kèm số liệu. Thiếu dữ liệu thì ghi "chưa đủ dữ liệu", không tự cho điểm.
function signals({ tiki, ads, pages, longRunning, recent, products, reviews, rating }) {
  const none = (name, why) => ({ name, level: 'chưa đủ dữ liệu', evidence: why });
  const out = [];
  if (ads.length < 5) out.push(none('Nhu cầu', `Chỉ có ${ads.length} quảng cáo liên quan`));
  else {
    const share = longRunning.length / ads.length;
    out.push({ name: 'Nhu cầu', level: share >= 0.4 ? 'tích cực' : share >= 0.15 ? 'trung bình' : 'chưa rõ',
      evidence: `${longRunning.length}/${ads.length} quảng cáo đã chạy từ 90 ngày; ${recent.length} quảng cáo mới trong 30 ngày` });
  }
  if (!pages.length) out.push(none('Cạnh tranh', 'Chưa thấy page nào chạy quảng cáo'));
  else {
    const top3 = pages.slice(0, 3).reduce((n, p) => n + p.ads, 0) / ads.length;
    out.push({ name: 'Cạnh tranh', level: pages.length >= 40 ? 'cao' : pages.length >= 10 ? 'trung bình' : 'thấp',
      evidence: `${pages.length} page đang chạy; 3 page lớn nhất chiếm ${Math.round(top3 * 100)}% quảng cáo` });
  }
  out.push(reviews >= 10
    ? { name: 'Khách hàng', level: rating >= 4.5 ? 'hài lòng' : rating >= 4 ? 'khá' : 'nhiều phàn nàn', evidence: `${rating.toFixed(1)}/5 từ ${reviews} đánh giá` }
    : none('Khách hàng', tiki.status === 'blocked' || tiki.status === 'error' ? 'Chưa lấy được dữ liệu từ sàn' : `Chỉ có ${reviews} đánh giá trên ${products.length} sản phẩm đúng loại`));
  return out;
}
