from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED
import _bootstrap  # noqa: F401
from import_refs import *

with TemporaryDirectory(dir='.') as temp:
    base=Path(temp)
    src=base/'fotos.zip'
    root=base/'catalogo'
    with ZipFile(src,'w',compression=ZIP_DEFLATED) as z:
        for i in range(1,1026):
            buf=BytesIO()
            Image.new('RGB',(4,4),(i%256,i//256,63)).save(buf,'PNG')
            z.writestr(f'pasta/{i:04d}.png',buf.getvalue())
        z.writestr('foto sem nome.png',buf.getvalue())
        z.writestr('../fora.png',buf.getvalue())
        z.writestr('corrompida.jpg',b'bad')
    result=catalog(src,root)
    assert result['novas']==1025 and result['imagens']==1026
    assert len(result['ignoradas'])==2 and not (base/'fora.png').exists()
    assert catalog(src,root)['novas']==0
    entries=json.loads((root/'catalogo.json').read_text())
    assert sum(len(r['origens']) for r in entries.values())==1026
    assert {7,8,9}<={r['origens'][0]['numero_sugerido'] for r in entries.values()}
print('Importação verificada com 1025 imagens distintas de teste')
