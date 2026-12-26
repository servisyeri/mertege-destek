"""Package only explicit source inputs; never include client profiles or lab disks."""
from pathlib import Path
import subprocess, hashlib, zipfile, json
base=Path(__file__).resolve().parents[1]
c=base/'coexistence'
src=c/'upstream-1.5.5'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=src,text=True).strip()=='c8fcee54fa301850cbe22190e0c2dc38ba4f67bf'
assert (src/'src/common.rs').read_bytes()==subprocess.check_output(['git','show','HEAD:src/common.rs'],cwd=src)
names=subprocess.check_output(['git','ls-files','--recurse-submodules','-z'],cwd=src).decode().split('\0')
items=[(src/name,'source/'+name) for name in names if name]
for name in ['prepare-source.py','package-portable.ps1','BUILD-SOURCE.md','Mertege-Destek-Baglan.html','source-preparation.json','common-appname.patch','application-namespace.patch','portable-prefix.patch']:
 items.append((c/name,'custom/'+name))
for name in ['provision-media/Build-Lab.ps1','provision-media/Provision-Lab.ps1','provision-media/asset-hashes.json','provision-media/flutter-release.json','Capture-Coexistence.ps1','Seed-Lab-Fixture.ps1','capture-profile-fields.py','compare-coexistence.py','package-source.py','source-overlay-manifest.json','Run-Build-When-Ready.ps1','Rebuild-Support-UI.ps1']:
 items.append((base/'vm-lab'/name,'build-lab/'+name))
out=c/'MertegeDestek-kaynak-ADAY.zip'
manifest={}
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
 for file,name in items:
  assert file.is_file(),file
  assert file.resolve().is_relative_to(base.resolve()),file
  data=file.read_bytes()
  archive.writestr(name,data)
  manifest[name]=hashlib.sha256(data).hexdigest()
 archive.writestr('SOURCE-FILES-SHA256.json',json.dumps(manifest,indent=2))
receipt={'path':str(out),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'sourceFileCount':len(items),'sizeBytes':out.stat().st_size,'sourceOnly':True,'compiledExecutableIncluded':False,'customerE2eAccepted':False}
(c/'source-archive-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt))
