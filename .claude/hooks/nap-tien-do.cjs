// Nạp tiến độ vào đầu phiên và sau mỗi lần hội thoại được tóm tắt.
const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const goc = process.env.CLAUDE_PROJECT_DIR || process.cwd();
const git = (lenh) => {
  try {
    return execSync(`git ${lenh}`, { cwd: goc, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim();
  } catch {
    return '';
  }
};

const file = path.join(goc, 'TIENDO.md');
const tienDo = fs.existsSync(file) ? fs.readFileSync(file, 'utf8').slice(0, 8000) : 'Chưa có TIENDO.md.';
const chuaCommit = git('status --short').split('\n').slice(0, 20).join('\n');

console.log(`TIẾN ĐỘ DỰ ÁN (đã nạp sẵn, không cần đọc lại TIENDO.md)\n\n${tienDo}\n
Nhánh: ${git('branch --show-current')}
Commit gần nhất:\n${git('log --oneline -5')}
Chưa commit:\n${chuaCommit || 'không có'}`);
