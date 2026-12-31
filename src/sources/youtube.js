import { mkdir, readFile, rename, rm, writeFile } from 'node:fs/promises';

const API = 'https://www.googleapis.com/youtube/v3/';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const HOUR = 36e5, DAY = 24 * HOUR;
/** Điều khoản YouTube API: dữ liệu công khai chỉ được lưu tối đa 30 ngày nếu không làm mới. */
export const KEEP_DAYS = 30;

/** Các nước YouTube có bảng xếp hạng riêng. */
export const REGIONS = 'AE AR AT AU AZ BA BD BE BG BH BO BR BY CA CH CL CO CR CY CZ DE DK DO DZ EC EE EG ES FI FR GB GE GH GR GT HK HN HR HU ID IE IL IN IQ IS IT JM JO JP KE KH KR KW KZ LA LB LI LK LT LU LV LY MA MD ME MK MT MX MY NG NI NL NO NP NZ OM PA PE PG PH PK PL PR PT PY QA RO RS RU SA SE SG SI SK SN SV TH TN TR TW TZ UA UG US UY VE VN YE ZA ZW'.split(' ');

export const CATEGORIES = { 1: 'Phim và hoạt hình', 2: 'Ô tô, xe máy', 10: 'Âm nhạc', 15: 'Thú cưng, động vật', 17: 'Thể thao', 19: 'Du lịch', 20: 'Trò chơi', 22: 'Con người, blog', 23: 'Hài', 24: 'Giải trí', 25: 'Tin tức', 26: 'Hướng dẫn, làm đẹp', 27: 'Giáo dục', 28: 'Khoa học, công nghệ' };
// Bảng thịnh hành chỉ còn nhạc, phim, game (từ 7/2025), nên các thể loại khác phải lấy bằng tìm kiếm.
const CHARTS = { 0: 'chung', 10: 'âm nhạc', 20: 'trò chơi' };
const SEARCH_CATEGORIES = Object.keys(CATEGORIES);

/** Số lượt tìm kiếm một lần quét sẽ dùng. Google cho mặc định 100 lượt mỗi ngày. */
export const searchCost = (keywords, pages) => (keywords.length ? keywords.length * 2 : SEARCH_CATEGORIES.length) * pages;

export class YoutubeError extends Error {
  constructor(message, kind) { super(message); this.kind = kind; }
}

/** Lỗi của Google → câu dễ hiểu. kind: key | quota | rate | other. */
export function explainError(status, body) {
  const e = body?.error ?? {}, message = String(e.message ?? '').replace(/<[^>]+>/g, '');
  const reasons = [...(e.errors ?? []).map((x) => x.reason), ...(e.details ?? []).map((x) => x.reason), e.status].filter(Boolean).join(' ');
  if (/quotaExceeded|dailyLimitExceeded/i.test(reasons) || (/RESOURCE_EXHAUSTED|rateLimitExceeded/i.test(reasons) && /per day/i.test(message))) return new YoutubeError('Đã hết hạn mức YouTube hôm nay, hạn mức mở lại lúc 14–15 giờ chiều Việt Nam', 'quota');
  if (/rateLimitExceeded|RATE_LIMIT|RESOURCE_EXHAUSTED/i.test(reasons) || status === 429) return new YoutubeError('YouTube đang giới hạn tốc độ', 'rate');
  if (/accessNotConfigured|SERVICE_DISABLED/i.test(reasons)) return new YoutubeError('Mã API chưa bật dịch vụ YouTube Data API v3', 'key');
  if (/keyInvalid|API_KEY|ipRefererBlocked|ACCESS_DENIED/i.test(reasons) || /API key/i.test(message) || status === 401) return new YoutubeError('Mã API không đúng hoặc đang bị giới hạn quyền', 'key');
  return new YoutubeError(message.slice(0, 160) || `YouTube trả lỗi ${status}`, status >= 500 ? 'rate' : 'other');
}

