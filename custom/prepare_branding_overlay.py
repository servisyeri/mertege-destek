"""R6 branding on the exact R4 baseline plus R5 metadata; no auth/service changes."""
import argparse,hashlib,json,tempfile
from pathlib import Path
from prepare_metadata_overlay import prepare
VERSION='1.5.5.75'
def sha(data): return hashlib.sha256(data).hexdigest()
def build(source,output):
    client=Path(__file__).resolve().parents[1]
    baseline=json.loads((client/'SOURCE-FILES-SHA256.json').read_text())
    with tempfile.TemporaryDirectory() as temp:
        stage=Path(temp)/'r5';m=prepare(source,stage)
        files={x['path']:(stage/x['path']).read_bytes().replace(b'1.5.5.74',b'1.5.5.75').replace(b'1,5,5,74',b'1,5,5,75').replace(b'| 74)',b'| 75)') for x in m['files']}
    home='flutter/lib/desktop/pages/desktop_home_page.dart'
    data=(source/home).read_bytes()
    if sha(data)!=baseline['source/'+home]:raise ValueError('Home baseline drift')
    text=data.decode();start=text.index("      return Padding(\n",text.index("  buildRightPane(BuildContext context) {"));end=text.index("\n    }\n    return Container(",start)
    ui="""      return Container(
        color: const Color(0xFFF3EAD7),
        padding: const EdgeInsets.all(24),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            ClipRRect(borderRadius: BorderRadius.circular(16),
              child: Image.asset('assets/mertege_support.png', width: 64, height: 64)),
            const SizedBox(width: 16),
            const Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text('Mertege Destek', style: TextStyle(fontSize: 26, fontWeight: FontWeight.w700, color: Color(0xFF244A40))),
              SizedBox(height: 4),
              Text('Birlikte çözelim.', style: TextStyle(fontSize: 16, color: Color(0xFF244A40))),
            ])),
          ]),
          const SizedBox(height: 20),
          const Text('GEÇİCİ DESTEK', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700, letterSpacing: 1.4, color: Color(0xFFAD6248))),
          const SizedBox(height: 12),
          const Expanded(child: SingleChildScrollView(child: Text(
            '1. Soldaki ID numarasını görüştüğünüz destek yetkilisine iletin.\\n\\n'
            '2. Gelen istekte kişiyi kontrol edip Onayla / Accept seçeneğini kullanın.\\n\\n'
            'Yönetici işlemleri için Kabul et ve yükselt / Accept and Elevate seçeneği veya oturum içinde yükseltme gerekebilir. Windows ayrıca yerel UAC onayı ya da yönetici bilgisi isteyebilir.\\n\\n'
            'İşiniz bitince bu pencereyi X ile kapatın; geçici destek bağlantısı sonlanır.\\n\\n'
            'Katılımsız erişim ayrı kurulum ve kalıcı parola gerektirir. Bu geçici paket kalıcı erişim kurmaz.',
            style: TextStyle(fontSize: 15, height: 1.45, color: Color(0xFF244A40)),
          ))),
          const SizedBox(height: 12),
          OnlineStatusWidget(),
          const SizedBox(height: 8),
          const Text('RustDesk tabanlı • Markatim', style: TextStyle(fontSize: 11, color: Color(0xFF244A40))),
        ]),
      );"""
    text=text[:start]+ui+text[end:]
    text=text.replace('translate("Your Desktop"),', "bind.mainGetAppNameSync() == 'MertegeDestek' ? 'Destek ID’niz' : translate(\"Your Desktop\"),")
    text=text.replace('translate("desk_tip"),', "bind.mainGetAppNameSync() == 'MertegeDestek' ? 'Bu ID’yi destek yetkilisine iletin. Bağlantı yalnız onayınızla açılır.' : translate(\"desk_tip\"),")
    files[home]=text.encode()
    common='flutter/lib/common.dart'
    body=(source/common).read_bytes()
    if sha(body)!=baseline['source/'+common]:raise ValueError('Common baseline drift')
    old="return Image.asset('assets/icon.png',"
    new="return Image.asset(isWindows && bind.mainGetAppNameSync() == 'MertegeDestek' ? 'assets/mertege_support.png' : 'assets/icon.png',"
    if body.decode().count(old)!=1:raise ValueError('Unexpected common icon loader')
    files[common]=body.decode().replace(old,new).encode()
    assets={'res/icon.ico':'mertege-destek.ico','flutter/windows/runner/resources/app_icon.ico':'mertege-destek.ico','res/icon.png':'mertege-destek-256.png','flutter/assets/mertege_support.png':'mertege-destek-256.png'}
    for dest,name in assets.items():files[dest]=(client/'branding'/name).read_bytes()
    records=[]
    for name,data in files.items():
        path=source/name;expected=baseline.get('source/'+name)
        if expected is None:
            if path.exists():raise ValueError('Unexpected preexisting added member')
        elif sha(path.read_bytes())!=expected:raise ValueError('Source drift: '+name)
        records.append({'path':name,'beforeSha256':expected,'sha256':sha(data)})
    output.mkdir(parents=True,exist_ok=False)
    for name,data in files.items():
        p=output/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    receipt={'revision':6,'productVersion':VERSION,'files':records,'authPolicyChanged':False,'servicePolicyChanged':False,'built':False,'signed':False,'customerAccepted':False}
    (output/'branding-overlay.json').write_text(json.dumps(receipt,indent=2)+'\n');return receipt
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(build(a.source,a.output),indent=2))
