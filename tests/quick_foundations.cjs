const assert = require('node:assert/strict')
const { readFileSync } = require('node:fs')
const source = name => readFileSync('integration/flow/' + name + '.js', 'utf8')
const host = { caseEngine: {} }
const pair = Function('window', source('quick-foundations') + '\n' + source('quick-case') +
  '\nreturn (key, target) => {const foot=quickSpindles.find(f=>f.type===key); return quickFootPairFit(0,0,foot,foot,target)}')(host)
const { quickStartSuggestions: suggest, quickStartVariants, quickStartChoices } = host.caseEngine
const row = (id, innerGroundMm=0, outerGroundMm=innerGroundMm) => ({id, innerGroundMm, outerGroundMm})
const site = (rows, overrides={}) => ({deckMm:1300, padMm:10, allowedKeys:['66-15'], rows, ...overrides})
const best = (rows, overrides) => suggest(site(rows, overrides)).rows[0].recommended

// Independent 6A keys and heights. Use each alone and inspect the actual foot heights.
const keys = [
  ['66-15','66','66-0'], ['80-15','80-25','80'], ['100-15','100-25','100-0'],
  ['150-15','150-25','150-0'], ['200-15','200-25','200-0']
]
const expectedKeys = keys.flat()
assert.deepEqual([...quickStartChoices().keys()], expectedKeys)
assert.deepEqual(quickStartVariants().map(f=>f.key),expectedKeys)
for (const [i, nominal] of [660,800,1000,1500,2000].entries()) {
  for (const [j, insert] of [150,250,0].entries()) {
    const key=keys[i][j], built=nominal+insert
    const f=quickStartVariants().find(f=>f.key===key)
    assert.deepEqual([f.nominalMm,f.insertMm,f.buildMm], [nominal,insert,built])
    const match=best([row('a')],{allowedKeys:[key],deckMm:built+310})
    assert.deepEqual([match.variantKey,match.deckMm,match.inner.heightMm,match.outer.heightMm],
      [key,built+310,300,300])
  }
}
console.log('PASS 15 variants; 2 m builds 2000/2150/2250 mm; original 12 keys retained')

// Four hand calculations for 810 mm frame plus 10 mm pad, with both legs on one deck.
for (const [outer,goal,expected] of [
  [0,1300,[1300,0,'normal',480,'normal',480]],
  [-300,1300,[1300,0,'normal',480,'long',780]],
  [0,910,[920,10,'normal',100,'normal',100]],
  [-1100,1300,null]
]) {
  const input=site([row('A',0,outer)],{deckMm:goal})
  const original=structuredClone(input)
  const result=suggest(input)
  const r=result.rows[0], f=r.recommended
  const actual=f && [f.deckMm,f.deltaMm,f.inner.type,f.inner.heightMm,f.outer.type,f.outer.heightMm]
  assert.deepEqual(actual,expected)
  const status=expected===null?'no-common-height':expected[1]?'deviation':'exact'
  assert.deepEqual([r.status,r.candidates[0].status,r.issues,result.issues],[status,status,[],[]])
  assert.deepEqual(input,original)
  console.log('PASS ground 0/'+outer+' target '+goal+' mm:',actual??r.status)
}

// Inspect each foot independently too: inside the overlap the public recommendation
// deliberately hides the long foot, including its lower limit of exactly 400 mm.
for (const [type,min,max] of [['normal',100,500],['long',400,1000]]) {
  for (const target of [min-1,min,min+1,max-1,max,max+1]) {
    const expected=Math.min(max,Math.max(min,target)), f=pair(type,target)
    assert.deepEqual([f.deckMm,f.deltaMm,f.inner.heightMm,f.outer.heightMm],
      [expected,expected-target,expected,expected])
  }
}
for (const [extension,type] of [[100,'normal'],[400,'normal'],[500,'normal'],[501,'long'],[1000,'long']]) {
  const f=best([row('flat')],{padMm:0,deckMm:810+extension})
  assert.deepEqual([f.inner.type,f.outer.type,f.inner.heightMm,f.deltaMm],[type,type,extension,0])
}
const high=best([row('flat')],{padMm:0,deckMm:1815})
assert.deepEqual([high.deckMm,high.deltaMm,high.outer.heightMm],[1810,-5,1000])
const boundary=best([row('edge',0,-900)],{padMm:0,deckMm:910})
assert.deepEqual([boundary.deltaMm,boundary.inner.heightMm,boundary.outer.heightMm],[0,100,1000])
assert.equal(best([row('edge',0,-901)]),null)
const mirrored=best([row('mirror',-300,0)])
assert.deepEqual([mirrored.inner.type,mirrored.outer.type],['long','normal'])
console.log('PASS inclusive ranges, both signs, explicit zero pad, one shared elevation at the limit')

