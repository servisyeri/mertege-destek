"""Lab-only, hash TOML fields without emitting any credential or option value."""
import argparse,datetime,hashlib,json,pathlib,socket,tomllib
p=argparse.ArgumentParser();p.add_argument('stage',choices=['before','during','after']);args=p.parse_args()
host=socket.gethostname().upper()
assert host in {'MERTEGE-LAB','MERTEGE-OP'},'Disposable lab only'
roots=[pathlib.Path(r'C:\Users\SupportLab\AppData\Roaming\RustDesk'),pathlib.Path(r'C:\Windows\System32\config\systemprofile\AppData\Roaming\RustDesk'),pathlib.Path(r'C:\Windows\SysWOW64\config\systemprofile\AppData\Roaming\RustDesk'),pathlib.Path(r'C:\Windows\ServiceProfiles\LocalService\AppData\Roaming\RustDesk')]
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),default=str).encode()).hexdigest()
records=[]
for root in roots:
 for path in sorted((root/'config').rglob('*.toml')):
  data=path.read_bytes();parsed=tomllib.loads(data.decode('utf-8-sig'))
  records.append({'path':str(path),'sha256':hashlib.sha256(data).hexdigest(),'fields':{k:digest(v) for k,v in parsed.items()},'optionFields':{k:digest(v) for k,v in parsed.get('options',{}).items()}})
receipt={'hostName':host,'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'stage':args.stage,'valuesIncluded':False,'files':records}
out=pathlib.Path(r'C:\MertegeLab')/f'profile-fields-{args.stage}.json'
out.write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print(json.dumps({'receipt':str(out),'files':len(records),'valuesIncluded':False}))
