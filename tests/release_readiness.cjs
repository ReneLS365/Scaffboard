// Reproduce a controller update reaching the page before registration.active catches up.
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict')
const script = fs.readFileSync(process.argv[2] + '/install.js', 'utf8')
const version = fs.readFileSync(process.argv[2] + '/sw.js', 'utf8').match(/skitsebraet-flow-\d+/)[0]
const status = {textContent:'Klargør offlinebrug …'}
const callbacks = {}, timers = new Map()
const reg = {active:null}
let lost=false
const worker = {
  state:'activated',
  postMessage({type}) {
    if(type==="offline-readiness"&&!lost){lost=true;return}
    queueMicrotask(()=>callbacks.message({source:this, data:{type,version:version}}))
  }
}
const workers = {
  ready:Promise.resolve(reg), controller:null, register:async()=>reg,
  addEventListener(name,fn){callbacks[name]=fn}
}
vm.runInNewContext(script,{
  window:{addEventListener(){}}, navigator:{serviceWorker:workers},
  document:{
    getElementById(id){return id==='offlineState'?status:{addEventListener(){}}},
    querySelector(){return {content:version}}
  },
  setTimeout(fn){timers.set(fn,fn);return fn}, clearTimeout(id){timers.delete(id)}
})
const tick=()=>new Promise(resolve=>setImmediate(resolve))
async function test(){
  await tick()
  workers.controller=worker
  callbacks.controllerchange()
  await tick()
  assert.notEqual(status.textContent,'Klar til offlinebrug')
  reg.active=worker
  for(const fn of [...timers.values()]){timers.delete(fn);fn()}
  await tick()
  assert.equal(lost,true)
  assert.notEqual(status.textContent,"Klar til offlinebrug")
  for(const fn of [...timers.values()]){timers.delete(fn);fn()}
  await tick()
  assert.equal(status.textContent,'Klar til offlinebrug')
  assert.equal(timers.size,0)
  console.log('PASS lost reply and delayed active registration: ready only after matching controller and version')
}
test().catch(error=>{console.error(error);process.exitCode=1})