/** Gọi API, thử lại khi lỗi mạng hoặc quá tốc độ. Mã API đi trong header để không lộ trong địa chỉ. */
export function youtubeApi(key, { fetch: f = fetch, wait = 1500 } = {}) {
  return async (path, params) => {
    const url = `${API}${path}?${new URLSearchParams(Object.entries(params).filter(([, v]) => v != null && v !== ''))}`;
    for (let i = 0; ; i++) {
      let err;
      try {
        const r = await f(url, { headers: { 'x-goog-api-key': key }, signal: AbortSignal.timeout(30000) });
        const body = await r.json().catch(() => null);
        if (r.ok && body) return body;
        err = explainError(r.status, body);
      } catch { err = new YoutubeError('Không kết nối được với YouTube', 'rate'); }
      if (err.kind !== 'rate' || i >= 2) throw err;
      await sleep(wait * 2 ** i);
    }
  };
}

const int = (x) => (x == null || !Number.isFinite(Number(x)) ? null : Number(x));
export function seconds(iso) {
  const m = String(iso ?? '').match(/^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$/);
  return m ? (+m[1] || 0) * 86400 + (+m[2] || 0) * 3600 + (+m[3] || 0) * 60 + (+m[4] || 0) : null;
}
export const toVideo = (v) => ({
  id: v.id, title: v.snippet.title ?? '', channelId: v.snippet.channelId, channel: v.snippet.channelTitle ?? '', date: v.snippet.publishedAt,
  category: v.snippet.categoryId, tags: v.snippet.tags ?? [], about: String(v.snippet.description ?? '').slice(0, 1500),
  live: v.snippet.liveBroadcastContent === 'live', seconds: seconds(v.contentDetails?.duration),
  views: int(v.statistics?.viewCount), likes: int(v.statistics?.likeCount), comments: int(v.statistics?.commentCount),
});
export const toChannel = (c) => ({
  id: c.id, name: c.snippet?.title ?? '', country: c.snippet?.country ?? null, since: c.snippet?.publishedAt ?? null,
  subs: c.statistics?.hiddenSubscriberCount ? null : int(c.statistics?.subscriberCount), totalViews: int(c.statistics?.viewCount), totalVideos: int(c.statistics?.videoCount),
});

/** Ngôn ngữ chính của một nước, để YouTube ưu tiên kết quả đúng tiếng. */
export function languageOf(region) {
  const l = new Intl.Locale(`und-${region}`).maximize();
  return l.language === 'zh' ? `zh-${l.script}` : l.language;
}

/** Bỏ dấu để gộp "sơn tùng" với "son tung". Chỉ bỏ dấu chữ Latinh, giữ nguyên chữ Thái, Hindi, Nhật. */
export const fold = (s) => String(s ?? '').normalize('NFKC').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').normalize('NFC').replace(/đ/g, 'd').replace(/\s+/g, ' ').trim();

/** Video có đủ mọi chữ của ít nhất một từ khóa. */
export function mentions(v, keywords) {
  const text = fold(`${v.title}\n${v.tags.join('\n')}\n${v.about}\n${v.channel}`);
  return keywords.some((k) => fold(k).split(' ').every((w) => text.includes(w)));
}

