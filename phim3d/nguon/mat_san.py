"""Vật nào trong bối cảnh là mặt đất để người đứng và đồ vật đặt lên. may_quay.py (người) và do_vat.py (đồ vật) dùng chung danh sách này.
Thêm lưới mặt đất, cầu, rào mới vào bối cảnh thì ghi tên ở đây. Tên so theo phần đầu, vì Blender tự thêm đuôi .001."""
DAT = ('DiaHinh', 'MatDuong', 'VeDuong', 'Nuoc', 'PHO_Dat', 'PHO_VachKe', 'PHO_QuangTruong', 'PHO_Doi', 'TT_BoBien', 'TT_CatUot', 'TT_Dao', 'TT_NuocSong')
CAU = ('CauGo', 'PHO_Cau')      # một lưới gồm cả mặt cầu, tay vịn, vòm: chỉ lớp sát mặt đường mới là chỗ đứng
NOI = ('TT_Bien',)      # mặt biển: đồ vật nổi, người thì lội trên đáy cát
RAO = ('HangRao', 'CocTieu')      # dựng đứng dọc đường, không phải mặt đất
BAC = .32      # mặt cầu, gờ vỉa hè cao hơn mặt đường tối đa chừng này; thanh ngang thấp nhất của tay vịn ở 0,55 m


def mat_cau(cay, x, y, z):
    """Chỗ đứng trên cầu tại (x, y), quanh mức z của mặt đường; None là ngoài mặt cầu. cay: BVH của lưới cầu theo toạ độ thế giới."""
    tot = None
    for a, b in ((0, 0), (.08, 0), (-.08, 0), (0, .08), (0, -.08)):      # ván cầu gỗ hở khe vài phân: trúng khe thì lấy tấm kề bên
        t = z + BAC
        for _ in range(4):
            p, n, *_ = cay.ray_cast((x + a, y + b, t), (0, 0, -1), BAC + .6)
            if p is None or p.z < z - .6: break
            if abs(n.z) > .5 and p.z > z - .3:
                if a == b == 0 and p.z > z - .1: return p.z
                tot = p.z if tot is None else max(tot, p.z); break
            t = p.z - .003
    return tot
