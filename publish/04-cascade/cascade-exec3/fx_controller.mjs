// One shared controller per document. All GPU effects must acquire here.
const modes = new Set(["MAX","BALANCED","ECO"]);

export function chooseTier({requested="BALANCED",motionReduced=false,deviceMemory,webgl=false}={}) {
  if (!modes.has(requested)) throw new TypeError("invalid quality tier");
  if (requested === "ECO" || motionReduced || !webgl || (Number.isFinite(deviceMemory) && deviceMemory <= 2)) return "ECO";
  if (requested === "MAX" && (!Number.isFinite(deviceMemory) || deviceMemory < 8)) return "BALANCED";
  return requested;
}

export function createFxController({document,requestFrame,cancelFrame,observe}) {
  let owner = null, scheduled = null, visible = false, disposed = false;

  function stopFrame() {
    if (scheduled !== null) cancelFrame(scheduled);
    scheduled = null;
  }

  function adjust() {
    if (!owner || disposed || document.hidden || !visible) { stopFrame(); return; }
    if (scheduled !== null) return;
    const lease = owner;
    scheduled = requestFrame(time => {
      if (lease !== owner || disposed) return;
      scheduled = null;
      if (document.hidden || !visible) return;
      try { lease.render(time); } catch (error) { lease.release(); throw error; }
      adjust();
    });
  }

  function acquire({element,tier,create,render,destroy}) {
    if (disposed || owner || tier === "ECO") return null;
    if (!modes.has(tier) || !element || ![create,render,destroy].every(f=>typeof f==="function")) {
      throw new TypeError("invalid effect");
    }
    const lease={instance:null,render:time=>render(lease.instance,time),disconnect:()=>{},release};
    function release() {
      if (owner !== lease) return;
      owner = null;
      visible = false;
      stopFrame();
      try { lease.disconnect(); } finally { if (lease.instance !== null) destroy(lease.instance); }
    }
    owner = lease;
    try {
      lease.instance = create(element);
      if (lease.instance == null) { owner=null; return null; }
      lease.disconnect = observe(element, inView => {
        if (owner !== lease) return;
        visible = Boolean(inView);
        adjust();
      });
      return Object.freeze({release});
    } catch (error) { release(); throw error; }
  }

  function dispose() {
    if (disposed) return;
    disposed = true;
    document.removeEventListener("visibilitychange",adjust);
    if (owner) owner.release();
  }

  document.addEventListener("visibilitychange",adjust);
  return Object.freeze({acquire,dispose});
}