const STOP = new Set(fold(`the a an of to in on at for and or with from by is are was be this that these it its my your our his her their you we i he she they me what how why when who which not no do does did can will just out up vs ft feat part ep new all more most
là và cho của với có được để này đó thì mà ở tại từ đến khi như hay hoặc đã đang sẽ không chỉ cần nào gì bạn anh chị em mình tôi rất ra vào trong ngoài lên xuống bằng những các một hai ba người cách tập phần
de la el los las en un una y que con por para del se su al es le les des du et est dans pour sur une au avec der die das und ist mit von im den ein eine auf zu o os as da do em um uma com na no e di il che per non
の に は を た が で て と し れ さ ある する から な こと も 的 了 是 在 我 你 他 不 和 这 那 이 그 저 और का के की है में से को ये और`).split(' '));
// Nhãn chung chung, xuất hiện ở mọi chủ đề.
const GENERIC = new Set(fold('shorts|short|short video|shorts video|youtube shorts|ytshorts|youtubeshorts|shortsfeed|shorts feed|shortvideo|shortsvideo|viral|viral video|viral videos|viral shorts|viralvideo|viralshorts|viralshort|trending|trending video|trending shorts|trendingshorts|trend|video|videos|youtube|youtube video|yt|new|new video|fyp|foryou|for you|tiktok|reels|reel|subscribe|like|explore|explorepage|official|official video|music video|official music video|official mv|official audio|lyric video|lyrics|mv|vlog|vlogs|funny|funny video|funny videos|comedy|live|livestream|live stream|full|full video|hd|4k|episode|trailer|official trailer|teaser|official teaser|highlights|video ngắn|xu hướng|thịnh hành|hài|hài hước|tin tức|tin mới|mới nhất|tin tức mới nhất|news|breaking news|latest news|music|song|songs|new song|gaming|games|game|gameplay|entertainment|love|facts|best|top|2024|2025|2026|2027').split('|'));
// Chữ viết liền (Trung, Nhật, Thái, Lào, Khmer): một từ từ 3 ký tự đã đủ làm chủ đề.
const NO_SPACE = /^[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}ー\p{Script=Thai}\p{Script=Lao}\p{Script=Khmer}]{3,}$/u;
const segmenter = new Intl.Segmenter('und', { granularity: 'word' });

