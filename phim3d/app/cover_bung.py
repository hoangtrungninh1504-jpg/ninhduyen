"""Đưa một tệp công cụ đã đúng mã băm vào chỗ: python cover_bung.py <tệp> <thư mục đích> <json lấy gì>
lay = '*': gói Python (.whl), bung các thư mục gói vào goi/. lay = {tên trong gói nén: chỗ đặt}. lay = {'': chỗ đặt}: chép nguyên tệp."""
import json, os, shutil, sys, tarfile, zipfile


def main(tep, goc, lay):
    lay = json.loads(lay); ra = []; goc = os.path.abspath(goc)
    def ghi(luong, ten):
        ten = ten.replace('\\', '/'); f = os.path.abspath(os.path.join(goc, *ten.split('/')))
        if os.path.commonpath([goc, f]) != goc: raise SystemExit('Gói có đường dẫn lạ.')
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f+'.dang', 'wb') as g: shutil.copyfileobj(luong, g, 1 << 20)
        os.replace(f+'.dang', f); ra.append(ten)
    if lay == '*':
        with zipfile.ZipFile(tep) as z:
            for i in z.infolist():
                if not i.is_dir():
                    with z.open(i) as f: ghi(f, 'goi/'+i.filename)
    elif '' in lay:
        with open(tep, 'rb') as f: ghi(f, lay[''])
    else:
        with tarfile.open(tep, 'r|*') as t:
            for i in t:
                n = i.name.removeprefix('./')
                if i.isfile() and n in lay: ghi(t.extractfile(i), lay[n])
        if len(ra) != len(lay): raise SystemExit('Gói thiếu tệp.')
    print('@@COVER ' + json.dumps({'tep': ra}), flush=True)


if __name__ == '__main__': main(*sys.argv[1:4])
