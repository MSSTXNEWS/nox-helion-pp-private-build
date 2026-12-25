var bt = Object.defineProperty;
var j = (r) => {
  throw TypeError(r);
};
var xt = (r, t, e) => t in r ? bt(r, t, { enumerable: !0, configurable: !0, writable: !0, value: e }) : r[t] = e;
var c = (r, t, e) => xt(r, typeof t != "symbol" ? t + "" : t, e), H = (r, t, e) => t.has(r) || j("Cannot " + e);
var m = (r, t, e) => (H(r, t, "read from private field"), e ? e.call(r) : t.get(r)), x = (r, t, e) => t.has(r) ? j("Cannot add the same private member more than once") : t instanceof WeakSet ? t.add(r) : t.set(r, e), q = (r, t, e, s) => (H(r, t, "write to private field"), s ? s.call(r, e) : t.set(r, e), e), n = (r, t, e) => (H(r, t, "access private method"), e);
const Pt = `<button
  type="button"
  class="sonner-toast-close"
  aria-label="Close notification"
>
  <svg
    xmlns="http://www.w3.org/2000/svg"
    width="10"
    height="10"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="2"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    focusable="false"
  >
    <path stroke="none" d="M0 0h24v24H0z" fill="none" />
    <path d="M18 6l-12 12" />
    <path d="M6 6l12 12" />
  </svg>
</button>
<div class="sonner-toast-content-container">
  {{ slot }}
  <button type="button" data-sonner-action-button="false"></button>
</div>
`, Tt = `<div data-toast-plain></div>
`, Et = `<div data-toast-description>
  <div data-title></div>
  <div data-description></div>
</div>
`, Rt = `<div data-toast-container-horizontal data-toast-level="success">
  <svg
    xmlns="http://www.w3.org/2000/svg"
    width="20"
    height="20"
    viewBox="0 0 24 24"
    fill="currentColor"
    aria-hidden="true"
    focusable="false"
  >
    <path stroke="none" d="M0 0h24v24H0z" fill="none" />
    <path
      d="M17 3.34a10 10 0 1 1 -14.995 8.984l-.005 -.324l.005 -.324a10 10 0 0 1 14.995 -8.336zm-1.293 5.953a1 1 0 0 0 -1.32 -.083l-.094 .083l-3.293 3.292l-1.293 -1.292l-.094 -.083a1 1 0 0 0 -1.403 1.403l.083 .094l2 2l.094 .083a1 1 0 0 0 1.226 0l.094 -.083l4 -4l.083 -.094a1 1 0 0 0 -.083 -1.32z"
    />
  </svg>
  <div data-toast-level-message></div>
</div>
`, kt = `<div data-toast-container-horizontal data-toast-level="info">
  <svg
    xmlns="http://www.w3.org/2000/svg"
    width="20"
    height="20"
    viewBox="0 0 24 24"
    fill="currentColor"
    aria-hidden="true"
    focusable="false"
  >
    <path stroke="none" d="M0 0h24v24H0z" fill="none" />
    <path
      d="M12 2c5.523 0 10 4.477 10 10a10 10 0 0 1 -19.995 .324l-.005 -.324l.004 -.28c.148 -5.393 4.566 -9.72 9.996 -9.72zm0 9h-1l-.117 .007a1 1 0 0 0 0 1.986l.117 .007v3l.007 .117a1 1 0 0 0 .876 .876l.117 .007h1l.117 -.007a1 1 0 0 0 .876 -.876l.007 -.117l-.007 -.117a1 1 0 0 0 -.764 -.857l-.112 -.02l-.117 -.006v-3l-.007 -.117a1 1 0 0 0 -.876 -.876l-.117 -.007zm.01 -3l-.127 .007a1 1 0 0 0 0 1.986l.117 .007l.127 -.007a1 1 0 0 0 0 -1.986l-.117 -.007z"
    />
  </svg>
  <div data-toast-level-message></div>
</div>
`, Ct = `<div data-toast-container-horizontal data-toast-level="warning">
  <svg
    xmlns="http://www.w3.org/2000/svg"
    width="20"
    height="20"
    viewBox="0 0 24 24"
    fill="currentColor"
    aria-hidden="true"
    focusable="false"
  >
    <path stroke="none" d="M0 0h24v24H0z" fill="none" />
    <path
      d="M12 1.67c.955 0 1.845 .467 2.39 1.247l.105 .16l8.114 13.548a2.914 2.914 0 0 1 -2.307 4.363l-.195 .008h-16.225a2.914 2.914 0 0 1 -2.582 -4.2l.099 -.185l8.11 -13.538a2.914 2.914 0 0 1 2.491 -1.403zm.01 13.33l-.127 .007a1 1 0 0 0 0 1.986l.117 .007l.127 -.007a1 1 0 0 0 0 -1.986l-.117 -.007zm-.01 -7a1 1 0 0 0 -.993 .883l-.007 .117v4l.007 .117a1 1 0 0 0 1.986 0l.007 -.117v-4l-.007 -.117a1 1 0 0 0 -.993 -.883z"
    />
  </svg>
  <div data-toast-level-message></div>
</div>
`, Dt = `<div data-toast-container-horizontal data-toast-level="error">
  <svg
    xmlns="http://www.w3.org/2000/svg"
    width="20"
    height="20"
    viewBox="0 0 24 24"
    fill="currentColor"
    aria-hidden="true"
    focusable="false"
  >
    <path stroke="none" d="M0 0h24v24H0z" fill="none" />
    <path
      d="M17 3.34a10 10 0 1 1 -15 8.66l.005 -.324a10 10 0 0 1 14.995 -8.336m-5 11.66a1 1 0 0 0 -1 1v.01a1 1 0 0 0 2 0v-.01a1 1 0 0 0 -1 -1m0 -7a1 1 0 0 0 -1 1v4a1 1 0 0 0 2 0v-4a1 1 0 0 0 -1 -1"
    />
  </svg>
  <div data-toast-level-message></div>
</div>
`, W = `<div data-toast-container-horizontal>
  <div data-toast-promise-running data-show="true"></div>
  <svg
    xmlns="http://www.w3.org/2000/svg"
    width="20"
    height="20"
    viewBox="0 0 24 24"
    fill="currentColor"
    data-toast-promise-completed
    data-show="false"
    aria-hidden="true"
    focusable="false"
  >
    <path stroke="none" d="M0 0h24v24H0z" fill="none" />
    <path
      d="M17 3.34a10 10 0 1 1 -14.995 8.984l-.005 -.324l.005 -.324a10 10 0 0 1 14.995 -8.336zm-1.293 5.953a1 1 0 0 0 -1.32 -.083l-.094 .083l-3.293 3.292l-1.293 -1.292l-.094 -.083a1 1 0 0 0 -1.403 1.403l.083 .094l2 2l.094 .083a1 1 0 0 0 1.226 0l.094 -.083l4 -4l.083 -.094a1 1 0 0 0 -.083 -1.32z"
    />
  </svg>
  <div data-toast-promise-message></div>
</div>
`;
function Mt(r, t) {
  return r.replace(
    /{{ ?(\w+) ?}}/g,
    (s, i) => t[i] ?? ""
  ).trim();
}
function P(r) {
  return Pt.replace(/{{ ?slot ?}}/g, r.trim());
}
const At = {
  success: Rt,
  info: kt,
  warning: Ct,
  error: Dt
};
function St(r) {
  return Math.min(1, Math.max(0, r));
}
function D(r) {
  console.error("Vanilla Sonner consumer callback failed", r);
}
function zt(r, t) {
  return typeof r == "string" ? { message: r, type: t } : { type: t, ...r };
}
var g, h, y, A, O, J, Z, tt, et, st, it, I, S, E, $;
class Bt {
  constructor(t) {
    x(this, h);
    c(this, "id");
    c(this, "toast");
    c(this, "options");
    c(this, "xPosition", "right");
    c(this, "yPosition", "bottom");
    c(this, "removalTimer", null);
    c(this, "removalDeadline", null);
    c(this, "duration");
    c(this, "remainingTimeToRemove");
    c(this, "pauseReasons", /* @__PURE__ */ new Set());
    c(this, "height", 0);
    c(this, "onUpdate", null);
    c(this, "onRemove", null);
    c(this, "onClose", null);
    c(this, "hidden", !1);
    c(this, "queued", !1);
    c(this, "delayed", !1);
    c(this, "isFront", !1);
    c(this, "index", 0);
    c(this, "canRemove", !0);
    c(this, "closing", !1);
    c(this, "renderGeneration", 0);
    c(this, "mounted", !1);
    c(this, "promiseSettled", !1);
    c(this, "createdAt", Date.now());
    c(this, "closeReason");
    c(this, "closedAt");
    x(this, g, null);
    this.id = t.id ?? `toast-${Math.random().toString(26).substring(4)}-${Date.now()}`, this.options = { ...t, id: this.id }, this.toast = document.createElement("li"), this.toast.id = this.id, this.toast.tabIndex = -1, this.setXPosition(t.xPosition || "right"), this.setYPosition(t.yPosition || "bottom"), this.duration = t.duration ?? 0, this.remainingTimeToRemove = this.duration, n(this, h, it).call(this), this.toast.addEventListener("click", (e) => {
      this.options.closeOnClick && this.options.dismissible !== !1 && !(e.target instanceof Element && e.target.closest("button")) && this.dismiss("click");
    }), n(this, h, O).call(this);
  }
  get element() {
    return this.toast;
  }
  get contentElement() {
    return this.toast.querySelector(
      ".sonner-toast-content-container"
    );
  }
  get state() {
    return this.closing ? "closing" : this.delayed ? "delayed" : this.queued ? "queued" : "visible";
  }
  snapshot() {
    return {
      id: this.id,
      type: this.options.type,
      state: this.state,
      createdAt: this.createdAt,
      ...this.options.message !== void 0 ? { message: this.options.message } : {},
      ...this.options.description !== void 0 ? { description: this.options.description } : {},
      ...this.options.position !== void 0 ? { position: this.options.position } : {},
      ...this.options.progress !== void 0 ? { progress: this.options.progress } : {},
      ...this.closedAt !== void 0 ? { closedAt: this.closedAt } : {},
      ...this.closeReason !== void 0 ? { closeReason: this.closeReason } : {},
      ...this.options.data ? { data: { ...this.options.data } } : {}
    };
  }
  updateHeight() {
    const t = this.contentElement;
    if (!t || !this.mounted) return;
    const e = window.getComputedStyle(this.toast), s = Number.parseFloat(e.paddingTop) + Number.parseFloat(e.paddingBottom) + Number.parseFloat(e.borderTopWidth) + Number.parseFloat(e.borderBottomWidth);
    this.height = t.getBoundingClientRect().height + s;
  }
  update(t, e) {
    var i;
    if (this.closing) return !1;
    const s = !this.canRemove;
    return t.xPosition && this.setXPosition(t.xPosition), t.yPosition && this.setYPosition(t.yPosition), this.options = { ...this.options, ...t, id: this.id }, e && (this.duration = t.duration ?? 0, this.remainingTimeToRemove = this.duration), (e || t.type === "promise" || t.type === "loading") && n(this, h, E).call(this), n(this, h, O).call(this), this.mounted && this.canRemove && (e || s) && this.restartRemoval(), (i = this.onUpdate) == null || i.call(this, this.id), !0;
  }
  setCollapsedHeight(t) {
    this.toast.style.setProperty("--collapsed-height", `${t}px`);
  }
  setFront(t) {
    this.isFront = t, this.toast.dataset.front = t.toString();
  }
  setXPosition(t) {
    this.xPosition = t, this.toast.dataset.xPosition = t;
  }
  setYPosition(t) {
    this.yPosition = t, this.toast.dataset.yPosition = t;
  }
  setIndex(t) {
    this.index = t, this.toast.style.setProperty("--index", String(t));
  }
  show() {
    this.queued = !1, this.delayed = !1, this.toast.dataset.state = "visible", this.toast.dataset.hidden = "false", this.toast.removeAttribute("aria-hidden"), this.toast.inert = !1, this.hidden = !1, this.resumeRemoval("queue");
  }
  hide() {
    this.toast.dataset.hidden = "true", this.toast.setAttribute("aria-hidden", "true"), this.toast.inert = !0, this.hidden = !0;
  }
  setQueued(t) {
    this.queued = t, t ? (this.toast.dataset.state = "queued", this.pauseRemoval("queue"), this.hide()) : this.show();
  }
  setDelayed(t) {
    this.delayed = t, this.toast.dataset.state = t ? "delayed" : "visible";
  }
  setMounted() {
    this.mounted = !0, this.delayed = !1, window.setTimeout(() => {
      this.closing || (this.toast.dataset.mounted = "true");
    }, 10), this.canRemove && n(this, h, S).call(this);
  }
  setSpaceAbove(t) {
    this.element.style.setProperty("--space-above", `${t}px`);
  }
  setExpanded() {
    this.toast.dataset.expanded = "true";
  }
  setCollapsed() {
    this.toast.dataset.expanded = "false";
  }
  setTheme(t) {
    this.toast.dataset.theme = t;
  }
  restartRemoval(t = this.duration) {
    this.duration = t, this.remainingTimeToRemove = t, n(this, h, E).call(this), n(this, h, S).call(this);
  }
  pauseRemoval(t = "manual") {
    return this.pauseReasons.has(t) ? !1 : (this.pauseReasons.add(t), this.removalTimer !== null && this.removalDeadline !== null && (window.clearTimeout(this.removalTimer), this.removalTimer = null, this.remainingTimeToRemove = Math.max(
      0,
      this.removalDeadline - performance.now()
    ), this.removalDeadline = null), !0);
  }
  resumeRemoval(t = "manual") {
    const e = this.pauseReasons.delete(t);
    return this.pauseReasons.size === 0 && this.removalTimer === null && n(this, h, S).call(this), e;
  }
  dismiss(t = "programmatic", e = !1) {
    var s;
    return this.closing || this.options.dismissible === !1 && ["close-button", "action", "swipe", "click", "keyboard"].includes(t) ? !1 : (this.closing = !0, this.closeReason = t, this.closedAt = Date.now(), this.renderGeneration++, this.hide(), this.toast.dataset.state = "closing", n(this, h, E).call(this), (s = this.onClose) == null || s.call(this, this.id, t), e ? n(this, h, $).call(this, t) : window.setTimeout(() => n(this, h, $).call(this, t), 500), !0);
  }
  remove() {
    return this.dismiss("programmatic");
  }
  removeImmediately(t = "programmatic") {
    return this.dismiss(t, !0);
  }
}
g = new WeakMap(), h = new WeakSet(), y = function(t, e = "") {
  const s = this.toast.querySelector(t);
  s && (s.textContent = e);
}, A = function() {
  if (!this.options.description) return;
  const t = this.toast.querySelector(
    "[data-toast-container-horizontal], [data-toast-plain]"
  );
  if (!t) return;
  const e = document.createElement("div");
  e.dataset.sonnerDescription = "", e.textContent = this.options.description, t.insertAdjacentElement("afterend", e);
}, O = function() {
  const t = ++this.renderGeneration;
  switch (this.canRemove = this.options.type !== "promise", this.toast.style.removeProperty("--close-button-display"), this.options.type) {
    case "plain":
      this.toast.innerHTML = P(Tt), n(this, h, y).call(this, "[data-toast-plain]", this.options.message);
      break;
    case "description":
      this.toast.innerHTML = P(Et), n(this, h, y).call(this, "[data-title]", this.options.message), n(this, h, y).call(this, "[data-description]", this.options.description);
      break;
    case "success":
    case "info":
    case "warning":
    case "error":
      this.toast.innerHTML = P(At[this.options.type]), n(this, h, y).call(this, "[data-toast-level-message]", this.options.message), n(this, h, A).call(this);
      break;
    case "loading":
      this.toast.innerHTML = P(W), n(this, h, y).call(this, "[data-toast-promise-message]", this.options.message), n(this, h, A).call(this);
      break;
    case "custom": {
      if (!this.options.template_id)
        throw new Error("Custom toasts require a template_id");
      const e = document.getElementById(this.options.template_id);
      if (!e)
        throw new Error("Template not found: " + this.options.template_id);
      this.toast.innerHTML = P(
        Mt(e.innerHTML, {
          ...this.options.toastData,
          id: this.id
        })
      );
      break;
    }
    case "promise":
      this.toast.innerHTML = P(W), n(this, h, y).call(this, "[data-toast-promise-message]", this.options.message), n(this, h, A).call(this), n(this, h, J).call(this, t);
      break;
  }
  n(this, h, Z).call(this), n(this, h, tt).call(this), n(this, h, et).call(this), n(this, h, st).call(this);
}, J = function(t) {
  const e = this.options.promiseOptions;
  if (!e)
    throw new Error("Promise toasts require promiseOptions");
  const s = (i, o) => {
    if (t !== this.renderGeneration || this.closing) return;
    this.promiseSettled = !0;
    const d = zt(i, o);
    this.update(d, d.duration !== void 0);
  };
  e.promise.then(
    (i) => {
      if (!(t !== this.renderGeneration || this.closing))
        try {
          s(e.successResult(i), "success");
        } catch (o) {
          try {
            s(e.errorResult(o), "error");
          } catch (d) {
            D(d), s({ type: "error", message: "Something went wrong" }, "error");
          }
        }
    },
    (i) => {
      if (!(t !== this.renderGeneration || this.closing))
        try {
          s(e.errorResult(i), "error");
        } catch (o) {
          D(o), s({ type: "error", message: "Something went wrong" }, "error");
        }
    }
  );
}, Z = function() {
  var i, o;
  this.toast.dataset.sonnerToast = "", this.toast.dataset.sonnerPart = "toast", this.toast.dataset.theme = this.options.theme === "dark" ? "dark" : "light", this.toast.dataset.mounted = this.mounted ? "true" : "false", this.toast.dataset.hidden = this.hidden ? "true" : "false", (i = this.toast.dataset).expanded || (i.expanded = "false"), this.toast.dataset.xPosition = this.xPosition, this.toast.dataset.yPosition = this.yPosition, this.toast.dataset.type = this.options.type, this.toast.dataset.richColors = this.options.useRichColors ? "true" : "false", this.toast.dataset.unstyled = this.options.unstyled ? "true" : "false", this.toast.dataset.state = this.state;
  const t = this.options.swipeDirections ?? [], e = t.includes("left") || t.includes("right"), s = t.includes("up") || t.includes("down");
  this.toast.dataset.swipeAxis = e && s ? "both" : e ? "horizontal" : s ? "vertical" : "none", this.toast.setAttribute(
    "role",
    this.options.important ? "alert" : "status"
  ), this.toast.setAttribute(
    "aria-live",
    this.options.important ? "assertive" : "polite"
  ), this.toast.setAttribute("aria-atomic", "true"), (o = this.toast.querySelector(".sonner-toast-content-container")) == null || o.setAttribute("data-sonner-part", "content");
}, tt = function() {
  if (this.options.progress === void 0) {
    this.toast.removeAttribute("data-progress");
    return;
  }
  const t = St(this.options.progress);
  this.options.progress = t, this.toast.dataset.progress = String(t);
  const e = document.createElement("div");
  e.dataset.sonnerProgressTrack = "", e.dataset.sonnerPart = "progress-track", e.setAttribute("role", "progressbar"), e.setAttribute("aria-valuemin", "0"), e.setAttribute("aria-valuemax", "100"), e.setAttribute("aria-valuenow", String(Math.round(t * 100)));
  const s = document.createElement("div");
  s.dataset.sonnerProgressBar = "", s.dataset.sonnerPart = "progress-bar", s.style.setProperty("--progress", String(t)), e.appendChild(s), this.toast.appendChild(e);
}, et = function() {
  const t = this.toast.querySelector(
    ".sonner-toast-close"
  );
  t == null || t.setAttribute("data-sonner-part", "close-button"), !(!this.options.closeButton || this.options.dismissible === !1) && (this.toast.style.setProperty(
    "--close-button-display",
    "var(--close-button-visible-display)"
  ), t == null || t.addEventListener("click", (e) => {
    e.stopPropagation(), this.dismiss("close-button");
  }));
}, st = function() {
  const t = this.toast.querySelector(
    "[data-sonner-action-button]"
  );
  if (t) {
    if (t.dataset.sonnerPart = "action-button", !this.options.action) {
      t.remove();
      return;
    }
    t.dataset.sonnerActionButton = "true", t.textContent = this.options.action.label || "Action", t.addEventListener("click", (e) => {
      var i;
      e.stopPropagation();
      let s;
      try {
        s = (i = this.options.action) == null ? void 0 : i.onClick(this.id);
      } catch (o) {
        D(o);
        return;
      }
      Promise.resolve(s).then((o) => {
        o !== !1 && this.dismiss("action");
      }).catch(D);
    });
  }
}, it = function() {
  this.toast.addEventListener("pointerdown", (e) => {
    var s, i, o;
    this.options.dismissible === !1 || !((s = this.options.swipeDirections) != null && s.length) || e.button !== 0 || e.target instanceof Element && e.target.closest("button") || (q(this, g, {
      x: e.clientX,
      y: e.clientY,
      id: e.pointerId
    }), (o = (i = this.toast).setPointerCapture) == null || o.call(i, e.pointerId), this.toast.dataset.swiping = "true", this.pauseRemoval("swipe"));
  }), this.toast.addEventListener("pointermove", (e) => {
    if (!m(this, g) || e.pointerId !== m(this, g).id)
      return;
    const s = n(this, h, I).call(this, e.clientX - m(this, g).x, e.clientY - m(this, g).y);
    this.toast.style.setProperty("--swipe-x", `${s.x}px`), this.toast.style.setProperty("--swipe-y", `${s.y}px`);
  });
  const t = (e) => {
    if (!m(this, g) || e.pointerId !== m(this, g).id)
      return;
    const s = n(this, h, I).call(this, e.clientX - m(this, g).x, e.clientY - m(this, g).y), i = Math.max(
      0,
      Math.min(1, this.options.swipeThreshold ?? 0.35)
    ), o = this.toast.getBoundingClientRect(), d = Math.abs(s.x) >= o.width * i || Math.abs(s.y) >= o.height * i;
    q(this, g, null), this.toast.dataset.swiping = "false", this.toast.style.removeProperty("--swipe-x"), this.toast.style.removeProperty("--swipe-y"), this.resumeRemoval("swipe"), d && this.dismiss("swipe");
  };
  this.toast.addEventListener("pointerup", t), this.toast.addEventListener("pointercancel", t);
}, I = function(t, e) {
  const s = this.options.swipeDirections ?? [], i = (o) => s.includes(o);
  return {
    x: t < 0 && i("left") || t > 0 && i("right") ? t : 0,
    y: e < 0 && i("up") || e > 0 && i("down") ? e : 0
  };
}, S = function() {
  !this.mounted || !this.canRemove || this.closing || this.pauseReasons.size > 0 || this.duration <= 0 || (n(this, h, E).call(this), this.removalDeadline = performance.now() + this.remainingTimeToRemove, this.removalTimer = window.setTimeout(() => {
    this.removalTimer = null, this.removalDeadline = null, this.dismiss("timeout");
  }, this.remainingTimeToRemove));
}, E = function() {
  this.removalTimer !== null && window.clearTimeout(this.removalTimer), this.removalTimer = null, this.removalDeadline = null;
}, $ = function(t) {
  var e;
  this.element.remove();
  try {
    (e = this.onRemove) == null || e.call(this, this.id, t);
  } finally {
    this.onClose = null, this.onUpdate = null, this.onRemove = null;
  }
};
function M(r) {
  console.error("Vanilla Sonner consumer callback failed", r);
}
function Lt() {
  return `toast-${Math.random().toString(26).substring(4)}-${Date.now()}`;
}
var C, v, a, F, nt, rt, N, z, at, R, dt, X, V, k, Y, ht, _, lt, ct, ut, pt, mt, ft, gt, G, vt, K;
class ot {
  constructor(t = "#sonner-toast-container", e = {}) {
    x(this, a);
    c(this, "toasts", []);
    c(this, "history", []);
    c(this, "container");
    c(this, "config");
    c(this, "maxToasts");
    c(this, "expandedByDefault");
    c(this, "enableCloseButton");
    c(this, "isToastsExpanded");
    c(this, "resizeObserver");
    c(this, "destroyed", !1);
    c(this, "onDestroy", null);
    x(this, C, new AbortController());
    x(this, v, /* @__PURE__ */ new Map());
    if (typeof document > "u")
      throw new Error("Vanilla Sonner toast creation requires a browser DOM.");
    const s = typeof t == "string" ? document.querySelector(t) : t;
    if (!(s instanceof HTMLElement))
      throw new Error(
        `Vanilla Sonner could not find toaster target: ${String(t)}`
      );
    this.container = s, this.config = { ...e, defaults: { ...e.defaults } }, this.maxToasts = n(this, a, X).call(this), this.enableCloseButton = e.closeButton ?? s.getAttribute("close-button") === "true", this.expandedByDefault = e.expanded ?? (e.stack !== void 0 ? e.stack === "expand" : s.getAttribute("expanded") === "true"), this.isToastsExpanded = this.expandedByDefault, this.resizeObserver = new ResizeObserver((i) => {
      let o = !1;
      for (const d of i) {
        const l = this.toasts.find(
          (f) => f.contentElement === d.target
        );
        if (!l) continue;
        const u = l.height;
        l.updateHeight(), o || (o = Math.abs(u - l.height) > 0.5);
      }
      o && this.refresh();
    }), n(this, a, lt).call(this), n(this, a, _).call(this);
  }
  get id() {
    return this.config.id ?? this.container.id;
  }
  get isDarkTheme() {
    const t = this.config.theme ?? this.container.getAttribute("theme");
    return t === "system" ? window.matchMedia("(prefers-color-scheme: dark)").matches : t === "dark";
  }
  get positions() {
    return n(this, a, k).call(this, this.config.position ?? this.container.getAttribute("position") ?? "bottom-right");
  }
  configure(t) {
    n(this, a, K).call(this), this.config = {
      ...this.config,
      ...t,
      defaults: { ...this.config.defaults, ...t.defaults }
    }, this.maxToasts = n(this, a, X).call(this), this.enableCloseButton = t.closeButton ?? this.config.closeButton ?? this.container.getAttribute("close-button") === "true", (t.expanded !== void 0 || t.stack !== void 0) && (this.expandedByDefault = t.expanded ?? (t.stack !== void 0 ? t.stack === "expand" : this.expandedByDefault), this.expandedByDefault ? this.expand() : this.collapse()), n(this, a, _).call(this), this.refresh();
  }
  create(t) {
    if (n(this, a, K).call(this), t.id !== void 0) {
      const u = this.toasts.find(
        (f) => f.id === t.id
      );
      if (u)
        return n(this, a, z).call(this, u, t), u.id;
    }
    let e = n(this, a, F).call(this, t);
    const s = this.getActive(), i = this.config.beforeCreate;
    if (i)
      try {
        const u = i(
          Object.freeze({ ...e }),
          s
        );
        if (u === !1) return e.id ?? Lt();
        e = n(this, a, F).call(this, u);
      } catch (u) {
        M(u);
      }
    const o = n(this, a, nt).call(this, e, s);
    if (o !== !1) return o;
    if (e.id !== void 0) {
      const u = this.toasts.find(
        (f) => f.id === e.id
      );
      if (u)
        return n(this, a, z).call(this, u, e), u.id;
    }
    const d = new Bt(e);
    if (n(this, a, rt).call(this, d), this.toasts.push(d), n(this, a, at).call(this, d)) return d.id;
    const l = Math.max(0, e.delay ?? 0);
    if (l > 0) {
      d.setDelayed(!0);
      const u = window.setTimeout(() => {
        m(this, v).delete(d.id), d.closing || n(this, a, N).call(this, d);
      }, l);
      m(this, v).set(d.id, u);
    } else
      n(this, a, N).call(this, d);
    return d.id;
  }
  dismiss(t) {
    return n(this, a, R).call(this, t, (e) => e.dismiss("programmatic"));
  }
  remove(t) {
    return n(this, a, R).call(this, t, (e) => e.removeImmediately("programmatic"));
  }
  pause(t) {
    return n(this, a, R).call(this, t, (e) => e.pauseRemoval("manual"));
  }
  resume(t) {
    return n(this, a, R).call(this, t, (e) => e.resumeRemoval("manual"));
  }
  update(t, e) {
    const s = this.toasts.find((i) => i.id === t);
    return s ? n(this, a, z).call(this, s, e) : !1;
  }
  done(t, e = {}) {
    var i, o, d, l;
    const s = e.duration ?? ((o = (i = this.config.defaults) == null ? void 0 : i.success) == null ? void 0 : o.duration) ?? ((l = (d = this.config.defaults) == null ? void 0 : d.default) == null ? void 0 : l.duration) ?? this.config.duration ?? n(this, a, V).call(this) ?? 3e3;
    return this.update(t, {
      type: "success",
      progress: 1,
      ...e,
      duration: s
    });
  }
  clearQueue() {
    const t = this.toasts.filter((e) => e.queued);
    for (const e of t) e.removeImmediately("discarded");
    return t.length;
  }
  isActive(t) {
    return this.toasts.some((e) => e.id === t && !e.closing);
  }
  getActive() {
    return this.toasts.filter((t) => !t.closing).map((t) => t.snapshot());
  }
  getHistory() {
    return this.history.map((t) => ({
      ...t,
      ...t.data ? { data: { ...t.data } } : {}
    }));
  }
  expand() {
    for (const t of this.toasts) t.setExpanded();
    this.isToastsExpanded = !0;
  }
  collapse() {
    for (const t of this.toasts) t.setCollapsed();
    this.isToastsExpanded = !1;
  }
  refresh() {
    if (this.destroyed) return;
    const t = this.positions, e = this.isDarkTheme, s = window.matchMedia(
      "(prefers-color-scheme: dark)"
    ).matches, i = /* @__PURE__ */ new Map();
    for (const o of this.toasts) {
      if (!o.mounted || o.closing) continue;
      const d = o.options.position ? n(this, a, k).call(this, o.options.position) : {
        xPosition: o.options.xPosition ?? t.xPosition,
        yPosition: o.options.yPosition ?? t.yPosition
      };
      o.setFront(!1), o.setXPosition(d.xPosition), o.setYPosition(d.yPosition);
      const l = o.options.theme;
      o.setTheme(
        l === "dark" || l === "system" && s || l == null && e ? "dark" : "light"
      );
      const u = `${d.yPosition}-${d.xPosition}`, f = i.get(u);
      f ? f.push(o) : i.set(u, [o]);
    }
    for (const o of i.values()) {
      const d = this.config.overflow ?? "hide", l = /* @__PURE__ */ new Set();
      d === "queue" ? o.slice(0, this.maxToasts).forEach((p) => l.add(p)) : o.slice(-this.maxToasts).forEach((p) => l.add(p));
      for (const p of o)
        d === "queue" ? p.setQueued(!l.has(p)) : l.has(p) ? p.show() : p.hide();
      const u = o.filter((p) => l.has(p));
      this.config.newestOnTop === !1 && u.reverse(), u.forEach((p, b) => p.setIndex(u.length - b));
      const f = u.at(-1);
      if (!f) continue;
      let U = 0, Q = 0;
      for (let p = u.length - 1; p >= 0; p--) {
        const b = u[p];
        b && (U += Q, b.setCollapsedHeight(f.height), b.setSpaceAbove(U), Q = b.height + (this.config.dense ? 6 : 10));
      }
      f.setFront(!0);
    }
  }
  destroy() {
    var t;
    if (!this.destroyed) {
      this.destroyed = !0, m(this, C).abort(), this.resizeObserver.disconnect();
      for (const e of m(this, v).values())
        window.clearTimeout(e);
      m(this, v).clear();
      for (const e of [...this.toasts]) e.removeImmediately("destroy");
      this.toasts = [], (t = this.onDestroy) == null || t.call(this), this.onDestroy = null;
    }
  }
}
C = new WeakMap(), v = new WeakMap(), a = new WeakSet(), F = function(t) {
  var i, o;
  const e = t.type === "promise" || t.type === "custom" || (i = this.config.defaults) == null ? void 0 : i[t.type], s = {
    ...(o = this.config.defaults) == null ? void 0 : o.default,
    ...e,
    ...t
  };
  return s.type === "loading" && s.duration == null && (s.duration = 0), s.duration == null && (s.duration = this.config.duration ?? n(this, a, V).call(this) ?? 0), s.closeButton ?? (s.closeButton = this.config.closeButton ?? this.enableCloseButton), s.theme === void 0 && this.config.theme !== void 0 && (s.theme = this.config.theme), s.position === void 0 && this.config.position !== void 0 && (s.position = this.config.position), s.richColors === void 0 && this.config.richColors !== void 0 && (s.richColors = this.config.richColors), s.useRichColors = s.richColors ?? s.useRichColors ?? this.container.getAttribute("rich-colors") === "true", s.unstyled === void 0 && (s.unstyled = this.config.unstyled ?? this.container.hasAttribute("unstyled")), s.dismissible ?? (s.dismissible = !0), s.pauseOnHover ?? (s.pauseOnHover = !0), s.swipeDirections ?? (s.swipeDirections = n(this, a, ht).call(this, s.position ?? this.config.position ?? "bottom-right")), s;
}, nt = function(t, e) {
  var i;
  const s = t.dedupe === void 0 ? this.config.dedupe ?? !1 : t.dedupe === !0 ? "message" : t.dedupe;
  if (s === "message")
    return ((i = this.toasts.find(
      (o) => !o.closing && o.options.message === t.message && o.options.type === t.type
    )) == null ? void 0 : i.id) ?? !1;
  if (typeof s == "function")
    try {
      return s(Object.freeze({ ...t }), e);
    } catch (o) {
      M(o);
    }
  return !1;
}, rt = function(t) {
  t.onUpdate = () => {
    if (t.delayed && t.promiseSettled) {
      t.removeImmediately("discarded");
      return;
    }
    t.updateHeight(), this.refresh();
  }, t.onClose = (e, s) => {
    var o, d;
    const i = m(this, v).get(e);
    i !== void 0 && window.clearTimeout(i), m(this, v).delete(e), t.contentElement && this.resizeObserver.unobserve(t.contentElement), this.toasts = this.toasts.filter((l) => l.id !== e), n(this, a, dt).call(this, t.snapshot()), this.refresh();
    try {
      (d = (o = t.options).onClose) == null || d.call(o, e, s);
    } catch (l) {
      M(l);
    }
  }, t.onRemove = (e, s) => {
    var i, o;
    try {
      (o = (i = t.options).onRemove) == null || o.call(i, e, s);
    } catch (d) {
      M(d);
    }
  };
}, N = function(t) {
  t.closing || t.mounted || (this.container.appendChild(t.element), t.setMounted(), t.updateHeight(), t.contentElement && this.resizeObserver.observe(t.contentElement), this.expandedByDefault ? t.setExpanded() : t.setCollapsed(), this.refresh());
}, z = function(t, e) {
  const s = { ...e };
  s.richColors !== void 0 && (s.useRichColors = s.richColors);
  const i = t.contentElement;
  return t.update(s, e.duration !== void 0) ? (i && this.resizeObserver.unobserve(i), t.contentElement && t.mounted && this.resizeObserver.observe(t.contentElement), this.refresh(), !0) : !1;
}, at = function(t) {
  var o;
  const e = this.config.overflow ?? "hide";
  if (e !== "discard-oldest" && e !== "discard-newest")
    return !1;
  const s = n(this, a, Y).call(this, t.options), i = this.toasts.filter(
    (d) => n(this, a, Y).call(this, d.options) === s
  );
  return i.length <= this.maxToasts ? !1 : e === "discard-newest" ? (t.removeImmediately("discarded"), !0) : ((o = i[0]) == null || o.removeImmediately("discarded"), !1);
}, R = function(t, e) {
  const s = t === void 0 ? [...this.toasts] : this.toasts.filter((o) => o.id === t);
  let i = !1;
  for (const o of s) i = e(o) || i;
  return i;
}, dt = function(t) {
  const e = Math.max(0, this.config.historyLimit ?? 100);
  e !== 0 && (this.history.push(t), this.history.length > e && this.history.splice(0, this.history.length - e));
}, X = function() {
  const t = this.config.maxToasts ?? Number.parseInt(this.container.getAttribute("max-toasts") || "3", 10);
  return Number.isFinite(t) && t > 0 ? t : 3;
}, V = function() {
  const t = this.container.getAttribute("duration");
  if (t === null) return;
  const e = Number.parseInt(t, 10);
  return Number.isFinite(e) && e >= 0 ? e : void 0;
}, k = function(t) {
  const [e, s] = t.split("-"), i = e === "top" ? "top" : "bottom", o = getComputedStyle(this.container).direction, d = s === "start" ? o === "rtl" ? "right" : "left" : s === "end" ? o === "rtl" ? "left" : "right" : s;
  return { xPosition: d === "left" || d === "center" ? d : "right", yPosition: i };
}, Y = function(t) {
  const e = t.position ? n(this, a, k).call(this, t.position) : {
    xPosition: t.xPosition ?? this.positions.xPosition,
    yPosition: t.yPosition ?? this.positions.yPosition
  };
  return `${e.yPosition}-${e.xPosition}`;
}, ht = function(t) {
  const { xPosition: e, yPosition: s } = n(this, a, k).call(this, t);
  return e === "left" ? ["left"] : e === "right" ? ["right"] : [s === "top" ? "up" : "down"];
}, _ = function() {
  this.container.dataset.sonnerToaster = "", this.container.dataset.dense = this.config.dense ? "true" : "false", this.container.dataset.stack = this.expandedByDefault ? "expand" : "collapse", this.container.dataset.unstyled = this.config.unstyled ? "true" : "false", this.container.setAttribute(
    "aria-label",
    this.config.ariaLabel ?? this.container.getAttribute("aria-label") ?? "Notifications"
  );
}, lt = function() {
  const t = m(this, C).signal;
  this.container.addEventListener("mouseenter", () => n(this, a, ct).call(this), {
    signal: t
  });
  for (const e of ["mouseleave", "mouseout", "mousemove"])
    this.container.addEventListener(
      e,
      (s) => n(this, a, ut).call(this, s),
      {
        signal: t
      }
    );
  this.container.addEventListener("focusin", () => n(this, a, pt).call(this), {
    signal: t
  }), this.container.addEventListener(
    "focusout",
    (e) => n(this, a, mt).call(this, e),
    {
      signal: t
    }
  ), this.container.addEventListener(
    "keydown",
    (e) => n(this, a, gt).call(this, e),
    {
      signal: t
    }
  ), document.addEventListener("keydown", (e) => n(this, a, ft).call(this, e), {
    signal: t
  }), document.addEventListener(
    "visibilitychange",
    () => {
      for (const e of this.toasts)
        document.hidden ? e.pauseRemoval("visibility") : e.resumeRemoval("visibility");
    },
    { signal: t }
  ), window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => this.refresh(), { signal: t });
}, ct = function() {
  this.expandedByDefault || this.expand();
  for (const t of this.toasts)
    t.options.pauseOnHover !== !1 && t.pauseRemoval("pointer");
}, ut = function(t) {
  const e = /* @__PURE__ */ new Map();
  for (const i of this.toasts) {
    if (!i.mounted || i.hidden) continue;
    const o = i.element.getBoundingClientRect(), d = `${i.yPosition}-${i.xPosition}`, l = e.get(d);
    l ? (l.left = Math.min(l.left, o.left), l.top = Math.min(l.top, o.top), l.right = Math.max(l.right, o.right), l.bottom = Math.max(l.bottom, o.bottom)) : e.set(d, {
      left: o.left,
      top: o.top,
      right: o.right,
      bottom: o.bottom
    });
  }
  if (![...e.values()].some(
    (i) => t.clientX >= i.left && t.clientX <= i.right && t.clientY >= i.top && t.clientY <= i.bottom
  )) {
    this.expandedByDefault || this.collapse();
    for (const i of this.toasts) i.resumeRemoval("pointer");
  }
}, pt = function() {
  this.expandedByDefault || this.expand();
  for (const t of this.toasts) t.pauseRemoval("focus");
}, mt = function(t) {
  if (!(t.relatedTarget instanceof Node && this.container.contains(t.relatedTarget))) {
    this.expandedByDefault || this.collapse();
    for (const e of this.toasts) e.resumeRemoval("focus");
  }
}, ft = function(t) {
  var s;
  const e = this.config.hotkey === void 0 ? "Alt+T" : this.config.hotkey;
  e === !1 || !n(this, a, vt).call(this, t, e) || (t.preventDefault(), (s = n(this, a, G).call(this).at(-1)) == null || s.element.focus());
}, gt = function(t) {
  var o, d;
  const e = n(this, a, G).call(this), s = e.findIndex(
    (l) => l.element === document.activeElement
  );
  if (s < 0) return;
  if (t.key === "Escape") {
    t.preventDefault(), (o = e[s]) == null || o.dismiss("keyboard");
    return;
  }
  const i = t.key === "ArrowDown" || t.key === "ArrowRight" ? 1 : t.key === "ArrowUp" || t.key === "ArrowLeft" ? -1 : 0;
  i !== 0 && (t.preventDefault(), (d = e[(s + i + e.length) % e.length]) == null || d.element.focus());
}, G = function() {
  return this.toasts.filter(
    (t) => t.mounted && !t.hidden && !t.closing
  );
}, vt = function(t, e) {
  const s = e.toLowerCase().split("+").map((o) => o.trim()), i = s.at(-1);
  return t.key.toLowerCase() === i && t.altKey === s.includes("alt") && t.ctrlKey === s.includes("ctrl") && t.shiftKey === s.includes("shift") && t.metaKey === s.includes("meta");
}, K = function() {
  if (this.destroyed)
    throw new Error("This Vanilla Sonner toaster was destroyed.");
};
let w, B = {};
const T = /* @__PURE__ */ new Map();
function yt() {
  if (typeof document > "u")
    throw new Error("Vanilla Sonner toast creation requires a browser DOM.");
}
function Ht() {
  return yt(), w ?? (w = new ot("#sonner-toast-container", B)), w;
}
function qt(r) {
  const t = T.get(r);
  if (!t) throw new Error(`Vanilla Sonner toaster not found: ${r}`);
  return t.toaster;
}
function Ot(r) {
  return typeof r == "string" ? { message: r } : r;
}
function wt(r) {
  const t = (s) => s != null && s.toasterId ? qt(s.toasterId) : r(), e = (s, i = {}) => t(i).create({
    message: s,
    type: "plain",
    ...i
  });
  return e.message = (s, i, o = {}) => t(o).create({
    type: "description",
    message: s,
    description: i,
    ...o
  }), e.info = (s, i = {}) => t(i).create({ type: "info", message: s, ...i }), e.success = (s, i = {}) => t(i).create({ type: "success", message: s, ...i }), e.warning = (s, i = {}) => t(i).create({ type: "warning", message: s, ...i }), e.error = (s, i = {}) => t(i).create({ type: "error", message: s, ...i }), e.loading = (s, i = {}) => t(i).create({
    type: "loading",
    message: s,
    duration: 0,
    ...i
  }), e.promise = (s, i, o = {}) => {
    const d = Ot(i.loading), l = i.success, u = i.error;
    return t(o).create({
      ...d,
      ...o,
      type: "promise",
      promiseOptions: {
        promise: s,
        successResult: typeof l == "function" ? (f) => l(f) : () => l,
        errorResult: typeof u == "function" ? u : () => u
      }
    }), s;
  }, e.custom = (s, i, o = {}) => t(o).create({
    type: "custom",
    toastData: i,
    template_id: s,
    ...o
  }), e.update = (s, i) => r().update(s, i), e.done = (s, i) => r().done(s, i), e.dismiss = (s) => r().dismiss(s), e.remove = (s) => r().remove(s), e.pause = (s) => r().pause(s), e.resume = (s) => r().resume(s), e.clearQueue = () => r().clearQueue(), e.isActive = (s) => r().isActive(s), e.getActive = () => r().getActive(), e.getHistory = () => r().getHistory(), e.configure = (s) => r().configure(s), e.destroy = () => r().destroy(), e.for = (s) => {
    const i = T.get(s);
    if (!i) throw new Error(`Vanilla Sonner toaster not found: ${s}`);
    return i.api;
  }, e;
}
const L = wt(Ht), It = L.configure;
L.configure = (r) => {
  B = {
    ...B,
    ...r,
    defaults: { ...B.defaults, ...r.defaults }
  }, w && It(r);
};
L.destroy = () => {
  w == null || w.destroy(), w = void 0;
};
function Ft(r, t = {}) {
  yt();
  const e = new ot(r, t);
  let s;
  s = wt(() => e);
  const i = t.id ?? e.container.id;
  if (i) {
    const o = T.get(i);
    if (o && o.toaster !== e)
      throw e.destroy(), new Error(`Vanilla Sonner toaster already exists: ${i}`);
    T.set(i, { toaster: e, api: s }), e.onDestroy = () => {
      var d;
      ((d = T.get(i)) == null ? void 0 : d.toaster) === e && T.delete(i);
    };
  }
  return s;
}
typeof window < "u" && (window.toast = L);
export {
  ot as Toaster,
  Ft as createToaster,
  L as toast
};
