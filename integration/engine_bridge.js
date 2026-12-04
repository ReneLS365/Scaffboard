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
  window.caseEngine={
    validateCase, validateCaseProject, snapshot, loadCase,
    active:()=>M.copy(p),
    create(){ if(!caseRecords.has(prefix+p.id)) save(); },
    add(plan){
      const other=caseRecords.get(prefix+plan.id);
      if(other) {openProject(JSON.parse(other),true);return;}
      openProject(validateCaseProject(plan));
    },
    busy:()=>!!document.querySelector('dialog[open]') || desk.busy() || !!interaction || !!draft,
    status(label){$('saveState').textContent=label;},
    sheet:()=>exportSheet()
  };
