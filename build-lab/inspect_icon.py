"""Read PE icon data as resources, without executing the program."""
import ctypes,hashlib,json,os,socket,struct,sys
from ctypes import wintypes
from pathlib import Path
def digest(b):return hashlib.sha256(b).hexdigest()
def inspect(path,ico):
 if os.name!='nt' or socket.gethostname().upper()!='MERTEGE-LAB':raise RuntimeError('Owned lab only')
 path=Path(path).resolve(strict=True);ico=Path(ico).resolve(strict=True)
 if not all(p.is_relative_to(Path(r'C:\MertegeLab')) for p in (path,ico)):raise ValueError('Outside build tree')
 data=ico.read_bytes();reserved,kind,count=struct.unpack_from('<HHH',data)
 if (reserved,kind)!=(0,1):raise ValueError('Not ICO')
 expected=[]
 for i in range(count):
  w,h,c,r,planes,bits,size,offset=struct.unpack_from('<BBBBHHII',data,6+i*16)
  expected.append(digest(data[offset:offset+size]))
 k=ctypes.WinDLL('kernel32',use_last_error=True)
 k.LoadLibraryExW.argtypes=[wintypes.LPCWSTR,ctypes.c_void_p,wintypes.DWORD];k.LoadLibraryExW.restype=ctypes.c_void_p
 k.FindResourceW.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p];k.FindResourceW.restype=ctypes.c_void_p
 k.SizeofResource.argtypes=[ctypes.c_void_p,ctypes.c_void_p];k.SizeofResource.restype=wintypes.DWORD
 k.LoadResource.argtypes=[ctypes.c_void_p,ctypes.c_void_p];k.LoadResource.restype=ctypes.c_void_p
 k.LockResource.argtypes=[ctypes.c_void_p];k.LockResource.restype=ctypes.c_void_p
 k.FreeLibrary.argtypes=[ctypes.c_void_p]
 hmod=k.LoadLibraryExW(str(path),None,0x22)
 if not hmod:raise ctypes.WinError(ctypes.get_last_error())
 def resource(name,kind):
  res=k.FindResourceW(hmod,ctypes.c_void_p(name),ctypes.c_void_p(kind))
  if not res:raise ctypes.WinError(ctypes.get_last_error())
  size=k.SizeofResource(hmod,res);ptr=k.LockResource(k.LoadResource(hmod,res))
  if not ptr:raise ctypes.WinError(ctypes.get_last_error())
  return ctypes.string_at(ptr,size)
 try:
  names=[];cbtype=ctypes.WINFUNCTYPE(wintypes.BOOL,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_ssize_t)
  def collect(h,t,n,l):
   if n<=65535:names.append(n)
   return True
  cb=cbtype(collect);k.EnumResourceNamesW.argtypes=[ctypes.c_void_p,ctypes.c_void_p,cbtype,ctypes.c_ssize_t]
  if not k.EnumResourceNamesW(hmod,ctypes.c_void_p(14),cb,0):raise ctypes.WinError(ctypes.get_last_error())
  groups=[]
  for name in names:
   g=resource(name,14);n=struct.unpack_from('<H',g,4)[0];actual=[]
   for i in range(n):
    entry=struct.unpack_from('<BBBBHHIH',g,6+i*14);actual.append(digest(resource(entry[-1],3)))
   groups.append({'resourceId':name,'frames':n,'matchesMasterIco':sorted(actual)==sorted(expected)})
  return {'path':str(path),'groups':groups,'expectedFrames':count,'allGroupsMatch':bool(groups) and all(x['matchesMasterIco'] for x in groups)}
 finally:k.FreeLibrary(hmod)
if __name__=='__main__':print(json.dumps([inspect(p,sys.argv[1]) for p in sys.argv[2:]],indent=2))
