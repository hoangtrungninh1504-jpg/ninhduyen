// Chữ "kiểu" (𝗠𝗮́𝘆) → chữ thường, gộp dấu tổ hợp, bỏ khoảng trắng thừa.
export const normalize = (s) =>
  String(s ?? '').normalize('NFKC').toLowerCase().replace(/\s+/g, ' ').trim();

export const matchesAny = (text, keywords) => {
  const t = normalize(text);
  return keywords.some((k) => normalize(k) && t.includes(normalize(k)));
};

/** Tìm giá VND trong nội dung: "10 triệu", "10tr5", "12.500.000đ". */
export function extractPrices(text) {
  const t = normalize(text);
  const out = [];
  for (const m of t.matchAll(/(?<![\d.,])(\d{1,3}(?:[.,]\d{1,2})?)\s*(?:triệu|tr)(\d)?(?![\p{L}\d])/gu))
    out.push(Math.round((parseFloat(m[1].replace(',', '.')) + (m[2] ? Number(m[2]) / 10 : 0)) * 1e6));
  for (const m of t.matchAll(/(?<![\d.,])(\d{1,3}(?:[.,]\d{3}){1,3})\s*(?:vnđ|vnd|đồng|đ|₫)(?!\p{L})/gu))
    out.push(Number(m[1].replace(/[.,]/g, '')));
  return [...new Set(out)];
}

/** Chỉ giữ số tiền có chữ báo giá đứng gần trước và không phải lương, tiền tiết kiệm, chi phí theo kỳ. Kèm trích dẫn để đối chiếu. */
export function extractOffers(text) {
  const t = normalize(text);
  const out = [];
  for (const m of t.matchAll(/(?<![\d.,])\d[\d.,]*\s*(?:triệu|tr|vnđ|vnd|đồng|đ|₫)\d?(?![\p{L}\d])/gu)) {
    const before = t.slice(Math.max(0, m.index - 45), m.index);
    const after = t.slice(m.index + m[0].length, m.index + m[0].length + 25);
    if (!/(?<!\p{L})(giá|chỉ từ|chỉ với|chỉ hơn|chỉ còn|đầu tư)(?!\p{L})/u.test(before)) continue;
    if (/lương|tiết kiệm|giảm|cọc|trả góp|voucher|tặng/.test(before) || /^\s*(\/|mỗi|một)\s*(năm|tháng|ngày)/.test(after)) continue;
    for (const price of extractPrices(m[0])) out.push({ price, quote: (before + m[0] + after).trim() });
  }
  return out;
}

export const median = (xs) => {
  if (!xs.length) return null;
  const s = [...xs].sort((a, b) => a - b);
  const i = s.length >> 1;
  return s.length % 2 ? s[i] : (s[i - 1] + s[i]) / 2;
};
