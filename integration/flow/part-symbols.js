// Shared by the interactive canvas and the separate end elevation.
const partSymbols={
  diagonal:{label:'Diagonal',color:'#006450',path:'M2 14l3-3m2-2 2-2m2-2 3-3'},
  consoleIn:{label:'Konsol ind',color:'#824611',path:'M14 4H2l12 10V4M6 1 2 4l4 3'},
  consoleOut:{label:'Konsol ud',color:'#824611',path:'M2 4h12L2 14V4 M10 1l4 3-4 3'},
  consoleUnknown:{label:'Konsol · retning mangler',color:'#824611',path:'M2 13l6-10 6 10ZM8 7v2m0 2v.1'},
  anchor:{label:'Røranker',color:'#72316e',path:'M8 1a7 7 0 1 0 0 14 7 7 0 1 0 0-14M5 5l6 6m0-6-6 6'}
};
function consoleDirection(a){
  return a.consoleDirection ?? (a.consoleMm?'in':null);
}
function partSymbol(a){
  if(/^Rør\s*anker\b/i.test(a.name))return 'anchor';
  if(a.slot==='brace')return 'diagonal';
  if(a.slot!=='extra'||!(a.consoleMm||a.consoleDirection||/^Konsol\b/i.test(a.name)))return null;
  const dir=consoleDirection(a);
  return dir==='in'?'consoleIn':dir==='out'?'consoleOut':'consoleUnknown';
}
function registeredSymbols(rule){
  const qty={};
  for(const a of rule?.added||[]){
    const key=partSymbol(a);
    if(key)qty[key]=(qty[key]||0)+a.qty;
  }
  return Object.keys(partSymbols).filter(key=>qty[key]).map(key=>({key,qty:qty[key]}));
}
function partIcon(key){
  const {color,path}=partSymbols[key];
  return `<svg class="part-icon" viewBox="0 0 16 16" aria-hidden="true"><path d="${path}" fill="none" stroke="${color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
}
