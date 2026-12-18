"""Bundle only the committed app, local documentation and matching release evidence."""
from pathlib import Path
import hashlib,json,subprocess,sys
from zipfile import ZipFile,ZIP_DEFLATED
root=Path(__file__).resolve().parents[1]
files=['index.html','install.js','sw.js','manifest.webmanifest','icon-192.png','icon-512.png','icon-512-maskable.png']
commit=subprocess.check_output(['git','log','-1','--format=%H','--','app-flow'],cwd=root,text=True).strip()
data={name:(root/'app-flow'/name).read_bytes() for name in files}
for name,body in data.items():
 assert body==subprocess.check_output(['git','show',commit+':app-flow/'+name],cwd=root)
checksums={name:hashlib.sha256(body).hexdigest() for name,body in data.items()}
data['SHA256SUMS.json']=(json.dumps(checksums,indent=2)+'\n').encode()
data['VERSION.txt']=('SkitseBræt 1.0-udgivelseskandidat (1.0-rc.1)\nApp-commit '+commit+'\n').encode()
if len(sys.argv)>1:
 tested=Path(sys.argv[1])
 for name,body in data.items():assert (tested/name).read_bytes()==body
 report=json.loads((root/'tests/release-rc1.json').read_text())
 assert report['runtimeSha256']==checksums and report['commit']==commit
 assert report['status']=='PASS' and not report['failed'] and len(report['checks'])==14
 data['LAES-MIG.md']=(root/'UDGIVELSE-1.0-rc1.md').read_bytes()
 data['CHANGELOG.md']=(root/'CHANGELOG-1.0-rc1.md').read_bytes()
 data['Printkontrol-A4.pdf']=(root/'tests/Printkontrol-A4.pdf').read_bytes()
 for name in ['release-rc1','release-journey','release-pwa','release-pdf','packing-task4-results','stillads-task3-results','building-task2-results','mobile-choices-results','company-assembly-results','company-catalog-results','building-flow-results','flow-upgrade-results']:
  data['testresultater/'+name+'.json']=(root/'tests'/(name+'.json')).read_bytes()
archive=root/'SkitseBraet-1.0-rc.1.zip'
with ZipFile(archive,'w',ZIP_DEFLATED) as z:
 for name,body in data.items():z.writestr(name,body)
with ZipFile(archive) as z:
 assert z.testzip() is None and all(z.read(name)==body for name,body in data.items())
print(archive,commit,len(data))
