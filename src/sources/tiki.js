import { matchesAny } from '../text.js';

export function parseSearch(json, keywords) {
  return (json.data ?? []).map((x) => ({
    id: x.id,
    name: x.name,
    price: x.price ?? null,
    sold: x.quantity_sold?.value ?? null,
    rating: x.review_count ? x.rating_average : null,
    reviews: x.review_count ?? 0,
    url: `https://tiki.vn/${x.url_path ?? `p${x.id}.html`}`,
    relevant: matchesAny(x.name, keywords),
  }));
}

async function getJson(page, url) {
  const r = await page.goto(url, { timeout: 30000 });
  const body = await r.text();
  try { return JSON.parse(body); } catch { return null; } // trang chặn của tường lửa là HTML
}

export async function tiki(browser, { keywords, country, delay = 4000, log = () => {} }) {
  if (country !== 'VN') return { status: 'skipped', products: [] };
  const page = await browser.newPage();
  const products = new Map();
  let blocked = false;
  try {
    for (const k of keywords) {
      const d = await getJson(page, `https://tiki.vn/api/v2/products?limit=40&q=${encodeURIComponent(k)}`);
      if (!d) { blocked = true; break; }
      for (const p of parseSearch(d, keywords)) products.set(p.id, p);
      await page.waitForTimeout(delay);
    }
    for (const p of [...products.values()].filter((p) => p.relevant).slice(0, 10)) {
      if (blocked) break;
      const d = await getJson(page, `https://tiki.vn/api/v2/products/${p.id}`);
      if (!d) { blocked = true; break; }
      p.specs = (d.specifications ?? []).flatMap((g) => g.attributes ?? []).map((a) => [a.name, a.value]);
      if (p.reviews) {
        await page.waitForTimeout(delay);
        const r = await getJson(page, `https://tiki.vn/api/v2/reviews?product_id=${p.id}&limit=20`);
        if (!r) { blocked = true; break; }
        p.comments = (r.data ?? []).filter((c) => c.content).map((c) => ({ rating: c.rating, text: c.content }));
      }
      await page.waitForTimeout(delay);
    }
  } finally {
    await page.close();
  }
  const list = [...products.values()];
  log(`Tiki: ${list.length} sản phẩm${blocked ? ' (bị tường lửa chặn)' : ''}`);
  return { status: blocked ? (list.length ? 'partial' : 'blocked') : list.length ? 'ok' : 'empty', products: list };
}
