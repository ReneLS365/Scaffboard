"""Package the built standalone flow and the unchanged previous app."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
ROOT=Path(__file__).resolve().parents[1]
files=['index.html','sw.js','install.js','manifest.webmanifest','icon-192.png','icon-512.png','icon-512-maskable.png']
with ZipFile(ROOT/'SkitseBraet-bygning.zip','w',ZIP_DEFLATED) as z:
    for name in files:
        z.write(ROOT/'app-flow'/name,name)
        z.write(ROOT/'app'/name,'tidligere-version/'+name)
    z.write(ROOT/'BUILDING_FLOW.md','LAES-MIG.md')
    for name in ['building-flow-results.json','flow-upgrade-results.json']:
        if (ROOT/'tests'/name).exists(): z.write(ROOT/'tests'/name,'testresultater/'+name)
    z.writestr('CHANGELOG.md','''# Bygningsflow 1

- Ny indgang: Tilføj bygning og Bygning → Stillads → Pakning.
- Rektangel med fælles mål, sideundtagelser og levende A–D-visning.
- L-hus med udtrykkelige gavlmål, forskudt kip og terræn pr. side.
- Samlet forslag med Plan / Facade / 3D og genbrugelige materielprofiler.
- Pakkeoverblik med restmål, dæklag og uafklarede forhold.
- Ændrede mål kræver tydeligt en ny beregning.
- Offline, lokale sager, Fortryd/Gendan og selvstændig HTML-eksport.
- Tidligere app og gamle fagplaner bevaret.

Se LAES-MIG.md for afgrænsning, test og Termux-instruktioner.
''')
print(ROOT/'SkitseBraet-bygning.zip')
