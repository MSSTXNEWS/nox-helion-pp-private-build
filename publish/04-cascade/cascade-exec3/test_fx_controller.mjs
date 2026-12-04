import {chooseTier,createFxController} from "./fx_controller.mjs";
import assert from "node:assert/strict";
assert.equal(chooseTier({requested:"MAX",deviceMemory:2,webgl:true}),"ECO");
assert.equal(chooseTier({requested:"MAX",motionReduced:true,deviceMemory:16,webgl:true}),"ECO");
assert.equal(chooseTier({requested:"MAX",deviceMemory:4,webgl:true}),"BALANCED");
assert.equal(chooseTier({requested:"MAX",deviceMemory:16,webgl:true}),"MAX");
let visibility,frames=new Map(),seq=0,observer,created=0,destroyed=0,disconnected=0,rendered=0;
const document={hidden:false,
  addEventListener:(key,fn)=>{ assert.equal(key,"visibilitychange"); visibility=fn; },
  removeEventListener:(key,fn)=>{ assert.equal(fn,visibility); visibility=null; }
};
const fx=createFxController({document,requestFrame:fn=>{frames.set(++seq,fn); return seq;},
  cancelFrame:i=>frames.delete(i),observe:(_node,cb)=>{observer=cb; return ()=>{disconnected++;};}});
const entry={element:{},tier:"MAX",create:()=>{created++; return {};},
  render:()=>{rendered++;},destroy:()=>{destroyed++;}};
assert.equal(fx.acquire({...entry,tier:"ECO"}),null);
const first=fx.acquire(entry);
assert.equal(fx.acquire(entry),null);
assert.equal(created,1);
assert.equal(frames.size,0);
observer(true);
assert.equal(frames.size,1);
let [i,fn]=frames.entries().next().value;
frames.delete(i); fn(1);
assert.equal(rendered,1);
assert.equal(frames.size,1);
document.hidden=true; visibility();
assert.equal(frames.size,0);
document.hidden=false; visibility();
assert.equal(frames.size,1);
observer(false);
assert.equal(frames.size,0);
let stale=observer;
first.release(); first.release();
assert.equal(destroyed,1);
assert.equal(disconnected,1);
fx.acquire(entry);
stale(true);
assert.equal(frames.size,0);
observer(true);
assert.equal(frames.size,1);
fx.dispose();
assert.equal(frames.size,0);
assert.equal(destroyed,2);
assert.equal(disconnected,2);
assert.equal(visibility,null);
assert.equal(fx.acquire(entry),null);
console.log("PASS: quality tier, single context ownership, off-screen/hidden pause and route disposal");
