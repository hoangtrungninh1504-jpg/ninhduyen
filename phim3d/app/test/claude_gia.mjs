// Claude giả: đọc prompt từ stdin, phát stream-json giống bản thật, viết canh.py theo từ khóa trong prompt.
import { appendFileSync, existsSync, readdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
const ts = process.argv.slice(2), ra = (x) => process.stdout.write(`${JSON.stringify(x)}\n`);
if (ts.includes('--version')) { console.log('2.1.358 (Claude Code)'); process.exit(0); }
if (ts.includes('--help')) { console.log('  --allowedTools, --allowed-tools <tools...>\n  --output-format <format>\n  --permission-mode <mode> "dontAsk"\n  --restricted  x\n  --strict-mcp-config\n  --tools <tools...>\n  --model <model>\n'); process.exit(0); }
if (ts[0] === 'auth') { console.log('{"loggedIn": true}'); process.exit(0); }
let p = ''; for await (const c of process.stdin) p += c;
if (p.includes('người gắn xương')) { // tạo từ tệp 3D, giữ nguyên hình
  if (process.env.NTV_GOI_NAN) appendFileSync(process.env.NTV_GOI_NAN, `${JSON.stringify({ ts, p, anh: readdirSync('anh').sort() })}\n`);
  ra({ type: 'result', subtype: 'success', is_error: false, result: JSON.stringify({ ten: 'Hộp Gỗ', tinh: 'lì', gia_tri: { cao: 1.4, dang: 'hai_chan' }, tep: { xoay: 0, xuong: { hong: [0, .45], nguc: [0, .65], co: [0, .78], dau: [0, .8], vai: [.14, 0, .7], khuyu: [.24, 0, .6], co_tay: [.34, 0, .5], ngon_tay: [.4, 0, .44], hang: [.08, 0, .42], goi: [.08, 0, .22], co_chan: [.08, 0, .05], mui_chan: [.08, -.05, .01] }, mieng: { z: .86, rong: .04 } } }) }); process.exit(0);
}
if (p.includes('CÁCH NẶN')) { // tạo theo ảnh mẫu: NAN_RAC trả lời hỏng một lần, NAN_HU hỏng mãi
  if (process.env.NTV_GOI_NAN) appendFileSync(process.env.NTV_GOI_NAN, `${JSON.stringify({ ts, p, anh: existsSync('anh') ? readdirSync('anh').sort() : [] })}\n`);
  const sua = p.includes('ĐÂY LÀ LẦN SỬA'), rac = p.includes('NAN_HU') || (p.includes('NAN_RAC') && !p.includes('Lần trước câu trả lời')), nan = { xuong: { hong: .3, co: .6 }, than: [{ hinh: 'cau', tam: [0, 0, .45], co: [.2, .2, .2] }, { hinh: 'cau', tam: [0, 0, .8], co: [.2, .2, .2], mau: sua ? '#00ff00' : '#ff0000' }, { hinh: 'la', ma: 1 }] };
  ra({ type: 'result', subtype: 'success', is_error: false, result: rac ? 'xin chào' : JSON.stringify({ ten: 'Cục <b>Đất</b>', tinh: 'lì', ...(p.split('<mo_ta>')[1].includes('NAN_XE') ? { nan_xe: { than: [{ hinh: 'cau', tam: [0, 0, .4], co: [.2, .4, .1] }] } } : {}), phong_cach: { ten: 'Đất nung', ta: 'nhám, màu gạch' }, gia_tri: { cao: 99, nham: .9, la: 1 }, nan, khoi: [{ hinh: 'non', co: [.1, .1, .2], diem: [0, 0, 1], khop: 'dau' }, { hinh: 'non', co: [.1, .1, .2], diem: [0, 0, 1], khop: '__proto__' }], loi_nhan: '' }) }); process.exit(0);
}
if (p.includes('<mo_ta>')) {
  const mo = p.split('<mo_ta>')[1];
  if (p.includes('NGƯỜI DÙNG TẢ ÂM THANH') && !/LOI|RAC/.test(mo)) {
    ra({ type: 'result', subtype: 'success', is_error: false, result: mo.includes('GHEP') ? '{"loai":"tu_do","ten":"Đĩa bay","ngan":"moi_truong","gia_tri":{"dai":1.5,"lop":[{"kieu":"sin","f":440,"to":0.5,"la":{"a":{"b":{"c":{"d":1}}}}}]}}' : 'Đây: {"loai":"tieng_dong","ten":"Còi <b>tàu</b>","ngan":"tieng_dong","gia_tri":{"la_lam":1},"loi_nhan":"Chưa có tiếng hát."}' }); process.exit(0);
  }
  ra({ type: 'result', subtype: 'success', is_error: mo.includes('LOI'), result: mo.includes('LOI') ? 'Not logged in · Please run /login' : mo.includes('RAC') ? 'xin chào' : 'Đây: {"loai":"thu","ten":"Gấu <b>Mật</b>","tinh":"ham ăn","gia_tri":{"la_lam":1},"loi_nhan":"Chưa có cánh."}' }); process.exit(0);
}
if (/<(sua_)?dan_y>/.test(p)) { // phim dài: dàn ý cả phim, hoặc danh sách chương phải sửa. RAC: trả lời hỏng một lần
  appendFileSync(path.join(process.env.NTV_DU_AN, 'goi.jsonl'), `${JSON.stringify({ ts, p, cwd: process.cwd() })}\n`);
  const L = Number(/lần này: (\d+) giây/.exec(p)?.[1]), n = Math.ceil(L / 20), mach = /là phần 1 trên (\d+)/.exec(p);
  const kq = p.includes('CHUA_DANG_NHAP') ? 'Not logged in · Please run /login' : p.includes('RAC') && !p.includes('<lan_truoc>') ? 'xin chào' : p.includes('<sua_dan_y>') ? JSON.stringify(p.includes('THEM') ? { sua: [], them: [{ sau: 1, ten: 'Chen', dai: 10, noi: 'pho', nhan_vat: ['ho'], viec: 'Hổ sang phố', vao: 'sao', nhac: '' }] } : { sua: [{ so: 2, yeu_cau: 'gầm to hơn' }] })
    : JSON.stringify({ ...(mach ? { mach: Array.from({ length: +mach[1] }, (_, i) => `mạch ${i + 1}`) } : {}), chuong: Array.from({ length: n }, (_, i) => ({ ten: `C${i + 1}`, dai: 20, noi: i % 2 ? 'pho' : 'rung', nhan_vat: ['ho'], viec: `Việc ${i + 1}${p.includes('HONG_HAI') && i === 1 ? ' CANH_LOI_MAI' : ''}${i === 1 && /HAI_(LAU|HET)/.test(p) ? ` CHUONG_${/HAI_(LAU|HET)/.exec(p)[1]}` : ''}`, ket: 'Hổ cười', vao: i % 2 ? 'den' : 'cat', nhac: 'nhac_vui' })) });
  ra({ type: 'result', subtype: 'success', is_error: p.includes('CHUA_DANG_NHAP'), result: `Đây: ${kq}` }); process.exit(0);
}
if (/<(bang_vai|soi_phim)>/.test(p)) { // phim dài viết nhiều chương cùng lúc: bảng chung trước khi viết, lượt soi sau khi viết xong. NTV_GIA_SOI: câu xin sửa chương 2
  appendFileSync(path.join(process.env.NTV_DU_AN, 'goi.jsonl'), `${JSON.stringify({ ts, p, cwd: process.cwd() })}\n`);
  const thieu = /cho các chương ([\d, ]+)/.exec(p)?.[1].split(',').map(Number) ?? [], kq = p.includes('<bang_vai>') ? { vai: [...p.split('</bang_vai>')[0].matchAll(/^- "([^"]+)"/gm)].map((m) => ({ ma: m[1], mau: '', doi: {}, xung: 'xưng tớ, gọi cậu', net: 'vui tính' })), chung: ['trời nắng'], ket: thieu.map((so) => ({ so, ket: 'Hổ đứng cười' })) } : { sua: process.env.NTV_GIA_SOI ? [{ so: 2, yeu_cau: process.env.NTV_GIA_SOI }] : [] };
  ra({ type: 'result', subtype: 'success', is_error: false, result: JSON.stringify(kq) }); process.exit(0);
}
const viec = /Mã việc: (\S+)/.exec(p)[1], phien = ts.includes('--resume') ? ts[ts.indexOf('--resume') + 1] : '11111111-2222-4333-8444-555555555555';
appendFileSync(path.join(process.env.NTV_DU_AN, 'goi.jsonl'), `${JSON.stringify({ ts, p, cwd: process.cwd() })}\n`);
if (p.includes('MAT_PHIEN') && ts.includes('--resume')) { ra({ type: 'result', subtype: 'error_during_execution', is_error: true, errors: ['No conversation found with session ID: x'] }); process.exit(1); }
const mo = ts.includes('--model') ? ts[ts.indexOf('--model') + 1] : null;
ra({ type: 'system', subtype: 'init', session_id: phien, model: mo ? mo : 'claude-sonnet-9' });
if (p.includes('KHONG_CO_MODEL') && mo) { ra({ type: 'result', subtype: 'success', is_error: true, result: 'There is an issue with the selected model. It may not exist or you may not have access to it.', session_id: phien }); process.exit(1); }
if (p.includes('CHUA_DANG_NHAP')) { ra({ type: 'result', subtype: 'success', is_error: true, result: 'Not logged in · Please run /login', session_id: phien }); process.exit(1); }
const rieng = p.split('<cau_chuyen>').at(-1); // chỉ phần việc của chương này
if (rieng.includes('CHUONG_HET')) { ra({ type: 'result', subtype: 'success', is_error: true, result: "You've hit your usage limit", session_id: phien }); process.exit(1); }
if (p.includes('LAM_LAU') || rieng.includes('CHUONG_LAU')) { ra({ type: 'assistant', message: { content: [{ type: 'tool_use', name: 'Bash', input: { command: 'node app/xem_thu.mjs x 1' } }] } }); await new Promise((r) => setTimeout(r, 60000)); }
if (process.env.NTV_GIA_VIET_MS) { const ghi = (x) => appendFileSync(path.join(process.env.NTV_DU_AN, 'song.jsonl'), `${JSON.stringify({ viec, pid: process.pid, luc: Date.now(), ...x })}\n`); ghi({ mo: 1 }); await new Promise((r) => setTimeout(r, +process.env.NTV_GIA_VIET_MS)); ghi({ mo: 0 }); } // đo mấy chương viết cùng lúc
ra({ type: 'assistant', message: { content: [{ type: 'tool_use', name: 'Write', input: { file_path: `du_an/${viec}/canh.py` } }] } });
if (!p.includes('KHONG_VIET')) writeFileSync(path.join(process.env.NTV_DU_AN, viec.replace(/^(.{20})c(\d{4})$/, '$1/chuong_$2'), 'canh.py'), p.includes('<yeu_cau_sua>') ? '# bản sửa\n' : p.split('<cau_chuyen>').at(-1).includes('CANH_LOI_MAI') ? '# LOI\n# ' + (p.includes('<loi>') ? 2 : 1) : p.includes('CANH_LOI') && !p.includes('<loi>') ? '# LOI\n' : p.includes('CHAM') ? '# CHAM\n' : p.includes('MAU_TET') ? "# Phim('mau_pho_tet')\n" : '# cảnh\n');
ra({ type: 'result', subtype: 'success', is_error: false, result: `Hổ chạy qua rừng.${p.includes('CO_THAY') && !p.includes('<yeu_cau_sua>') ? '\n\n**THAY: thú mỏ vịt => vịt vàng**\n- THAY: khinh khí cầu => bỏ' : ''}`, session_id: phien });
