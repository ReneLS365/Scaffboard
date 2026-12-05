  const draftPrefix = 'stilladsskitse.v2.maalekladder.';
  function validateCaseProject(data) {
    // Restore in the native model before any imported values reach the editor DOM.
    const copy = structuredClone(data);
    const project = planner.restore(copy);
    if (!project) throw new Error('Ugyldig StilladsSkitse-fagplan');
    return project;
  }
  function validateCase(s) {
    if (!s || s.version !== 1 || !Array.isArray(s.projects) || !s.projects.length) throw new Error('Ugyldig sag');
    const projects = s.projects.map(validateCaseProject);
    const ids = new Set(projects.map(plan=>plan.id));
    if (ids.size !== projects.length || !ids.has(s.active)) throw new Error('Ugyldigt plan-ID');
    const drafts = [];
    for (const entry of s.drafts ?? []) {
      if (!ids.has(entry.planId) || !Array.isArray(entry.items) || entry.items.some(w =>
        !w?.b || typeof w.b.id!=='string' || typeof w.b.name!=='string' || !Array.isArray(w.b.sides) ||
        !w.b.sides.length || !w.dims || typeof w.dims!=='object' || !Number.isInteger(w.step))) throw new Error('Ugyldig målkladde');
      drafts.push(structuredClone(entry));
    }
    const prefs={};
    for (const [k,v] of Object.entries(s.prefs || {})) if (typeof defaults[k]===typeof v) prefs[k]=v;
    return {version:1,active:s.active,projects,drafts,prefs};
  }
  function snapshot() {
    const projects = [...caseRecords].filter(([key])=>key.startsWith(prefix)).map(([,raw])=>JSON.parse(raw));
    if (!projects.length) return null;
    return {version:1, active:p.id, projects, prefs:{...preferences}, drafts:projects.flatMap(plan=>{
      const raw=caseRecords.get(draftPrefix+plan.id);
      return raw?[{planId:plan.id,items:JSON.parse(raw)}]:[];
    })};
  }
  function loadCase(s) {
    caseRecords.clear();ramProjects.clear();unsaved.clear();undo=[];redo=[];
    for (const plan of s.projects) caseRecords.set(prefix+plan.id,JSON.stringify(plan));
    for (const d of s.drafts) caseRecords.set(draftPrefix+d.planId,JSON.stringify(d.items));
    caseRecords.set(activeKey,s.active);
    caseRecords.set(prefKey,JSON.stringify(s.prefs));
    preferences={...defaults,...s.prefs};boot();
    clearGesture();selectedMark=null;panel=p.buildings?.length?'house':'build';
    resetCamera();renderUI();
  }
  // Coordinates use the native 2D projections. The host applies the paper scale once.
  function sectionLines(plan, view, runId) {
    const lines=[];
    function path(points) {
      for(let i=1;i<points.length;i++) lines.push([points[i-1],points[i]]);
    }
    const runs=view==='front'?plan.runs.filter(r=>r.id===runId):plan.runs;
    for(const run of runs){
      const q=(s,d=0,h=0)=>D.project(view,run,s,d,h);
      let start=0;
      for(const bay of run.bays){
        const end=start+bay.length;
        if(view==='plan') path([q(start),q(end),q(end,run.width),q(start,run.width),q(start)]);
        else {
          const base=run.plan?.base ?? 0;
          const levels=bay.ys ?? run.stack?.ys ?? Array.from({length:run.levels},(_,i)=>(i+1)*run.rise);
          const top=levels.at(-1) ?? base;
          path([q(start,0,base),q(start,0,top)]);
          path([q(end,0,base),q(end,0,top)]);
          for(const y of levels) path([q(start,0,y),q(end,0,y)]);
        }
        start=end;
      }
    }
    return lines;
  }
  window.caseEngine={
    validateCase, validateCaseProject, snapshot, loadCase, sectionLines,
    openArea(area) {
      switch (area) {
        case 'house': planner.action('quickHouse'); break;
        case 'plan': desk.handle('cam-top'); break;
        case 'front': if (p.runs.length) planner.action('facade', {id:run().id,bid:run().buildingId}); break;
        case 'iso': desk.handle('cam-free'); break;
        case 'pack': mobileNav('pack'); break;
      }
    },
    active:()=>M.copy(p),
    create(){ if(!caseRecords.has(prefix+p.id)) save(); },
    add(plan){
      const other=caseRecords.get(prefix+plan.id);
      if(other) {
        if(plan.id!==p.id) openProject(JSON.parse(other),true);
        return;
      }
      openProject(validateCaseProject(plan));
    },
    busy:()=>!!document.querySelector('dialog[open]') || desk.busy() || !!interaction || !!draft,
    status(label){$('saveState').textContent=label;},
    sheet:()=>exportSheet()
  };
