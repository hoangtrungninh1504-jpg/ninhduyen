import { readdir, readFile } from 'node:fs/promises';

/** Danh sách báo cáo, mới nhất trước. Bỏ qua file hỏng hoặc của bản cũ. */
export async function listReports() {
  const ids = (await readdir('data').catch(() => [])).map((f) => f.match(/^(\d{17})\.json$/)?.[1]).filter(Boolean).sort().reverse().slice(0, 20);
  const all = await Promise.all(ids.map(async (id) => {
    try {
      const r = JSON.parse(await readFile(`data/${id}.json`, 'utf8'));
      const [, y, mo, d, h, mi, s] = id.match(/^(\d{4})(\d\d)(\d\d)(\d\d)(\d\d)(\d\d)/);
      return { id, keywords: r.keywords, ads: r.ads.length, pages: r.pages.length, status: r.meta.status, time: `${y}-${mo}-${d}T${h}:${mi}:${s}Z` };
    } catch { return null; }
  }));
  return all.filter(Boolean);
}

/** Phần dữ liệu giao diện cần, bỏ các trường lặp lại để tải nhanh. */
export function trimReport(id, r) {
  const totals = new Map((r.meta.pages ?? []).map((p) => [p.id, p.total]));
  // Báo cáo cũ chưa lưu id của page.
  const idOf = (p) => p.id ?? r.ads.find((a) => a.page === p.name)?.pageId ?? p.name;
  return {
    id, keywords: r.keywords, country: r.country, date: r.date, status: r.meta.status, changes: r.meta.changes ?? null, stopped: r.meta.stopped ?? null, signals: r.signals ?? [], price: r.adPrice ?? null, long: r.longRunning.length, unsure: r.unsure?.length ?? 0,
    searches: r.meta.searches.map((s) => ({ keyword: s.keyword, got: s.got, total: s.total, end: Boolean(s.end) })), steps: r.meta.steps ?? [],
    pages: r.pages.map((p) => ({ id: idOf(p), name: p.name, ads: p.ads, likes: p.likes, oldest: p.oldest, total: totals.get(idOf(p)) ?? null })),
    ads: r.ads.map(({ id: adId, pageId, text, start, media, url }) => ({ id: adId, pageId, text, start, media, url })),
  };
}
