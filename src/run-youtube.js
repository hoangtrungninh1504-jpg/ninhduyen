import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { openYoutubeStore, scanYoutube, youtubeApi } from './sources/youtube.js';
import { lockScan } from './store.js';

const KEY_FILE = 'data/youtube-api.txt';
export const readKey = async () => process.env.YOUTUBE_API_KEY?.trim() || (await readFile(KEY_FILE, 'utf8').catch(() => '')).trim();
export const NO_KEY = 'Chưa có mã API YouTube. Xem mục YouTube trong README để lấy mã miễn phí';

/** Thử mã với YouTube (tốn 1 đơn vị) rồi mới lưu. */
export async function saveKey(key) {
  await youtubeApi(key)('i18nRegions', { part: 'snippet' });
  await mkdir('data', { recursive: true });
  await writeFile(KEY_FILE, key, { mode: 0o600 });
}

export async function runYoutube({ log = console.log, ...options }) {
  const key = await readKey();
  if (!key) throw new Error(NO_KEY);
  const unlock = await lockScan('data', 'youtube');
  try {
    const store = await openYoutubeStore();
    await store.prune();
    let r;
    try { r = await scanYoutube({ ...options, api: youtubeApi(key), store, log }); } finally { await store.save(); } // lưu cả khi lỗi để đếm đúng lượt tìm
    if (!r.read) throw new Error(r.stopped ?? r.failed[0]?.error ?? 'không tìm thấy video nào, hãy thử từ khóa khác hoặc khoảng ngày dài hơn');
    const id = r.date.replace(/\D/g, '').slice(0, 17);
    await writeFile(`data/youtube-${id}.json`, JSON.stringify({ id, ...r }));
    store.data.scans.unshift({ id, date: r.date, keywords: r.keywords, region: r.region, days: r.days, videos: r.read });
    await store.save();
    return { id, ...r };
  } finally { await unlock(); }
}

/** Dữ liệu cho màn hình YouTube: lượt quét được chọn (mặc định mới nhất) và danh sách các lượt. */
export async function youtubeState(id) {
  const store = await openYoutubeStore(), { scans } = store.data;
  const pick = id ?? scans[0]?.id;
  return { hasKey: Boolean(await readKey()), searches: store.searches(), scans, result: pick ? JSON.parse(await readFile(`data/youtube-${pick}.json`, 'utf8')) : null };
}
