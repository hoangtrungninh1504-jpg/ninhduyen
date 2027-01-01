# Dán nguyên khối này vào đầu mọi canh.py (app không cho import tệp riêng).
NEN = [dict(hinh='tru', co=[.065, .065, .25], khop='dau', vi_tri=[0, 0, .64], mau='#ffffff', mem=True),
       *[dict(hinh='vong', co=[.085, .03, .085], khop='dau', vi_tri=[0, 0, z], xoay=[78, 0, 0], mau='#2f8fff', mem=True) for z in (.57, .64, .71)]]
LUA = [dict(hinh='cau', co=[.12, .12, .20], khop='dau', vi_tri=[0, 0, .87], mau='#ff8a10', sang=1.6, mem=True), dict(hinh='non', co=[.10, .10, .14], khop='dau', vi_tri=[0, 0, .98], mau='#ff8a10', sang=1.6, mem=True),
       dict(hinh='cau', co=[.075, .135, .12], khop='dau', vi_tri=[0, 0, .84], mau='#fff3a0', sang=3., mem=True)]
BANH = {'mau': 'dv_banh_kem', 'ten': 'Bánh Kem', 'ma': 'banh', 'khoi': NEN + LUA, 'gia_tri': {'mat_to': 1.25, 'mieng_to': 1.2, 'cao': 1.35}}
BANH_TAT = {**BANH, 'khoi': NEN}      # sau khi thổi nến
BONG = {'mau': 'dv_bong_bay', 'ten': 'Bóng Bay', 'ma': 'bong', 'gia_tri': {'mau_chinh': '#ffc81e', 'mau_tay_chan': '#ff8a1f'}}
QUA, ECH, ROBOT, CUT = 'dv_qua', 'Ếch Thể Thao', 'rb_ti_tach', 'Chim Cánh Cụt'
