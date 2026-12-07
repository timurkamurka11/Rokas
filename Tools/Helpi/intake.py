#!/usr/bin/env python3
"""Read-only inventory of received files. Never opens project files or extracts ZIPs."""
import argparse, hashlib, json, os, stat, zipfile
from pathlib import Path, PurePosixPath
MAX_ZIP = 3*1024**3
EXT = {'.fbx','.glb','.gltf','.obj','.mtl','.blend','.png','.jpg','.jpeg','.webp','.tif','.tiff','.exr','.wav','.mp3','.ogg','.zip'}
def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()
def archive(p):
    with zipfile.ZipFile(p) as z:
        seen=set(); total=0
        for f in z.infolist():
            n=PurePosixPath(f.filename)
            key=n.as_posix().casefold()
            if (n.is_absolute() or '..' in n.parts or any(':' in a for a in n.parts)
                    or '\\' in f.filename or key in seen or f.flag_bits & 1
                    or stat.S_ISLNK(f.external_attr >> 16)):
                raise ValueError(f'небезопасный путь, дубликат или шифрование: {f.filename}')
            if not f.is_dir() and n.suffix.lower() not in EXT- {'.zip'}:
                raise ValueError(f'неподдерживаемый тип внутри ZIP: {f.filename}')
            seen.add(key); total+=f.file_size
            if len(seen)>10000 or total>MAX_ZIP or f.file_size>MAX_ZIP:
                raise ValueError('превышен лимит распакованного объёма или числа элементов')
        return dict(members=len(seen),uncompressed_bytes=total)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('incoming',type=Path); ap.add_argument('report',type=Path)
    p=ap.parse_args(); root=p.incoming.resolve(strict=True); out=p.report.resolve()
    if not root.is_dir() or out.is_relative_to(root): ap.error('отчёт должен быть вне incoming')
    rows=[]
    for parent,dirs,names in os.walk(root,followlinks=False):
        for d in list(dirs):
            if (Path(parent)/d).is_symlink():
                dirs.remove(d); rows.append(dict(path=str((Path(parent)/d).relative_to(root)),status='FLAG',reason='symlink'))
        for name in sorted(names):
            f=Path(parent)/name; s=f.lstat(); suffix=f.suffix.lower()
            row=dict(path=f.relative_to(root).as_posix(),license='UNVERIFIED')
            if not stat.S_ISREG(s.st_mode):
                row.update(status='FLAG',reason='not a regular file')
            else:
                row.update(bytes=s.st_size,sha256=sha(f),status='INVENTORIED')
                if suffix=='.zip':
                    try: row['archive']=archive(f)
                    except (ValueError,zipfile.BadZipFile) as e: row.update(status='FLAG',reason=str(e))
                elif suffix not in EXT: row.update(status='FLAG',reason='extension not allowed')
                else:
                    with f.open('rb') as h: head=h.read(12)
                    signatures={'.png':b'\x89PNG\r\n\x1a\n','.jpeg':b'\xff\xd8','.jpg':b'\xff\xd8','.glb':b'glTF'}
                    if suffix in signatures and not head.startswith(signatures[suffix]): row.update(status='FLAG',reason='magic mismatch')
            rows.append(row)
    data=dict(status='FLAG' if any(r['status']=='FLAG' for r in rows) else ('PASS' if rows else 'NO_INPUT'),files=sorted(rows,key=lambda a:a['path']))
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',encoding='utf-8') as fp: json.dump(data,fp,ensure_ascii=False,indent=2,sort_keys=True)
    print(data['status'],len(rows))
    return int(data['status']=='FLAG')
if __name__=='__main__': raise SystemExit(main())
