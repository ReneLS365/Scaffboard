let flowFocus=null, previewOrigin=null;
function flowManualRule(r,added){return {removed:{deck:r.decks,guard:1000,brace:1000,toe:1000,screen:1000,endguard:1000,endtoe:1000},added};}
  let flowDraft = null;
  function validFlow(value) {
    if(value == null)return null;
    if(value.version!==1 || typeof value.input!=='object' || !value.input || JSON.stringify(value).length>2000000)
      throw new Error('Ugyldige bygningsmål');
    const d=value.input, count=d.shape==='l'?6:4;
    const strings=['name','shape','length','depth','eave','ridge','overhang','ridgePosition','job','work','profile'];
    const settings=['system','width','gap','align','catalog','base','jmin','jmax','socket','decks'];
    if(strings.some(k=>typeof d[k]!=='string'||d[k].length>1000)||!['rect','l'].includes(d.shape)||
       !['roof','facade','other'].includes(d.job)||typeof d.centered!=='boolean'||!Array.isArray(d.sides)||d.sides.length!==count||
       !Array.isArray(d.selected)||d.selected.length!==count||d.selected.some(v=>typeof v!=='boolean')||
       d.sides.some(s=>!s||s.kind!=null&&!['eave','gable','wall',''].includes(s.kind)||typeof s!=='object'||Object.values(s).some(v=>typeof v!=='string'||v.length>1000))||
       !d.settings||settings.some(k=>typeof d.settings[k]!=='string'||d.settings[k].length>1000)||
       value.proposal!=null&&['id','signature','building'].some(k=>typeof value.proposal[k]!=='string'))
      throw new Error('Bygningsmålene har et ugyldigt format');
    if(d.bosta){const b=d.bosta;if(typeof b!=='object'||['sections','foot','target'].some(k=>typeof b[k]!=='string'||b[k].length>1000)||!Array.isArray(b.layers)||b.layers.length>20||b.layers.some(l=>!l||!['work','assembly'].includes(l.role)||['deck','console','edge'].some(k=>typeof l[k]!=='boolean')||['diagonal','consoleWidth','edgeHeight'].some(k=>typeof l[k]!=='string'||l[k].length>200)))throw new Error('Ugyldige Bosta-lag');}
    if(value.gables!=null&&(!Array.isArray(value.gables)||value.gables.some(g=>!g||typeof g.id!=='string'||typeof g.building!=='string'||typeof g.on!=='boolean'||!Array.isArray(g.rows)||g.rows.some(t=>!t||typeof t.key!=='string'||['left','right'].some(k=>t[k]!=null&&(typeof t[k]!=='string'||t[k].length>32))||t.open!=null&&typeof t.open!=='boolean'))))throw Error('Ugyldig gavlprofil.');
    return structuredClone(value);
  }
  Object.assign(window.caseEngine, {
    flowSetAssembly(rid,bi,li,rows,edited=-1,shift){
      const r=p.runs.find(r=>r.id===rid),bay=r?.bays[bi];
      if(!bay||!Number.isInteger(li)||li<0||li>=bay.ys.length||!Array.isArray(rows)||rows.length>50)throw Error('Ugyldigt fag eller niveau.');
      // Preserve exact existing rows once each, including obsolete IDs and old names.
      // Removing a neighbour can shift indices. Only an explicit edit rebinds a row.
      const previous=bay.parts?.[li]?.added||[], unused=previous.slice();
      const added=rows.map((a,index)=>{
        const same=unused.findIndex(old=>JSON.stringify(old)===JSON.stringify(a));
        if(same>=0 && index!==edited)return M.copy(unused.splice(same,1)[0]);
        const old=index===edited?previous[index]:null;
        const retained=old && old.catalogId===a.catalogId && a.catalogId!=null;
        const item=a.catalogId==null&&typeof a.name==='string'&&a.name.trim()&&a.name.length<=70
          ?{id:null,label:a.name.trim()}:catalogPart(a.catalogId);
        if(item?.discontinued && (!retained||a.qty>old.qty))throw Error('Udgået del · til afklaring.');
        if(!item||!Number.isInteger(a.qty)||a.qty<1||a.qty>1000||a.consoleMm!=null&&(!Number.isInteger(a.consoleMm)||a.consoleMm<1||a.consoleMm>2000))throw Error('Angiv et gyldigt antal og eventuel konsoldybde i hele mm.');
        let slot=a.slot;if(slot==='auto')slot=/^(Gulvplade|Ståldæk|Smalt ståldæk|Stigedæk)/.test(item.label)?'deck':/^(Gelænder|Dob\.|Tvær Gel)/.test(item.label)?'guard':item.label.startsWith('Diagonaler')?'brace':item.label.startsWith('Fodspark')?'toe':item.label.startsWith('Kanthæk')?'screen':'extra';
        if(!['deck','guard','brace','toe','screen','extra','endguard','endtoe'].includes(slot))throw Error('Ugyldig anvendelse.');
        const geometry={};
        if(a.consoleDirection){
          if(!['in','out','unknown'].includes(a.consoleDirection)||slot!=='extra')throw Error('Registrér konsolretning på en konsol under Øvrig del.');
          geometry.consoleDirection=a.consoleDirection;
        }
        if(a.deckSeat||a.deckInsetMm!=null||a.deckWidthMm!=null){
          if(slot!=='deck'||!['frame','in','out'].includes(a.deckSeat))throw Error('Vælg hvor dækket ligger.');
          geometry.deckSeat=a.deckSeat;
          for(const k of ['deckInsetMm','deckWidthMm']){
            if(a[k]==null)continue;
            if(!Number.isInteger(a[k])||a[k]<(k==='deckWidthMm'?1:0)||a[k]>6000)throw Error('Angiv dækmål i hele mm.');
            geometry[k]=a[k];
          }
        }
        return currentChoice({...geometry,catalogId:item.id,name:retained?old.name:item.label,qty:a.qty,slot,spec:retained?old.spec:typeof a.spec==='string'?a.spec:'Manuelt valgt',...(a.consoleMm?{consoleMm:a.consoleMm}:{})});});
      const retired=legacyAnchor;
      const oldQty=(bay.parts?.[li]?.added||[]).filter(retired).reduce((n,a)=>n+a.qty,0);
      if(added.filter(retired).reduce((n,a)=>n+a.qty,0)>oldQty)throw Error(profile.anchorHelp||'Udgået del.');
      if(added.some(a=>a.catalogId===null&&/anker/i.test(a.name.replace(/\bplanker\b/gi,''))&&added.filter(x=>x.catalogId===null&&x.name===a.name).reduce((n,x)=>n+x.qty,0)>(bay.parts?.[li]?.added||[]).filter(x=>x.catalogId==null&&x.name===a.name).reduce((n,x)=>n+x.qty,0)))throw Error('Vælg et røranker fra kataloget.');
      const edits=M.copy(bay.parts||{});const previousShift=edits[li]?.wallShiftMm;
      edits[li]=flowManualRule(r,added);
      const wall=shift===undefined?previousShift:String(shift).trim()?Number(shift):null;
      if(wall!=null){
        if(!Number.isInteger(wall)||Math.abs(wall)>10000)throw Error('Angiv murforskydning i hele mm.');
        edits[li].wallShiftMm=wall;
      }
      if(!ScaffoldParts.valid(edits))throw Error('Delene kunne ikke gemmes.');
      const next=M.copy(p),nr=next.runs.find(x=>x.id===rid);ScaffoldParts.write(next,nr,bi,edits);if(!M.validProject(next))throw Error('Fagvalget kunne ikke valideres.');const draft=structuredClone(flowDraft);if(draft?.proposal?.id===r.buildingId)draft.proposal.building=JSON.stringify(next.buildings.find(b=>b.id===r.buildingId));const checked=validFlow(draft);const ok=commit(()=>{p=next;flowDraft=checked;});if(ok===false)throw Error('Delene kunne ikke gemmes i fagmodellen.');
    },
    isFlowPreview:()=>previewOrigin!==null,
    flowOverlay:()=>flowFocus?.gables,
    flowRead:()=>structuredClone(flowDraft),
    flowWrite(value){flowDraft=validFlow(value);save();changedCase();},
    flowBuild(cfg){
      const B=BuildingPlan, old=p.buildings?.find(b=>b.id===cfg.id);
      const b=old?M.copy(old):B.create(cfg.name);
      Object.assign(b,cfg.settings,{name:cfg.name,shape:cfg.shape,job:cfg.job,cut:0});
      b.sides=B.fromPoints(B.outline(cfg.shape,cfg.length,cfg.depth,cfg.notchWidth,cfg.notchDepth),old?.sides);
      b.sides.forEach((s,i)=>Object.assign(s,cfg.sides[i]));
      if(b.sides.some(s=>!Number.isFinite(s.ground)||s.ground < -100||s.ground > 100||Math.abs(s.ground*100-Math.round(s.ground*100))>1e-7))throw new Error('Terrænkoter skal være mellem −100 og 100 m i hele centimeter.');
      const error=B.problem(b);if(error)throw new Error(error);
      // Validate before committing so a failed proposal cannot replace the saved one.
      const next=M.copy(p);next.system=cfg.system;
      if(next.buildings?.length && next.system!==p.system)throw new Error('Systemet kan ikke ændres på en sag med eksisterende bygninger. Brug en ny sag.');
      B.apply(next,[...(next.buildings||[]).filter(x=>x.id!==b.id),b]);
      if(old)flowReconcile(next,old,b);
      return flowCommit(next,b);
    },
    flowView(view,side,focus){
      if(focus&&!previewOrigin){
        // The native frame handles keyboard history even while previewing.
        // Keep both stacks with the real project until the preview closes.
        previewOrigin={project:p,undo,redo};
        p=M.copy(p);undo=[];redo=[];
      }
      flowFocus=focus;
      document.body.classList.add('flow-view');
      if(side && p.runs.some(r=>r.id===side))p.selected=side;
      mobileArea='board';panel='build';
      window.caseEngine.openArea(view);
      tool='pan';
      requestAnimationFrame(()=>{if(flowFocus){resetCamera();renderUI();}});
    },
    flowLegacy(){
      if(previewOrigin){
        clearGesture();
        ({project:p,undo,redo}=previewOrigin);
        previewOrigin=null;
        resetCamera();
      }
      flowFocus=null;document.body.classList.remove('flow-view');
    },
  });
