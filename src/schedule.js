import { mkdir, readFile, writeFile } from 'node:fs/promises';

const FILE = 'data/lich.json';
export const readSchedule = async () => { try { return JSON.parse(await readFile(FILE, 'utf8')); } catch { return { enabled: false, time: '02:00', minutes: 240 }; } };
export const writeSchedule = async (s) => { await mkdir('data', { recursive: true }); await writeFile(FILE, JSON.stringify(s, null, 2)); };

const two = (n) => String(n).padStart(2, '0');
export const localDay = (d) => `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}`;

/** Đến giờ và hôm nay chưa chạy. App mở muộn hơn giờ hẹn thì chạy bù trong ngày. */
export const isDue = (s, d = new Date()) => Boolean(s.enabled && s.keywords && s.last !== localDay(d) && `${two(d.getHours())}:${two(d.getMinutes())}` >= s.time);
