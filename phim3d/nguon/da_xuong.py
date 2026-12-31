"""Da biến dạng theo xương cho máy vẽ nhanh: mỗi đỉnh mang tối đa 4 xương, mỗi khung chỉ gửi ma trận xương.

Lưới xuất ở dáng dựng hình (cùng khoá hình nét mặt), card đồ họa tự uốn theo xương; Blender uốn bằng Armature với đúng phép tính đó.
Một nhân vật chừng 60 xương tốn 3 KB mỗi khung. Lưu cả lưới từng khung thì tốn chừng 1 MB mỗi khung."""
import numpy as np


def xuong_cua(o): return next((m.object for m in o.modifiers if m.type == 'ARMATURE' and m.object), None) if o.type == 'MESH' else None


def tat_uon(vat, tat=True):
    """Máy vẽ nhanh tự uốn da nên Blender khỏi tính lại lưới ở từng khung."""
    for o in vat:
        for m in o.modifiers:
            if m.type == 'ARMATURE': m.show_viewport = not tat


class Do:
    """Đo ma trận xương của các vật thể có Armature trong suốt phim."""
    def __init__(s, dong, K):
        s.vat = {o.name: xuong_cua(o) for o in dong if xuong_cua(o)}; s.ox = {a.name: a for a in s.vat.values()}; s.K = K; s.M, s.dao = {}, {}; s.trong, s.bk = {}, {}
        for n, a in s.ox.items():
            G = np.array([b.matrix_local for b in (a.data.bones[p.name] for p in a.pose.bones)], float); s.dao[n] = np.linalg.inv(G); s.M[n] = np.empty((K, len(G), 3, 4), 'f4')
        tat_uon([o for o in dong if o.name in s.vat])

    def khung(s, f):
        for n, a in s.ox.items():
            P = np.empty(len(s.dao[n])*16, 'f'); a.pose.bones.foreach_get('matrix', P); s.M[n][f] = (np.swapaxes(P.reshape(-1, 4, 4), 1, 2).astype(float) @ s.dao[n])[:, :3]

    def luoi(s, o, L):
        """Thêm trọng số xương cho lưới đã gộp đỉnh. Bán kính cầu bao tính từ mọi dáng trong phim để không bị cắt mất tay chân."""
        a = s.vat[o.name]; so = {b.name: i for i, b in enumerate(a.pose.bones)}; nh = [so.get(g.name, 0) for g in o.vertex_groups]; n = len(o.data.vertices); I, W = np.zeros((n, 4), int), np.zeros((n, 4))
        for v in o.data.vertices:
            for k, g in enumerate(sorted(v.groups, key=lambda g: -g.weight)[:4]): I[v.index, k], W[v.index, k] = nh[g.group], g.weight
        W /= np.maximum(W.sum(1, keepdims=True), 1e-9); Q = np.floor(W*255+.5).astype(int); Q[:, 0] += 255-Q.sum(1); c = (L.P.min(0)+L.P.max(0))/2; t = np.linspace(0, len(L.P)-1, min(len(L.P), 500)).astype(int); g = L.goc[t]; bk = 0.; M = s.M[a.name]
        for i in range(0, s.K, 16): m = M[i:i+16][:, I[g]]; m = (m*W[g][None, :, :, None, None]).sum(2); p = np.einsum('fnij,nj->fni', m[..., :3], L.P[t])+m[..., 3]; bk = max(bk, float(np.linalg.norm(p-c, axis=2).max()))
        L.X = I[L.goc].astype('u1'), Q[L.goc].astype('u1'), bk*1.04+.03+max([float(abs(k[0]).max()) for k in L.K.values()] or [0]); return L

    def ghi(s, o, g):
        if o.name not in s.vat: return {}
        n = s.vat[o.name].name
        if n not in s.trong: s.trong[n] = dict(so=s.M[n].shape[1], ma_tran=g.ghi(s.M[n]))
        return {'xuong': s.trong[n]}


def gan_nhat(L, X):
    """Lưới thưa lấy trọng số của đỉnh gần nhất trên lưới đủ."""
    from scipy.spatial import cKDTree
    i = cKDTree(L.P).query(X.P)[1]; return L.X[0][i], L.X[1][i], L.X[2]