/** Các cụm có thể là chủ đề của một video: hashtag, tag người đăng tự gắn, và cụm 2–3 chữ trong tiêu đề. */
export function phrasesOf(v) {
  const out = new Map();
  const add = (s) => {
    const text = s.normalize('NFKC').replace(/\s+/g, ' ').trim(), key = fold(text);
    if (key.length < 3 && !/[^\u0000-\u024f]{2}/.test(key)) return;
    if (key.length > 40 || GENERIC.has(key) || STOP.has(key) || /^[\d\W_]+$/u.test(key.replace(/\p{L}/gu, 'a'))) return;
    if (!out.has(key)) out.set(key, text.toLowerCase());
  };
  for (const m of v.title.matchAll(/#([\p{L}\p{M}\d_]+)/gu)) add(m[1]);
  for (const t of v.tags) if (t.split(/\s+/).length <= 4) add(t.replace(/^#/, ''));
  for (const part of v.title.replace(/#[\p{L}\p{M}\d_]+/gu, '|').split(/[|:;,.!?()[\]{}"“”/\n【】「」•~–—]+|\s-\s/)) {
    const w = [...segmenter.segment(part)].filter((x) => x.isWordLike);
    for (let i = 0; i < w.length; i++) for (let k = NO_SPACE.test(w[i].segment) ? 1 : 2; k <= 3 && i + k <= w.length; k++) {
      const edge = [w[i], w[i + k - 1]].map((x) => fold(x.segment));
      if (edge.some((x) => STOP.has(x) || /^\d+$/.test(x))) continue;
      add(part.slice(w[i].index, w[i + k - 1].index + w[i + k - 1].segment.length));
    }
  }
  return out;
}

/**
 * Chủ đề mới nổi: nhiều kênh khác nhau cùng làm trong khoảng ngày đã chọn, và video của họ lên view nhanh.
 * Mỗi kênh chỉ góp video nhanh nhất, để một kênh hay một video khổng lồ không tự tạo ra "chủ đề".
 */
export function findTopics(videos, { keywords = [], top = 60 } = {}) {
  const map = new Map(), skip = new Set(keywords.map(fold)), min = videos.length < 150 ? 2 : 3;
  for (const v of videos) for (const [key, text] of phrasesOf(v)) {
    if (skip.has(key)) continue;
    let t = map.get(key); if (!t) map.set(key, t = { key, phrase: text, ids: new Set(), best: new Map(), views: 0 });
    if (text.normalize('NFD').length > t.phrase.normalize('NFD').length) t.phrase = text; // ưu tiên cách viết có dấu
    t.ids.add(v.id); t.views += v.views ?? 0;
    t.best.set(v.channelId, Math.max(t.best.get(v.channelId) ?? 0, v.speed ?? 0));
  }
  const all = [...map.values()].filter((t) => t.best.size >= min);
  for (const t of all) t.score = [...t.best.values()].reduce((s, x) => s + Math.log10(1 + x), 0);
  all.sort((a, b) => b.score - a.score || b.key.length - a.key.length);
  const picked = [];
  for (const t of all) {
    if (picked.length >= top) break;
    const same = picked.some((p) => {
      const both = [...t.ids].filter((i) => p.ids.has(i)).length, like = both / (t.ids.size + p.ids.size - both);
      return like >= 0.85 || (like >= 0.5 && (p.key.includes(t.key) || t.key.includes(p.key)));
    });
    if (!same) picked.push(t);
  }
  return { keys: all.map((t) => t.key), topics: picked.map((t) => ({ key: t.key, phrase: t.phrase, ids: [...t.ids], channels: t.best.size, views: t.views, speed: [...t.best.values()].reduce((a, b) => a + b, 0), score: t.score })) };
}

const pacificDay = (d) => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Los_Angeles' }).format(d);

/** Kho YouTube: mốc view/người đăng ký để tính tăng trưởng, chủ đề đã thấy, danh sách lượt quét, số lượt tìm đã dùng. */
export async function openYoutubeStore(dir = 'data') {
  const file = `${dir}/kho-youtube.json`;
  let data = {};
  try { data = JSON.parse(await readFile(file, 'utf8')); } catch (e) { if (e.code !== 'ENOENT') throw e; }
  for (const k of ['videos', 'channels', 'topics']) data[k] ??= {};
  data.scans ??= []; data.quota ??= { day: '', searches: 0 };
  /** Ghi mốc mới, trả về mốc cũ nhất còn giữ, cách ít nhất một giờ. */
  const mark = (bag, id, value, now) => {
    if (value == null) return null;
    const old = bag[id] ?? [], first = old.find(([t]) => now - t >= HOUR) ?? null;
    if (!old.length || now - old.at(-1)[0] >= HOUR) bag[id] = [...old, [now, value]];
    return first && { since: new Date(first[0]).toISOString(), gained: value - first[1], perDay: ((value - first[1]) / (now - first[0])) * DAY };
  };
  return {
    data,
    video: (v, now) => mark(data.videos, v.id, v.views, now),
    channel: (c, now) => mark(data.channels, c.id, c.subs, now),
    /** Trả về hàm cho biết chủ đề có mới so với các lần quét trước cùng phạm vi. null: chưa có gì để so. */
    topicsSeen(scope, keys, now) {
      const old = data.topics[scope], next = { ...old };
      for (const k of keys.slice(0, 5000)) next[k] = now;
      data.topics[scope] = next;
      return (k) => (old && Object.keys(old).length ? !(k in old) : null);
    },
    searches: (now = Date.now()) => (data.quota.day === pacificDay(now) ? data.quota.searches : 0),
    countSearch(now = Date.now()) { data.quota = { day: pacificDay(now), searches: this.searches(now) + 1 }; },
    async prune(now = Date.now()) {
      const old = now - KEEP_DAYS * DAY;
      for (const bag of [data.videos, data.channels]) for (const id in bag) { bag[id] = bag[id].filter(([t]) => t >= old); if (!bag[id].length) delete bag[id]; }
      for (const s in data.topics) { for (const k in data.topics[s]) if (data.topics[s][k] < old) delete data.topics[s][k]; if (!Object.keys(data.topics[s]).length) delete data.topics[s]; }
      const gone = data.scans.filter((s) => Date.parse(s.date) < old);
      data.scans = data.scans.filter((s) => !gone.includes(s));
      for (const s of gone) await rm(`${dir}/youtube-${s.id}.json`, { force: true });
    },
    async save() {
      await mkdir(dir, { recursive: true });
      await writeFile(`${file}.tmp`, JSON.stringify(data));
      for (let i = 0; ; i++) {
        try { return await rename(`${file}.tmp`, file); } catch (e) { // Windows đôi khi khóa file trong chốc lát
          if (i >= 5 || !['EPERM', 'EACCES', 'EBUSY'].includes(e.code)) throw e;
          await sleep(200 * (i + 1));
        }
      }
    },
  };
}

/**
 * Có từ khóa: tìm video theo từ khóa. Không có: đọc bảng thịnh hành và video nhiều view nhất của từng thể loại.
 * region: mã nước, hoặc 'ALL' cho toàn thế giới.
 */
export async function scanYoutube({ api, keywords = [], region = 'ALL', days = 7, pages = 1, store, now = Date.now(), log = () => {}, onProgress = () => {}, signal = {} }) {
  const world = region === 'ALL', after = new Date(now - days * DAY).toISOString();
  const place = world ? {} : { regionCode: region, relevanceLanguage: languageOf(region) };
  const full = new Map(), ids = new Map(), charts = new Map(); // video đủ số liệu, id cần đọc thêm → do tìm theo độ liên quan, id → nước
  const steps = [];
  if (keywords.length) for (const q of keywords) for (const order of ['viewCount', 'relevance']) steps.push({ kind: 'search', label: q, name: order === 'viewCount' ? 'Nhiều lượt xem nhất' : 'Sát từ khóa nhất', q, order });
  else {
    for (const r of world ? REGIONS : [region]) steps.push({ kind: 'chart', label: r, name: 'Bảng thịnh hành', region: r });
    for (const c of SEARCH_CATEGORIES) steps.push({ kind: 'search', label: CATEGORIES[c], name: 'Nhiều lượt xem nhất trong thể loại', order: 'viewCount', category: c });
  }
  for (const s of steps) Object.assign(s, { state: 'wait', got: null });
  const count = () => new Set([...full.keys(), ...ids.keys()]).size;
  const tell = (current) => onProgress({ current, ads: count(), steps: steps.map(({ kind, label, name, state, got, error }) => ({ kind, label, name, state, got, error })) });

  const readChart = async (s) => {
    let got = 0, seen = 0, last = null;
    for (const c of Object.keys(CHARTS)) {
      let pageToken;
      for (let p = 0; p < (world ? 1 : 4) && !signal.stop; p++) {
        let r;
        try { r = await api('videos', { part: 'snippet,statistics,contentDetails', chart: 'mostPopular', regionCode: s.region, videoCategoryId: c, maxResults: 50, pageToken }); } catch (e) {
          if (e.kind !== 'other') throw e;
          last = e; break; // nước này không có bảng cho thể loại đó
        }
        seen++;
        for (const x of r.items ?? []) {
          if (!full.has(x.id)) { full.set(x.id, toVideo(x)); got++; }
          if (!charts.has(x.id)) charts.set(x.id, new Set());
          charts.get(x.id).add(s.region);
        }
        if (!(pageToken = r.nextPageToken)) break;
      }
    }
    if (!seen && last) throw last;
    return got;
  };
  const readSearch = async (s) => {
    let got = 0, pageToken;
    for (let p = 0; p < pages && !signal.stop; p++) {
      store.countSearch();
      const r = await api('search', { part: 'snippet', type: 'video', q: s.q, order: s.order, videoCategoryId: s.category, publishedAfter: after, maxResults: 50, pageToken, ...place });
      for (const x of r.items ?? []) {
        const id = x.id?.videoId; if (!id) continue;
        if (!ids.has(id) && !full.has(id)) got++;
        ids.set(id, ids.get(id) || s.order === 'relevance');
      }
      if (!(pageToken = r.nextPageToken)) break;
    }
    return got;
  };

  let stopped = null; const spent = new Set();
  for (const s of steps) {
    if (signal.stop) { stopped = 'Anh bấm dừng'; break; }
    if (spent.has(s.kind)) { Object.assign(s, { state: 'fail', error: stopped }); continue; }
    s.state = 'run'; tell(s.label);
    try {
      s.got = await (s.kind === 'chart' ? readChart(s) : readSearch(s));
      s.state = 'done';
      log(`${s.label}, ${s.name.toLowerCase()}: thêm ${s.got} video`);
    } catch (e) {
      if (e.kind === 'key') throw e;
      Object.assign(s, { state: 'fail', error: e.message });
      log(`${s.label}: ${e.message}`);
      if (e.kind === 'quota') { stopped = e.message; spent.add(s.kind); } // tìm kiếm và đọc bảng có hạn mức riêng
    }
    tell(s.label);
  }

  /** Đọc số liệu theo lô 50, 4 lô một lúc. */
  const batch = async (path, part, list, use) => {
    const groups = []; for (let i = 0; i < list.length; i += 50) groups.push(list.slice(i, i + 50));
    let missed = 0;
    for (let i = 0; i < groups.length; i += 4) await Promise.all(groups.slice(i, i + 4).map(async (g) => {
      try { for (const x of (await api(path, { part, id: g.join(','), maxResults: 50 })).items ?? []) use(x); } catch (e) {
        if (e.kind === 'key') throw e;
        missed += g.length; if (e.kind === 'quota') stopped = e.message;
      }
    }));
    if (missed) log(`Thiếu số liệu của ${missed} ${path === 'videos' ? 'video' : 'kênh'}`);
    return missed;
  };
  tell('Đọc lượt xem của video');
  const missedVideos = await batch('videos', 'snippet,statistics,contentDetails', [...ids.keys()].filter((i) => !full.has(i)), (x) => full.set(x.id, toVideo(x)));
  const videos = [...full.values()].filter((v) => !keywords.length || ids.get(v.id) || mentions(v, keywords));
  tell('Đọc thông tin kênh');
  const info = new Map();
  const missedChannels = await batch('channels', 'snippet,statistics', [...new Set(videos.map((v) => v.channelId))], (x) => info.set(x.id, toChannel(x)));

  const mine = new Map();
  for (const v of videos) {
    v.speed = v.views == null ? null : v.views / Math.max(1, (now - Date.parse(v.date)) / HOUR);
    v.recent = Date.parse(v.date) >= Date.parse(after);
    v.growth = store.video(v, now);
    v.regions = [...(charts.get(v.id) ?? [])];
    const c = info.get(v.channelId);
    v.country = c?.country ?? null; v.subs = c?.subs ?? null;
    v.boost = v.views != null && c?.subs ? v.views / c.subs : null;
    if (!mine.has(v.channelId)) mine.set(v.channelId, []);
    mine.get(v.channelId).push(v);
  }
  const channels = [...mine].map(([id, vs]) => {
    const c = info.get(id) ?? { id, name: vs[0].channel, country: null, since: null, subs: null, totalViews: null, totalVideos: null };
    return { ...c, name: c.name || vs[0].channel, found: vs.length, views: vs.reduce((s, v) => s + (v.views ?? 0), 0), speed: vs.reduce((s, v) => s + (v.speed ?? 0), 0), regions: new Set(vs.flatMap((v) => v.regions)).size, growth: store.channel(c, now) };
  }).sort((a, b) => b.views - a.views);

  const { topics, keys } = findTopics(videos.filter((v) => v.recent), { keywords });
  const isNew = store.topicsSeen(`${region}|${days}|${keywords.map(fold).sort().join(',')}`, keys, now);
  for (const t of topics) { t.fresh = isNew(t.key); delete t.key; }

  // Giữ video nhiều view, video lên nhanh và mọi video thuộc chủ đề; bỏ phần đuôi để báo cáo mở nhanh.
  const keep = new Set([...topics.flatMap((t) => t.ids), ...['views', 'speed'].flatMap((k) => [...videos].sort((a, b) => (b[k] ?? 0) - (a[k] ?? 0)).slice(0, 1000).map((v) => v.id))]);
  return {
    keywords, region, days, pages, date: new Date(now).toISOString(), stopped, read: videos.length, channelsRead: channels.length, missed: missedVideos, missedChannels,
    failed: steps.filter((s) => s.state === 'fail').map((s) => ({ label: s.label, error: s.error })), topics, channels: channels.slice(0, 1500),
    videos: videos.filter((v) => keep.has(v.id)).map(({ tags, about, ...v }) => v).sort((a, b) => (b.views ?? 0) - (a.views ?? 0)),
  };
}
