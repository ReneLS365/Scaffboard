"""Exercise the phase 3 tools in Chromium. Validate the downloaded PDF as bytes and with Poppler."""
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import re
import subprocess

from PIL import Image
from playwright.sync_api import expect, sync_playwright
from baseline import (ROOT, RESULTS, LocalHandler, ThreadingHTTPServer, click, draw, open_board,
                      open_portable, record, saved_download, save_json, seed)
from phase2 import view, frame

PROBE = """window.probe={
    screen:(x,y)=>worldToScreen({x,y}), cursor:()=>historyIndex, latest:()=>history[historyIndex],
    photo:()=>currentDrawing.photo, select:(x,y)=>topObjectAt({x,y}), selected:()=>selectedId,
    fixture:tool=>commitStep({kind:'add',id:newObjectId(),object:{kind:'scaffold',brush:'liner',
      color:'#172554',size:2,opacity:1,zoom:1,exact:true,angleSnap:false,start:{x:200,y:200},
      end:{x:680,y:520},scaleDenom:50,scaffoldTool:tool, scaffoldOpts:{...state.scaffoldOpts,bayMeters:3,liftMeters:2}}}),
    obj:()=>[...currentDrawing.objects.values()].map(r=>r.object),
    line:()=>{const id=newObjectId();commitStep({kind:'add',id,object:{kind:'shape',shape:'line',
      brush:'liner',color:'#123456',size:1,opacity:1,zoom:1,exact:true,angleSnap:false,start:{x:200,y:500},end:{x:500,y:500}}});return id;},
    hitRadius:()=>{const z=state.cam.zoom;const hits=[];for(const zoom of [.5,2]){
      state.cam.zoom=zoom;hits.push([topObjectAt({x:300,y:500-18/zoom}),topObjectAt({x:300,y:500-22/zoom})]);}
      state.cam.zoom=z;return hits;},
    mixed:()=>{const r=[...currentDrawing.objects].find(([id,r])=>r.object.scaffoldTool==='facade');
      commitStep({kind:'update',id:r[0],object:{...r[1].object,scaleDenom:100}});},
    unicode:()=>{const r=[...currentDrawing.objects].find(([id,r])=>r.object.kind==='text');
      commitStep({kind:'update',id:r[0],object:{...r[1].object,text:'🌿'}});},
    mask:()=>commitStep({kind:'eraser',points:[{x:10,y:15}],width:10}),
    paper:(orientation,template)=>commitStep({kind:'paper',paper:{...currentDrawing.paper,orientation,template,paperId:'A3'},blank:false})
};"""


def point(page,x,y):
    p=page.evaluate("([x,y])=>probe.screen(x,y)",[x,y])
    return p["x"],p["y"]


def menu(page,id):
    click(page,"#objectTools")
    click(page,"#"+id)


def check_pdf(path,photo=True):
    data=path.read_bytes()
    assert data.startswith(b"%PDF-1.4") and (b"/DCTDecode" in data)==photo
    xref=int(re.search(rb"startxref\n(\d+)",data)[1])
    assert data[xref:].startswith(b"xref")
    for i,offset in enumerate(re.findall(rb"(\d{10}) 00000 n",data[xref:]),1):
        assert data[int(offset):].startswith(f"{i} 0 obj".encode())
    for stream in re.finditer(rb"/Length (\d+) >>\nstream\n",data):
        assert data[stream.end()+int(stream[1]):].startswith(b"\nendstream")
    box=list(map(float,re.search(rb"/MediaBox \[0 0 ([\d.]+) ([\d.]+)",data).groups()))
    assert abs(box[0]-841.889764)<.00001 and abs(box[1]-1190.551181)<.00001
    assert b"20 1668 m\n420 1668 l" in data
    text=subprocess.check_output(["pdftotext","-layout",str(path),"-"]).decode()
    for label in ["ÆØÅ", "æøå", "100 mm", "MÅLESTOK"]:
        assert label in text, text
    subprocess.run(["pdftoppm","-scale-to","240","-singlefile","-png",str(path),str(path.with_suffix(""))],check=True)
    return data


