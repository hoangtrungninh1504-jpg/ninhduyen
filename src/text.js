// Chữ "kiểu" (𝗠𝗮́𝘆) → chữ thường, gộp dấu tổ hợp, bỏ khoảng trắng thừa.
export const normalize = (s) =>
  String(s ?? '').normalize('NFKC').toLowerCase().replace(/\s+/g, ' ').trim();

// Thống nhất vị trí dấu: "hoà" → "hòa", "thuỷ" → "thủy".
const TONES = { oa: ['oà', 'oá', 'oả', 'oã', 'oạ', 'òa', 'óa', 'ỏa', 'õa', 'ọa'], oe: ['oè', 'oé', 'oẻ', 'oẽ', 'oẹ', 'òe', 'óe', 'ỏe', 'õe', 'ọe'], uy: ['uỳ', 'uý', 'uỷ', 'uỹ', 'uỵ', 'ùy', 'úy', 'ủy', 'ũy', 'ụy'] };
const TONE_MAP = new Map(Object.values(TONES).flatMap((v) => v.slice(0, 5).map((x, i) => [x, v[i + 5]])));
const TONE_RE = new RegExp(`(?<!q)(${[...TONE_MAP.keys()].join('|')})(?!\\p{L})`, 'gu');
const canon = (s) => normalize(s).replace(TONE_RE, (m) => TONE_MAP.get(m));
const plain = (s) => normalize(s).normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/g, 'd').replace(/[^a-z0-9]/g, '');

/** Khớp nguyên cụm có dấu, hoặc hashtag viết liền không dấu (#mayruabatcongnghiep). */
export function matchesAny(text, keywords) {
  const t = canon(text);
  const tags = (t.match(/#[\p{L}\d_]+/gu) ?? []).map(plain);
  return keywords.some((k) => {
    const c = canon(k), p = plain(k);
    return c && (t.includes(c) || (p.length >= 8 && tags.some((g) => g.includes(p))));
  });
}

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

const CUE = /(?<!\p{L})(giảm giá|giá gốc|giá cũ|niêm yết|giảm|lương|tiết kiệm|cọc|trả góp|voucher|tặng|hoàn tiền|giá|chỉ từ|chỉ với|chỉ hơn|chỉ còn|còn|chỉ|đầu tư)(?!\p{L})/gu;
const GOOD = new Set(['giá', 'chỉ từ', 'chỉ với', 'chỉ hơn', 'chỉ còn', 'còn', 'chỉ', 'đầu tư']);

/** Chỉ giữ số tiền mà từ gợi ý gần nhất phía trước, trong cùng câu, là từ báo giá. Kèm trích dẫn để đối chiếu. */
export function extractOffers(text) {
  const out = [];
  const clauses = String(text ?? '').normalize('NFKC').split(/[\n!?;]+|\.\s+/).map(normalize);
  for (const t of clauses) {
    for (const m of t.matchAll(/(?<![\d.,])(?:\d[\d.,]*\s*(?:triệu|tr|vnđ|vnd|đồng|đ|₫)\d?(?![\p{L}\d])|\d{1,3}(?:[.,]\d{3}){2,3}(?![\d\p{L}]))/gu)) {
      const before = t.slice(Math.max(0, m.index - 45), m.index);
      const after = t.slice(m.index + m[0].length, m.index + m[0].length + 25);
      const cue = [...before.matchAll(CUE)].at(-1);
      if (!cue || !GOOD.has(cue[1]) || /^\s*(\/|mỗi|một)\s*(năm|tháng|ngày)/.test(after)) continue;
      const bare = /^[\d.,]+$/.test(m[0]);
      if (bare && before.length - cue.index - cue[1].length > 6) continue; // số trần phải đứng sát chữ "giá"
      for (const price of extractPrices(bare ? `${m[0]}đ` : m[0])) out.push({ price, quote: (before + m[0] + after).trim() });
    }
  }
  return out;
}

export const median = (xs) => {
  if (!xs.length) return null;
  const s = [...xs].sort((a, b) => a - b);
  const i = s.length >> 1;
  return s.length % 2 ? s[i] : (s[i - 1] + s[i]) / 2;
};

/** Đếm cụm "<phần đầu> + 1-3 chữ" theo số nhóm (page) khác nhau cùng dùng. */
export function countPhrases(items, cores) {
  const groups = new Map();
  for (const { group, text } of items) {
    for (const line of String(text ?? '').normalize('NFKC').split(/[\n.,;:!?()|/–"“”]+|\s-\s/).map(normalize)) {
      for (const core of cores.map(normalize)) {
        for (let i = line.indexOf(core); i >= 0; i = line.indexOf(core, i + 1)) {
          const words = line.slice(i + core.length).match(/^(?:\s+\p{L}+){1,3}/u)?.[0].trim().split(/\s+/) ?? [];
          for (let n = 1; n <= words.length; n++) {
            const last = words[n - 1];
            if (STOP.has(last)) break;
            if (n === 1 && words.length > 1 && !STOP.has(words[1])) continue; // một chữ thường là nửa từ ghép
            const phrase = `${core} ${words.slice(0, n).join(' ')}`;
            if (!groups.has(phrase)) groups.set(phrase, new Set());
            groups.get(phrase).add(group);
          }
        }
      }
    }
  }
  return [...groups].map(([phrase, g]) => ({ phrase, groups: g.size }));
}
const STOP = new Set('là và cho của với có được giúp để này đó thì mà ở tại từ đến khi như hay hoặc đã đang sẽ không chỉ cần nào gì bạn anh chị em mình bên rất ra vào trong ngoài lên xuống bằng sạch giá mới chính về theo tự'.split(' '));
