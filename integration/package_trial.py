"""Package the existing flow, retaining the preceding verified building release."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import subprocess,hashlib,json
ROOT=Path(__file__).resolve().parents[1]
files=['index.html','sw.js','install.js','manifest.webmanifest','icon-192.png','icon-512.png','icon-512-maskable.png']
archive=ROOT/'SkitseBraet-1.0-opgave-4.zip'
with ZipFile(archive,'w',ZIP_DEFLATED) as z:
 for name in files:
  z.write(ROOT/'app-flow'/name,name)
  z.writestr('tidligere-version/'+name,subprocess.check_output(['git','show','8c21f20:app-flow/'+name],cwd=ROOT))
 z.write(ROOT/'PAKNING-OPGAVE-4.md','LAES-MIG.md')
 z.write(ROOT/'CHANGELOG-PAKNING.md','CHANGELOG.md')
 z.writestr('KATALOG-STATUS.md',(ROOT/'evidence/bosta70/COMPANY_CATALOG.md').read_text().replace('(company-catalog.json)','(evidence/bosta70/company-catalog.json)').replace('../../tests/company-catalog-results.json','testresultater/company-catalog-results.json'))
 for path in (ROOT/'evidence/bosta70').iterdir():
  if path.is_file():z.write(path,'evidence/bosta70/'+path.name)
 for name in ['packing-task4-results.json','stillads-task3-results.json','building-task2-results.json','mobile-choices-results.json','company-assembly-results.json','company-catalog-results.json','building-flow-results.json','flow-upgrade-results.json','trial-release-results.json']:
  path=ROOT/'tests'/name
  if path.exists():z.write(path,'testresultater/'+name)
 z.writestr('SHA256SUMS.json',json.dumps({name:hashlib.sha256((ROOT/'app-flow'/name).read_bytes()).hexdigest() for name in files},indent=2)+'\n')
with ZipFile(archive) as z:
 assert z.testzip() is None
 for name in files:assert z.read(name)==(ROOT/'app-flow'/name).read_bytes()
print(archive)
