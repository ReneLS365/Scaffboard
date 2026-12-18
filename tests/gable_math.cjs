const assert=require('node:assert/strict')
const source=require('fs').readFileSync('integration/flow/gable.js','utf8')
const check=Function(source.split('const gableLabels')[0]+';return compareGable')()
const row=(x,end,y,z=y)=>({x,end,y,z})
for(const h of [7.5,8.25]){
 const roof=[[0,4],[3,h],[8,4]]
 const result=check(roof,[row(0,3,4,h+1),row(3,8,h+1)])
 assert.deepEqual(result.map(a=>[a.x,a.end,a.status]),[[0,3,'low'],[3,8,'ok']])
 assert.equal(result[0].z,h+1)
 assert.equal(check(roof,[row(0,8,h+1)]).every(t=>t.status==='ok'),true)
}
const out=check([[0,4],[2,6],[4,5],[6,7],[8,4]],[row(0,3,6),row(4,8,7)])
assert.deepEqual(out.filter(t=>t.status==='gap').map(t=>[t.x,t.end]),[[3,4]])
assert.deepEqual(out.filter(t=>t.status==='low').map(t=>[t.x,t.end]),[[1,2],[2,3],[5,6],[6,6+2/3]])
assert.equal(check([[0,1],[1,2]],[row(0,1,NaN)])[0].status,'missing')
console.log('PASS 8.50 and 9.25, slopes, ridge contact, crossings, roof breaks and opening 3–4 m')
