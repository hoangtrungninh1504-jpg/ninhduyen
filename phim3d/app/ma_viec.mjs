// Mã việc và thư mục của nó. Một chương của phim dài có mã riêng <mã phim>c0001, nằm trong thư mục chuong_0001 của phim.
export const CHUONG = /^(20\d{12}[0-9a-f]{6})c(\d{4})$/;
/** Thư mục của một mã việc, tính từ du_an, luôn dùng dấu /. */
export const duongViec = (ma) => { const m = CHUONG.exec(ma); return m ? `${m[1]}/chuong_${m[2]}` : ma; };
