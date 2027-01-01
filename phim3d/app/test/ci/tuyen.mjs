// Cho p.route(): trang đóng giữa lúc đoạn kiểm còn đọc dở câu trả lời của máy chủ thì thôi, không tính là lỗi. Lỗi khác vẫn báo.
export const khiConMo = (lam) => async (r) => { try { await lam(r); } catch (e) { if (!/has been (disposed|closed)/.test(e.message)) throw e; } };
