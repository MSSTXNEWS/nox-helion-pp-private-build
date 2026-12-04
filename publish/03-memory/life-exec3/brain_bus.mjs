/** Staged DES-BRAIN-001: normalized UI events, never synthetic health. */
const kinds = new Set("turn.start turn.step turn.answer turn.done turn.hold council.wave council.claim council.answer council.done mem.recall mem.sleep health.sample self.state".split(" "));
const states = new Set("running done stopped hold failed degraded idle ready unknown owner_paused".split(" "));
const id = x => typeof x === "string" && /^[\w.:-]{1,128}$/.test(x) ? x : null;
const int = x => Number.isSafeInteger(x) && x >= 0 ? x : null;
export function createBrainBus({clock=Date.now, ttl=15000, capacity=2048}={}) {
  if (!Number.isSafeInteger(ttl) || ttl < 1 || !Number.isSafeInteger(capacity) || capacity < 1 || capacity > 10000) throw new RangeError();
  const recent=new Set(), listeners=new Set();
  let health=null, link="offline";
  const view=()=>{
    const fresh=health && clock()-health.observed_at < ttl;
    return {link, health:fresh ? health : null, health_state:fresh ? "fresh" : health ? "stale" : "unknown"};
  };
  const emit=e=>{for(const fn of [...listeners]) {try {fn(e,view());} catch {}}};
  return {
    subscribe(fn){if(typeof fn!=="function") throw new TypeError(); listeners.add(fn); return ()=>listeners.delete(fn);},
    setLink(next){if(!["connected","reconnecting","offline"].includes(next)) throw new TypeError(); if (next!==link){link=next;emit(null);}},
    ingest(raw){
      if(!raw || !kinds.has(raw.type)) return false;
      const event_id=id(raw.event_id), observed_at=int(raw.observed_at);
      if(!event_id || recent.has(event_id) || observed_at===null || observed_at>clock()) return false;
      const e=Object.freeze({type:raw.type,event_id,observed_at,sequence:int(raw.sequence),
        model_id:id(raw.model_id),wave_id:id(raw.wave_id),claim_id:id(raw.claim_id),state:states.has(raw.state)?raw.state:null});
      recent.add(event_id); if(recent.size>capacity) recent.delete(recent.values().next().value);
      if(e.type==="health.sample" && (!health || health.observed_at<e.observed_at)) health=e;
      emit(e); return true;
    },
    view
  };
}
