"""Catalog images from user-supplied ZIPs for art review, without executing archive content."""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
from zipfile import ZipFile, BadZipFile
from PIL import Image

ROOT=Path(__file__).resolve().parent/'referencias'
FORMATS={'PNG':'png','JPEG':'jpg','WEBP':'webp','GIF':'gif'}
LIMIT=32*1024**2

def catalog(source,root=ROOT):
    source=Path(source)
    root=Path(root)
    index=root/'catalogo.json'
    records=json.loads(index.read_text('utf-8')) if index.exists() else {}
    before=len(records)
    ignored=[]
    count=0
    with ZipFile(source) as archive:
        files=archive.infolist()
        if len(files)>50000 or sum(f.file_size for f in files)>2*1024**3:
            raise ValueError('Arquivo excede o limite de 50 mil itens ou 2 GiB descompactados')
        root.mkdir(parents=True,exist_ok=True)
        for f in files:
            name=PurePosixPath(f.filename.replace(chr(92),'/'))
            if f.is_dir() or '__MACOSX' in name.parts or name.name.startswith('._'):continue
            if f.file_size>LIMIT or f.flag_bits&1 or name.is_absolute() or '..' in name.parts:
                ignored.append(str(name))
                continue
            try:
                with archive.open(f) as stream:
                    data=stream.read(LIMIT+1)
                if len(data)>LIMIT:raise ValueError
                digest=hashlib.sha256(data).hexdigest()
                if digest not in records:
                    with Image.open(BytesIO(data),formats=list(FORMATS)) as img:
                        if img.width*img.height>24000000:raise ValueError
                        img.load()
                        filename=digest+'.'+FORMATS[img.format]
                        dimensions=img.size
                    (root/filename).write_bytes(data)
                    records[digest]=dict(arquivo=filename,tamanho=dimensions,origens=[])
                match=re.match(r'^(?:#|dex[-_ ]?)?([0-9]{1,4})(?=$|[^0-9])',name.stem,re.I)
                origin=dict(pacote=source.name,caminho=str(name),numero_sugerido=int(match[1]) if match else None)
                if origin not in records[digest]['origens']:records[digest]['origens'].append(origin)
                count+=1
            except (ValueError,OSError,BadZipFile,Image.DecompressionBombError,NotImplementedError,EOFError,SyntaxError):
                ignored.append(str(name))
    tmp=index.with_suffix('.tmp')
    tmp.write_text(json.dumps(records,ensure_ascii=False,indent=1),'utf-8')
    tmp.replace(index)
    return dict(imagens=count,novas=len(records)-before,total=len(records),ignoradas=ignored)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('pacote',type=Path,nargs='+')
    for source in parser.parse_args().pacote:
        print(source.name,catalog(source))
