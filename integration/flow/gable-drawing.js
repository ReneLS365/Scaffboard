    if(opts.flowFocus?.gables&&p.view!=='plan')for(const r of runs){
      const m=opts.flowFocus.gables.find(g=>g.id===r.id);
      if(!m)continue;
      const at=(x,y,d=m.depth)=>screen(project(p.view,r,x-r.plan.start,d,y,p.orbit,p.pitch));
      if(m.error){if(r.id===p.selected)PlanDrawing.tag(ctx,'Mangler mål', [w/2,36],{ink:'#a22'});continue;}
      for(let j=1;j<m.profile.length;j++){
        line(at(...m.profile[j-1]),at(...m.profile[j]),'#834324',3);
      }
      for(const f of m.bays){
        if(f.open||![f.y,f.z].every(Number.isFinite))continue;
        line(at(f.x,f.y,0),at(f.end,f.z,0),'#1356b2',4);
        const prev=m.bays[f.index-1];
        if(prev&&!prev.open&&Number.isFinite(prev.z))line(at(f.x,prev.z,0),at(f.x,f.y,0),'#1356b2',2);
      }
      for(const t of m.spans){
        const a=at(t.x,t.y),b=at(t.end,t.z);
        line(a,b,t.color,3,[6,3]);
        if(t.status!=='ok')line([a[0],a[1]-4],[b[0],b[1]-4],t.color,2);
      }
      if(p.view==='front'){
        const peak=m.profile.reduce((a,b)=>a[1]>b[1]?a:b);
        const v=at(peak[0],peak[1]+1);
        PlanDrawing.tag(ctx,'Mål '+M.m(peak[1]+1),[v[0],v[1]-14],{ink:'#064c42',fill:'#fff'});
      }
    }