def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(LocalHandler,directory=str(ROOT)))
    with server, TemporaryDirectory() as directory, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        path=Path(directory)
        url=f"http://127.0.0.1:{server.server_port}/app/"
        browser=pw.chromium.launch(executable_path="/usr/bin/chromium")
        ctx=view(browser)
        ctx.grant_permissions(["clipboard-read","clipboard-write"])
        page=ctx.new_page()
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        source=(ROOT/"app/index.html").read_text().replace("        start();\n    })();",PROBE+"\n        start();\n    })();")
        page.route(url,lambda r:r.fulfill(body=source,content_type="text/html; charset=utf-8"))
        open_board(page,url)
        page.evaluate("probe.line()")
        upper=page.evaluate("probe.line()")
        assert page.evaluate("probe.hitRadius()")==[[upper,None],[upper,None]]
        menu(page,"selectMode")
        cdp=ctx.new_cdp_session(page)
        x,y=point(page,300,500)
        def touch(event,points):
            cdp.send("Input.dispatchTouchEvent",{"type":event,"touchPoints":[
                {"x":px,"y":py,"id":i+1} for i,(px,py) in enumerate(points)]})
        for cancel in [True,False]:
            touch("touchStart",[(x,y)])
            touch("touchMove",[(x+25,y+10)])
            if cancel:
                touch("touchCancel",[])
            else:
                touch("touchStart",[(x+25,y+10),(x+50,y+30)])
                touch("touchMove",[(x+20,y+10),(x+70,y+40)])
                touch("touchEnd",[])
            assert page.evaluate("probe.cursor()")==1
        click(page,"#undoBtn");click(page,"#undoBtn")
        record("F3-05","PASS","Øverste objekt ved 18 CSS-px, ingen træffer ved 22 CSS-px i to zoomtrin. Annulleret touchtræk og to-finger-gestus skrev ingen ændringer.")
        for t in ["facade","stairs","building","window","door"]:
            page.evaluate("t=>probe.fixture(t)",t)
        menu(page,"summaryMode")
        summary=page.locator("#summaryBody").inner_text()
        assert all(s in summary for s in ["2 fag à 3 m","2 dæklag","24 m²","2 løb","1 vindue","1 dør"])
        click(page,"#copySummary")
        assert page.evaluate("navigator.clipboard.readText()")==summary
        click(page,"#summaryDialog [data-close]")
        record("F3-01","PASS","Fem objekttyper, målestok, sektionens faktiske fagbredde, areal, løb og udklipsholder.")
        menu(page,"textMode")
        page.mouse.click(*point(page,300,680))
        note="ÆØÅ · æøå × 2\n<b>På papir</b>"
        page.locator("#noteValue").fill(note)
        page.locator("#notePlate").check()
        click(page,"#saveNote")
        frame(page)
        selected=page.evaluate("probe.selected()")
        pos=point(page,305,687)
        draw(page,pos,(pos[0]+45,pos[1]+35))
        assert page.evaluate("probe.latest().kind")=="update"
        assert page.evaluate("probe.cursor()")==6 and page.evaluate("probe.selected()")==selected
        click(page,"#copyObject")
        copy=page.evaluate("probe.selected()")
        assert copy!=selected
        click(page,"#deleteObject")
        click(page,"#undoBtn")
        click(page,"#redoBtn")
        click(page,"#undoBtn")
        frame(page)
        click(page,"#editObject")
        page.locator("#noteValue").fill("ÆØÅ · æøå × 2\nAnden linje")
        click(page,"#saveNote")
        assert page.evaluate("probe.latest().object.text").endswith("Anden linje")
        record("F3-02","PASS","Flerlinjet dansk tekst, kontrastplade, flyt med ét trin, duplikering, sletning, Fortryd/Gendan og tekstredigering.")
        page.evaluate("probe.paper('portrait','engineering')")
        img=path/"photo.jpg"
        Image.new("RGB",(2500,1250),(222,66,33)).save(img)
        menu(page,"photoMode")
        page.locator("#galleryFile").set_input_files(img)
        page.wait_for_function("() => !!probe.photo()",timeout=5000)
        before_failure=page.evaluate("[probe.cursor(),probe.photo()]")
        page.evaluate("""() => {
            const put=IDBObjectStore.prototype.put;
            IDBObjectStore.prototype.put=function(value,key){
                if(value instanceof Blob){IDBObjectStore.prototype.put=put;queueMicrotask(()=>this.transaction.abort());window.failedPhoto=true;return put.call(this,value,key);}
                return put.call(this,value,key);
            };
        }""")
        page.locator("#galleryFile").set_input_files(img)
        page.wait_for_function("() => window.failedPhoto && !document.body.inert")
        assert page.evaluate("[probe.cursor(),probe.photo()]")==before_failure
        p=page.evaluate("probe.photo()")
        click(page,"#photoCal")
        a=(p["x"]+300,p["y"]+220)
        b=(a[0]+80,a[1])
        for pair in [a,a,b]:page.mouse.click(*point(page,*pair))
        calibrated=page.evaluate("probe.photo()")
        assert abs(calibrated["width"]/p["width"]-2)<.04
        assert abs((a[0]-p["x"])/p["width"]-(a[0]-calibrated["x"])/calibrated["width"])<.002
        menu(page,"photoMode")
        page.locator("#photoOpacity").fill("50")
        page.locator("#photoOpacity").dispatch_event("change")
        page.locator("#photoLocked").check()
        expect(page.locator("#photoCal")).to_be_disabled()
        click(page,"#photoDialog [data-close]")
        click(page,"#saveBtn")
        saved_download(page,"#exportPdf",path/"photo.pdf")
        data=check_pdf(path/"photo.pdf")
        assert b"/Width 2048 /Height 1024" in data and b"/ca 0.5 " in data
        click(page,"#saveBtn")
        saved_download(page,"#exportPng",path/"with.png")
        menu(page,"photoMode")
        page.locator("#photoExport").uncheck()
        click(page,"#photoDialog [data-close]")
        click(page,"#saveBtn")
        saved_download(page,"#exportPdf",path/"plain.pdf")
        check_pdf(path/"plain.pdf",False)
        click(page,"#saveBtn")
        saved_download(page,"#exportPng",path/"without.png")
        with Image.open(path/"with.png") as with_photo, Image.open(path/"without.png") as without_photo:
            xy=(with_photo.width//2,with_photo.height//2)
            assert with_photo.getpixel(xy)!=without_photo.getpixel(xy)
        record("F3-03","PASS","PDF 1.4 med og uden JPEG, 50 % transparens, danske tegn, vektor-kontrolstreg, byte-xref, streamlængder og A3 MediaBox. Begge filer rasteriseret af Poppler.")
        menu(page,"photoMode");click(page,"#photoRemove");click(page,"#undoBtn")
        expect(page.locator("#draftMessage")).to_have_text("Gemt på enheden")
        page.reload();expect(page.locator("body")).not_to_have_attribute("inert","")
        assert page.evaluate("probe.photo().locked")
        click(page,"#redoBtn")
        assert page.evaluate("probe.photo()")==None
        click(page,"#undoBtn")
        click(page,"#saveBtn")
        portable=path/"portable.html"
        saved_download(page,"#exportEditable",portable)
        embedded=seed(portable,"skitseData")
        assert embedded["photos"][p["id"]].startswith("data:image/jpeg;base64,")
        offline=view(browser);offline.set_offline(True)
        portable_page,remote,mode=open_portable(offline,portable,"F3-fil")
        expect(portable_page.locator("#draftMessage")).to_have_text("Gemt på enheden")
        menu(portable_page,"photoMode")
        portable_page.locator("#photoExport").check()
        click(portable_page,"#photoDialog [data-close]");click(portable_page,"#saveBtn")
        saved_download(portable_page,"#exportPdf",path/"portable.pdf")
        check_pdf(path/"portable.pdf")
        assert not remote and not errors,(remote,errors)
        record("F3-04","PASS","Foto komprimeret til 2048 px. 2 m ved 1:50 fordoblede 80 px til 160 px omkring A. Lagersvigt bevarede foto og cursor. PNG med og uden foto, lås, genåbning, Gendan og PDF fra offline HTML med indlejret JPEG bestod.")
        page.evaluate("probe.mixed()")
        page.evaluate("probe.paper('landscape','engineering')")
        click(page,"#saveBtn")
        landscape=path/"landscape.pdf"
        data=saved_download(page,"#exportPdf",landscape)
        w,h=map(float,re.search(rb"/MediaBox \[0 0 ([\d.]+) ([\d.]+)",data).groups())
        assert abs(w-1190.551181)<.00001 and abs(h-841.889764)<.00001
        label=subprocess.check_output(["pdftotext","-layout",str(landscape),"-"]).decode()
        assert "Se objektmål" in label and "1:100" in label and "1:50" in label
        page.evaluate("probe.unicode()");click(page,"#saveBtn");click(page,"#exportPdf")
        expect(page.locator("#pdfStatus")).to_contain_text("WinAnsi")
        click(page,"#closeExport");click(page,"#undoBtn")
        page.evaluate("probe.mask()");click(page,"#saveBtn");click(page,"#exportPdf")
        expect(page.locator("#pdfStatus")).to_contain_text("pixelmasker")
        assert not errors,errors
        record("F3-06","PASS","Liggende A3, mærkning af forskellige objektmålestokke og forklaringer ved gamle pixelmasker eller tegn uden for WinAnsi.")
        save_json(ROOT/"tests/phase3-run.json",{"chromium":browser.version,"tests":RESULTS})
        browser.close();server.shutdown()

if __name__=="__main__":
    main()
