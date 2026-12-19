// The caller supplies live preview options. Printable drawings never use this overlay.
function drawRegisteredParts(r,q,positions,opts,view,line,markers){
  r.bays.forEach((bay,bi)=>{
    const start=positions[bi],end=positions[bi+1],mid=(start+end)/2;
    for(const [li,y] of bay.ys.entries()){
      if(opts.layer!=null&&opts.layer!==li)continue;
      const rule=bay.parts?.[li],symbols=registeredSymbols(rule);
      if(!symbols.length)continue;
      const lower=bay.ys[li-1]??r.plan.base;
      if(view!=='plan'&&symbols.some(s=>s.key==='diagonal')){
        line(q(start,0,lower+.08),q(end,0,y-.06),partSymbols.diagonal.color,2.4,[4,3]);
      }
      if(view!=='front'){
        for(const a of rule.added){
          const key=partSymbol(a);
          if(!['consoleIn','consoleOut'].includes(key)||!a.consoleMm)continue;
          const inward=key==='consoleIn',edge=inward?r.width:0;
          const tip=edge+(inward?1:-1)*a.consoleMm/1000;
          line(q(start,edge,y),q(start,tip,y),partSymbols[key].color,2);
          line(q(end,edge,y),q(end,tip,y),partSymbols[key].color,2);
          line(q(start,tip,y),q(end,tip,y),partSymbols[key].color,2);
        }
      }
      const point=q(mid,view==='front'?0:r.width/2,y);
      markers.push({symbols,point,selected:opts.flowFocus.rid===r.id&&opts.flowFocus.bi===bi&&opts.flowFocus.li===li});
    }
  });
}

const partMarkerObstacles=new WeakMap();
function reservePartMarkerSpace(ctx,[x,y],w,h,angle){
  const boxes=partMarkerObstacles.get(ctx);
  if(!boxes)return;
  const c=Math.abs(Math.cos(angle)),s=Math.abs(Math.sin(angle));
  const width=w*c+h*s,height=w*s+h*c;
  boxes.push({x:x-width/2,y:y-height/2,width,height});
}

function drawPartMarkers(ctx,markers,w,h,rect,type){
  const boxes=partMarkerObstacles.get(ctx);
  const clamp=(n,min,max)=>Math.max(min,Math.min(n,max));
  markers.sort((a,b)=>Number(b.selected)-Number(a.selected));
  for(const {point,symbols,selected} of markers){
    const widths=symbols.map(s=>22+7*String(s.qty).length);
    const width=widths.reduce((sum,n)=>sum+n,0)+4;
    const x=clamp(point[0]-width/2,2,w-width-2);
    const preferred=clamp(point[1]-24,2,h-22);
    // Keep nearby levels and short bays legible without implying attachment coordinates.
    const fits=y=>y>=2&&y<=h-22&&!boxes.some(b=>
      x<b.x+b.width+2&&x+width+2>b.x&&y<b.y+b.height+2&&y+21>b.y);
    let y;
    for(let offset=0;offset<h;offset+=3){
      y=[preferred-offset,preferred+offset].find(fits);
      if(y!==undefined)break;
    }
    if(y===undefined)continue;
    boxes.push({x,y,width,height:19});
    rect(x,y,width,19,4,'#fff',selected?'#075b87':'#718a90');
    let left=x+3;
    symbols.forEach(({key,qty},i)=>{
      const {color,path}=partSymbols[key];
      ctx.save();ctx.translate(left,y+2);ctx.strokeStyle=color;ctx.lineWidth=1.7;
      ctx.stroke(new Path2D(path));ctx.restore();
      type(String(qty),left+18,y+10,11,color,'left',650);
      left+=widths[i];
    });
  }
}
