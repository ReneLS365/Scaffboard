"""Measure the app's own vector output and render the A4 print check."""
import json,sys,tempfile,functools,threading,hashlib
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright,expect
import fitz
root=Path(__file__).resolve().parents[1]
app=Path(sys.argv[1]).resolve()
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(app)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
example=json.loads((root/'fixtures/skitsebraet/indexeddb-v1.json').read_text())['steps']
def sample(scale):
 paper={**example[0]['paper'],'paperId':'A4','scaleDenom':scale,'projectTitle':'SkitseBræt · Printkontrol'}
 steps=[{'kind':'paper','paper':paper,'blank':False}]
 def add(obj):steps.append(dict(kind='add',id=str(len(steps)),object=obj))
 def label(text,y,mm=4):
  add(dict(kind='text',text=text,start={'x':120,'y':y},mm=mm,color='#214e42',plate=False))
 label('SkitseBræt  /  Printkontrol',140,8)
 label('A4  ·  100 %  ·  Faktisk størrelse',210,5)
 label('Slå »Tilpas til side« fra. Brug en lineal.',262)
 label('Mål mellem de to lodrette mærker.',380)
 add({**example[1],'scaleDenom':scale,'exact':True,'zoom':1,'start':{'x':120,'y':460},'end':{'x':520,'y':460}})
 label('På papiret skal linjen være præcis 100 mm.',536)
 label('Målestok 1:'+str(scale)+'  ·  '+str(scale//10)+' m i virkeligheden.',585)
 label('En anden længde betyder, at printet er skaleret.',712)
 return dict(version=2,id='rc-control-'+str(scale),steps=steps,cursor=len(steps)-1)
sizes={'A4':(210,297),'A3':(297,420),'A2':(420,594),'A1':(594,841),'A0':(841,1189),'XL':(1400,2000)}
report=[];errors=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for scale in [50,100]:
  c=browser.new_context(service_workers='block',viewport={'width':1100,'height':920})
  p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(url)
  def click(sel):p.locator(sel).first.click()
  p.wait_for_function('!document.body.inert')
  click('[data-action=cases]');click('[data-action=files]')
  p.locator('#importSketchFile').set_input_files({'name':'test.json','mimeType':'application/json','buffer':json.dumps(sample(scale)).encode()})
  p.wait_for_url('**/?skitse=rc-control-'+str(scale));p.wait_for_function('!document.body.inert')
  click('[data-action=sketch]')
  for paper,(w,h) in sizes.items():
   for direction,width,height in [('Portrait',w,h),('Landscape',h,w)]:
    if scale==100 and (paper!='A4' or direction!='Portrait'):continue
    if paper!='A4' or direction!='Portrait':
     click('#paperBtn');click('[data-paper="'+paper+'"]');click('#orient'+direction+'Btn');click('#applyPaperKeepBtn')
    click('#saveBtn')
    with p.expect_download() as dl:click('#exportPdf')
    data=dl.value.path().read_bytes()
    with fitz.open(stream=data,filetype='pdf') as pdf:
     assert len(pdf)==1 and b'/PrintScaling /None' in data
     page=pdf[0];mm=25.4/72
     assert abs(page.rect.width*mm-width)<.001 and abs(page.rect.height*mm-height)<.001
     labels=page.get_text()
     assert '100 mm' in labels and str(scale//10)+',00 m' in labels,labels
     segments=[(a,b) for path in page.get_drawings() for kind,a,b,*rest in path['items'] if kind=='l']
     # Independently locate the fixed calibration bar and the scaled dimension.
     for x,y in [(5,height-3),(30,115)]:
      assert any(abs(a.x*mm-x)<.001 and abs(a.y*mm-y)<.001 and abs(b.y-a.y)<.001 and abs((b.x-a.x)*mm-100)<.001 for a,b in segments)
     if paper=='A4' and direction=='Portrait' and scale==50:
      (root/'tests/Printkontrol-A4.pdf').write_bytes(data)
      page.get_pixmap(matrix=fitz.Matrix(.85,.85)).save('/tmp/rc-print.png')
     report.append([paper,direction,scale,width,height,100])
     print('PASS',report[-1],flush=True)
  c.close()
 browser.close()
server.shutdown()
assert not errors,errors
(root/'tests/release-pdf.json').write_text(json.dumps({'status':'PASS','columns':['paper','orientation','denominator','widthMm','heightMm','lineMm'],'checks':report,'printCheckSha256':hashlib.sha256((root/'tests/Printkontrol-A4.pdf').read_bytes()).hexdigest()},indent=2)+'\n')
