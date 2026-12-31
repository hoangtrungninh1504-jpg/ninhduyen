// Claude giả cho mục Cover: xem ảnh thì trả bản phân tích, viết thì trả bản dựng. Từ khóa trong yêu cầu đổi cách trả lời.
import { appendFileSync, existsSync } from 'node:fs';
const ts = process.argv.slice(2), ra = (x) => process.stdout.write(`${JSON.stringify(x)}\n`), xong = (o) => ra({ type: 'result', subtype: 'success', is_error: false, result: typeof o === 'string' ? o : `Đây:\n\`\`\`json\n${JSON.stringify(o)}\n\`\`\`` });
if (ts.includes('--help')) { console.log('  --allowedTools, --allowed-tools <tools...>\n  --output-format <format>\n  --permission-mode <mode> "dontAsk"\n  --restricted  x\n  --strict-mcp-config\n  --tools <tools...>\n  --model <model>\n'); process.exit(0); }
let p = ''; for await (const c of process.stdin) p += c;
appendFileSync(process.env.NTV_GOI, `${JSON.stringify({ ts, p, cwd: process.cwd(), anh: existsSync('anh/tam_01.jpg') })}\n`);
const n = Number(/đủ (\d+) cú|đúng (\d+) cú/.exec(p)?.slice(1).find(Boolean) ?? 0), k = Number(/loi_ai có đúng (\d+)/.exec(p)?.[1] ?? 0);
const dau = Number(/\n(\d+) \| [\d.]+-[\d.]+ \| (?:hòa|cắt|mờ|tối|dau|đầu|máy|\p{L})/iu.exec(p)?.[1] ?? 1);
if (p.includes('CHAM')) await new Promise((r) => setTimeout(r, 1500));
if (p.includes('RAC')) xong('xin chào');
else if (p.includes('tóm tắt từng phần liền nhau')) xong({ tom_tat: 'Cả video: đuổi nhau giành bánh nhiều hiệp.', the_loai: 'hài', khong_khi: 'vui', kich_ban: [{ tu: 0, den: 80, y: 'đuổi' }], cach_dung: 'nhanh' });
else if (k || p.includes('loi_ai có')) xong({ tom_tat: 'Hai bạn <b>đuổi</b> nhau giành bánh.', the_loai: 'hài', khong_khi: 'vui', kich_ban: [{ tu: 0, den: 2, y: 'mở' }], cach_dung: 'cắt nhanh', vai: [{ ma: 'a', ten: 'Người đuổi', ta: 'nóng nảy', goi_y: 'ho' }, { ma: 'b', ten: 'Kẻ chạy', ta: '', goi_y: 'ho' }], noi: [{ ma: 'x', ten: 'Phố', goi_y: 'khong_co' }, { ma: 'y', ten: 'Rừng', goi_y: 'rung', ly_do: 'có cây' }], cu: Array.from({ length: n }, (_, i) => ({ so: dau + i, co: i ? 'can' : 'toan', huong: 'trai', may: 'x', ke: `việc ${i + 1}`, vai: [i % 2 ? 'b' : 'a'], noi: i < 2 ? 'x' : 'y', chu: i === 1 ? 'TRẢ BÁNH ĐÂY NHÉ' : '' })), loi_ai: Array.from({ length: k }, (_, i) => (i % 2 ? 'b' : 'a')) });
else {
  const lanHai = p.includes('viết lại hẳn'), chep = p.includes('CHEP') && !(lanHai && !p.includes('CHEP MAI'));
  xong({ ten: 'Giành bánh', tom_tat: p.includes('CHEP MAI') ? 'Hổ hét Đứng lại, trả bánh cho ta rồi khóc.' : 'Chuyện mới.', cu: Array.from({ length: n || 3 }, (_, i) => ({ so: i + 1, tu: i * 3, den: i * 3 + 3, co: i ? 'can' : 'toan', kieu: i ? 'day_vao' : 'hai_nguoi', nv: ['ho', 'soi'], noi: i < 2 ? 'pho' : 'rung', huong: 'trai', ke: 'Hổ cười', chu: i === 1 ? (p.includes('CHEP MAI') ? 'Trả bánh đây nhé' : 'HAHA') : '' })), loi: [{ tu: .5, den: 2, ai: 'ho', chu: chep ? 'Này! Đứng lại, trả bánh cho ta! Nhanh lên nào cậu bé kia ơi.' : 'Chờ tớ với nào bạn ơi!' }, { tu: 3, den: 4, ai: 'soi', chu: 'Ơ!' }], am: 'vui' });
}
