"""Task 3. Exercise the mobile editor, native model and actual offline download."""
from runtime import HISTORY, enter_building
from pathlib import Path
import functools, threading, json, sys, subprocess, re
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
APP=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'app-flow'
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(APP)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
checks=[]; errors=[]
def ok(s):
 print('PASS',s,flush=True);checks.append(s)
def ready(p):
 p.set_default_timeout(15000)
 p.set_default_navigation_timeout(30000)
 enter_building(p)
 p.on('pageerror',lambda e: errors.append(str(e)))
 p.on('dialog',lambda d:d.accept())
def loc(s):return p.locator(s).first
def tap(s):loc(s).tap()
def act(name):
 tap('[data-assembly="'+name+'"]')
 assert not loc('#flowError').inner_text(),loc('#flowError').inner_text()
def step(n):tap(f'[data-step="{n}"]')
def field(k):return loc(f'[data-field="{k}"]')
def fill(**values):
 for k,v in values.items():field(k).fill(str(v))
def eng(s):return p.frames[1].evaluate(s)
def state():return eng('caseEngine.flowRead()')
def runs():return eng('caseEngine.active().runs')
def review():return eng('caseEngine.active().buildings[0].flowReview||[]')
def manual():return [[b.get('parts') for b in r['bays']] for r in runs()]
def add(i,n):
 loc('#assemblyPart').select_option(f'company-{i:03d}');loc('#assemblyQty').fill(str(n));act('add')
def cell(b,l,copy=False):
 action='target' if copy else 'cell'
 tap(f'[data-assembly={action}][data-bay="{b-1}"][data-level="{l-1}"]')
def active(side,b,l,role):
 expect(loc('.assembly-context')).to_contain_text('Side '+side+' · fag '+str(b)+' ·')
 expect(loc('.assembly-context')).to_contain_text('Niveau '+str(l)+' ·')
 expect(loc('.assembly-context')).to_contain_text(role)
 expect(loc('.bay-grid [aria-pressed=true]')).to_have_attribute('aria-label',re.compile(f'Side {side}, fag {b}, niveau {l}, {role}'))
 assert loc('#assemblyBay').input_value()==str(b-1) and loc('#assemblyLevel').input_value()==str(l-1)
def generate():
 tap('[data-action=generate]');assert not loc('#flowError').inner_text(),loc('#flowError').inner_text()
 expect(loc('#assemblyPanel')).to_be_visible()
def totals(want):
 got={int(r.get_attribute('data-part-id').split('-')[1]):int(r.locator('.part-total').inner_text()) for r in p.locator('#manualPacking tbody tr').all()}
 assert got==want,(got,want)
def layout():
 assert loc('#flowRoot').evaluate('e=>e.scrollWidth<=e.clientWidth')
 # Only the fitted grid scales down. Check its full-sized zoom targets in quick_grid.
 small=loc('#flowRoot').evaluate("""e=>[...e.querySelectorAll('button,select,input,summary')].filter(x=>x.getClientRects().length && !x.closest('#qBoard.q-fit')).filter(x=>{const r=(x.type==='checkbox'?x.closest('label'):x).getBoundingClientRect();return r.width<44||r.height<44}).map(x=>x.outerHTML.slice(0,100))""")
 assert not small,small
def saved():expect(loc('#draftMessage')).to_have_text('Gemt på enheden')
def download():
 with p.expect_download() as dl:tap('[data-action=export]')
 return dl.value.path().read_bytes()

def record():
 return [eng('caseEngine.active().id'),state(),runs(),review()]
def qty(counts):
 step(2);totals(counts);saved()

def choose(index):
 p.locator('[data-pack-scope]').nth(index).tap()
def copy_list(fallback=False):
 tap('[data-pack-copy]')
 if fallback:
  field=loc('#packFallback');expect(field).to_be_visible()
  assert field.evaluate('e=>e.selectionStart===0 && e.selectionEnd===e.value.length')
  return field.input_value()
 expect(loc('#packFeedback')).to_have_text('Pakkelisten er kopieret.')
 return p.evaluate('navigator.clipboard.readText()')
def check(want,scope,*,pending=0,fallback=False,legacy=True):
 totals(want);layout()
 expect(loc('#manualPacking h2')).to_have_text(scope)
 if want:expect(loc('#packTotal')).to_have_text(str(sum(want.values()))+' stk.')
 else:expect(loc('#manualPacking')).to_contain_text('Ingen dele valgt')
 text=copy_list(fallback)
 lines=text.splitlines()
 assert lines[:2]==['Pakkeliste · '+loc('#packOverview h1').inner_text(),scope],text
 if want:assert lines[2]=='I alt '+str(sum(want.values()))+' stk.',text
 else:assert lines[2]=='Ingen dele valgt'
 shown=[row.locator('.part-total').inner_text()+' × '+row.locator('.pack-name').inner_text()+' · '+row.locator('small').first.inner_text() for row in p.locator('#manualPacking tbody tr').all()]
 assert lines[4:4+len(shown)]==shown,(text,shown)
 assert len([l for l in text.split('Til afklaring')[0].split('Ældre tillæg')[0].splitlines() if ' × ' in l])==len(want)
 assert ('Til afklaring · ikke med i totalen' in text)==bool(pending)
 if pending:
  assert 'Gælder hele sagen · '+str(pending)+' valg' in text
  assert p.locator('#assemblyReview li').count()==pending
 if legacy:assert '90 × Ældre tillæg' in text.split('Ældre tillæg uden placering')[1]
 return text