const allowedKeys=['66-15','80-15','80-25']
const A=row('either'), B=row('prefer80',-100), C=row('prefer66',300)
function choices(rows, keys=allowedKeys) {
  const result=suggest(site(rows,{allowedKeys:keys}))
  return Object.fromEntries(result.rows.map(r=>[r.id,r.recommended.variantKey]))
}
assert.equal(choices([A]).either,'66-15')
assert.deepEqual(choices([A,B]),{either:'80-15',prefer80:'80-15'})
// Both 80 inserts fit A and B. C restores a 2:2 height vote. B's exact
// 66/15 with two long feet must neither vote for 66 nor be chosen for B.
const tied=choices([A,B,C])
assert.deepEqual(tied,{either:'66-15',prefer80:'80-15',prefer66:'66-15'})
assert.deepEqual(choices([C,B,A],allowedKeys.toReversed()),tied)
const crowded=[...Array.from({length:5},(_,i)=>row('C'+i,300)),B,row('deep',-610)]
const deep=suggest(site(crowded,{allowedKeys})).rows.at(-1)
assert.equal(deep.recommended.status,'exact')
assert.equal(deep.recommended.variantKey,'80-15')
assert.equal(deep.candidates.find(c=>c.variantKey==='66-15').status,'deviation')
assert.equal(choices(crowded).prefer80,'80-15')
// Different inserts contribute to the same nominal height's coverage.
assert.deepEqual(choices([row('A',190),row('B',-210)]),{A:'80-15',B:'80-25'})
// In the gap between these two frames, closeness wins before foot type.
const gap={allowedKeys:['66-0','200-0'],padMm:0}
for(const [goal,key,delta,longs] of [[1660,'66-0',0,2],[1700,'66-0',-40,2],[1880,'200-0',220,0]]){
  const f=best([row('gap')],{...gap,deckMm:goal})
  assert.deepEqual([f.variantKey,f.deltaMm,f.longFeet],[key,delta,longs])
}
console.log('PASS exact and fewest long feet before coverage, one vote per height per row, deterministic ties')

const bad=suggest(site([row('ok'),{id:'inner',outerGroundMm:0},row('outer',0,1.5)]))
assert.deepEqual(bad.issues,[])
assert.deepEqual(bad.rows.map(r=>[r.status,r.issues]),[
  ['exact',[]],['input-error',[{field:'innerGroundMm',reason:'missing'}]],
  ['input-error',[{field:'outerGroundMm',reason:'invalid'}]]])
for (const [field,value,reason] of [['padMm',null,'missing'],['padMm',-1,'invalid'],
  ['deckMm',undefined,'missing'],['deckMm','0','invalid'],['allowedKeys',['unknown'],'invalid']]) {
  const result=suggest(site([row('ok')],{[field]:value}))
  assert.deepEqual(result.issues,[{field,reason}])
  assert.deepEqual(result.rows[0],{id:'ok',status:'input-error',issues:[],candidates:[],recommended:null})
}
console.log('PASS missing/invalid side and row measurements distinguished from disjoint intervals')

// New-side baseline. Test the pad exactly once on both legs, for each key.
for (const [i,nominal] of [660,800,1000,1500,2000].entries()) {
  for (const [j,insert] of [150,250,0].entries()) {
    const key=keys[i][j], base=nominal+insert+40
    for (const [extension,expected,type] of [
      [99,100,'normal'],[100,100,'normal'],[399,399,'normal'],[400,400,'normal'],
      [500,500,'normal'],[501,501,'long'],[1000,1000,'long'],[1001,1000,'long']
    ]) {
      const match=best([row('a')],{padMm:40,allowedKeys:[key],deckMm:base+extension})
      assert.deepEqual([match.variantKey,match.deckMm,match.deltaMm],[key,base+expected,expected-extension])
      for (const leg of [match.inner,match.outer]) assert.deepEqual(leg,{type,heightMm:expected})
    }
  }
}
const fixed=best([row('slope',0,-300)],{padMm:40})
assert.deepEqual([fixed.inner,fixed.outer],[{type:'normal',heightMm:450},{type:'long',heightMm:750}])
const flatRows=Array.from({length:6},(_,i)=>row('row'+i))
for (const [goal,elevation,key,setting] of [[1300,1300,'66-15',450],[790,800,'66-0',100]]) {
  const input=site(flatRows,{padMm:40,deckMm:goal,allowedKeys:expectedKeys})
  for (const {recommended:r} of suggest(input).rows) {
    assert.deepEqual([r.variantKey,r.deckMm,r.deltaMm,r.longFeet,r.inner.heightMm,r.outer.heightMm],
      [key,elevation,elevation-goal,0,setting,setting])
  }
  assert.equal(input.deckMm,goal)
}
console.log('PASS 40 mm pad, 120 single-variant boundaries, 450/750 mm, six automatic rows and +10 mm reference')
