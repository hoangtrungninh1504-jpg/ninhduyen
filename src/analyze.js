import { extractOffers, median } from './text.js';

const days = (from, now) => Math.floor((now - new Date(from)) / 864e5);

export function analyze({ keywords, country, meta, minPrice = 0, now = new Date() }) {
  const ads = meta.ads.filter((a) => a.relevant);
  const pages = new Map();
  for (const a of ads) {
    const p = pages.get(a.pageId) ?? { id: a.pageId, name: a.page, likes: a.pageLikes, ads: 0, oldest: a.start, offers: [] };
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

  const range = (xs) => (xs.length ? { min: Math.min(...xs), median: median(xs), max: Math.max(...xs), n: xs.length } : null);

  // Page đang quảng cáo mà chưa đọc hết thì số quảng cáo của page chỉ là tối thiểu.
  const known = meta.searches.filter((s) => s.total !== null);
  const total = known.reduce((n, s) => n + s.total, 0);
  const coverage = known.length === meta.searches.length && total
    ? known.reduce((n, s) => n + (s.end ? s.total : Math.min(s.got, s.total)), 0) / total : null;
  const r = {
    keywords, country, date: now.toISOString().slice(0, 10), minPrice, meta, coverage,
    ads, unsure: meta.ads.filter((a) => a.unsure), pages: ranked, longRunning, recent, offers, adPrice: range(offers.map((o) => o.price)),
  };
  r.signals = signals(r);
  return r;
}

// Mỗi tín hiệu kèm số liệu. Thiếu dữ liệu thì ghi "chưa đủ dữ liệu", không tự cho điểm.
function signals({ meta, coverage, pages }) {
  const none = (name, why) => ({ name, level: 'chưa đủ dữ liệu', evidence: why });
  const out = [];
  // Dùng tổng số Meta công bố, vì danh sách lấy được bị lệch về quảng cáo cũ do cách chia lát.
  const both = (meta.older ?? []).filter((o) => o.total > 0 && o.older90 !== null);
  const total = both.reduce((n, o) => n + o.total, 0), old = both.reduce((n, o) => n + Math.min(o.older90, o.total), 0);
  if (total < 20) out.push(none('Nhu cầu', 'Chưa đọc được đủ số tổng do Meta công bố'));
  else out.push({ name: 'Nhu cầu', level: old / total >= 0.4 ? 'tích cực' : old / total >= 0.15 ? 'trung bình' : 'chưa rõ',
    evidence: `Theo số tổng của Meta, ${old}/${total} quảng cáo khớp cụm từ khóa đã có từ trước 90 ngày. Quảng cáo được duy trì lâu thường là dấu hiệu bán được` });
  const pct = coverage === null ? 'chưa rõ tỷ lệ' : `đã đọc ${Math.round(coverage * 100)}% quảng cáo theo từ khóa`;
  if (pages.length >= 40) out.push({ name: 'Cạnh tranh', level: 'cao', evidence: `Ít nhất ${pages.length} page đang chạy (${pct})` });
  else if (coverage === null || coverage < 0.8) out.push(none('Cạnh tranh', `Đã thấy ${pages.length} page, ${pct}, nên chưa kết luận`));
  else out.push({ name: 'Cạnh tranh', level: pages.length >= 10 ? 'trung bình' : 'thấp', evidence: `${pages.length} page đang chạy (${pct})` });
  out.push(none('Khách hàng', 'Chưa có nguồn đánh giá'));
  return out;
}
