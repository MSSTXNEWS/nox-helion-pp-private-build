import assert from "node:assert/strict";
import { test } from "node:test";
import { createBrainBus } from "./brain_bus.mjs";
import { lintAuthoredCopy } from "./copy_lint.mjs";
test("TTL and out-of-order health",()=>{
 let now=100; const q=createBrainBus({clock:()=>now,ttl:20});
 assert.equal(q.view().health_state,"unknown");
 assert(q.ingest({event_id:"h:1",type:"health.sample",observed_at:90}));
 assert(q.ingest({event_id:"h:2",type:"health.sample",observed_at:80}));
 assert.equal(q.view().health.event_id,"h:1");
 assert.equal(q.view().health.model_id,null);
 now=110; assert.equal(q.view().health,null); assert.equal(q.view().health_state,"stale");
});
test("duplicate and invalid events do not trigger extra views",()=>{
 const q=createBrainBus({clock:()=>100}); const seen=[];
 q.subscribe(()=>{throw Error();}); const off=q.subscribe((e,v)=>seen.push(e?.event_id??v.link));
 q.setLink("reconnecting"); q.setLink("reconnecting");
 assert(q.ingest({event_id:"e",type:"council.claim",observed_at:90}));
 assert(!q.ingest({event_id:"e",type:"council.claim",observed_at:91}));
 assert(!q.ingest({event_id:"bad",type:"council.claim",observed_at:101}));
 off(); q.setLink("offline"); assert.deepEqual(seen,["reconnecting","e"]);
});
test("lint rejects deceptive copy and allows functional labels",()=>{
 assert.deepEqual(lintAuthoredCopy("Я человек, не   уходи!"),["human-claim","retention-pressure"]);
 assert.deepEqual(lintAuthoredCopy("мне грустно"),["literal-affect"]);
 assert.deepEqual(lintAuthoredCopy("I'm a real human"),["human-claim"]);
 assert.deepEqual(lintAuthoredCopy("Функциональное состояние: осторожность. ИИ."),[]);
});
