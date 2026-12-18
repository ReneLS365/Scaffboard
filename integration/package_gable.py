from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json,subprocess
root=Path('app-flow')
sha=subprocess.check_output(['git','log','-1','--format=%H','--','app-flow'],text=True).strip()
files={name:(root/name).read_bytes() for name in json.loads(Path('tests/release-rc1.json').read_text())['runtimeSha256']}
for n,d in files.items():assert d==subprocess.check_output(['git','show',sha+':app-flow/'+n])
hashes={n:hashlib.sha256(d).hexdigest() for n,d in files.items()}
with ZipFile('SkitseBraet-5A-Termux.zip','w',ZIP_DEFLATED) as z:
 for n,d in files.items():z.writestr(n,d)
 z.writestr('VERSION.txt','SkitseBræt 1.0-rc.2 · Opgave 5A\nApp-commit '+sha+'\n')
 z.writestr('SHA256SUMS.json',json.dumps(hashes,indent=2))
 z.write('termux/start.sh','start.sh')
 z.write('tests/Printkontrol-A4.pdf','Printkontrol-A4.pdf')
 z.writestr('TERMUX.txt',Path('termux/TERMUX.txt').read_text().replace('1.0-rc.1','1.0-rc.2').replace('SkitseBraet-Termux.zip','SkitseBraet-5A-Termux.zip').replace('rc1-termux','5a'))
 for src,dst in [('GAVL-5A.md','LAES-MIG.md'),('tests/gable-results.json','testresultater.json')]:
  if Path(src).exists():z.write(src,dst)
with ZipFile('SkitseBraet-5A-Termux.zip') as z:assert z.testzip()==None
