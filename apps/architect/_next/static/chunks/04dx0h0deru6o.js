(globalThis.TURBOPACK||(globalThis.TURBOPACK=[])).push(["object"==typeof document?document.currentScript:void 0,601756,a=>{"use strict";var b=a.i(81321),c=a.i(598150);let d="#EDEDED",e="#9C9C9C",f="#6B6B6E",g="rgba(243, 151, 143, 1)",h="rgba(240, 97, 84,1)",i="#2D7FF9",j="rgba(45, 127, 249, 0.35)",k="rgba(38, 38, 38, 0.72)",l="rgba(61, 61, 63, 0.7)",m="rgba(61, 61, 63, 0.6)",n="rgba(61, 61, 63, 1)",o="linear-gradient(to bottom, rgba(52, 52, 52, 0.75), rgba(57, 57, 57, 0.75))",p="10px",q="10px 3px 3px 10px",r="3px 10px 10px 3px",s=c.z.button`
  background: ${o};
  border: none;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: ${d};
  border: 1px solid transparent;
  border-radius: ${"3px"};
  font-size: ${"14px"};
  height: ${"30px"};
  min-width: ${"30px"};
  transition: all 0.2s ease-in-out;
  text-transform: none;
  box-shadow: none;
  font-family:
    system-ui,
    -apple-system,
    'Segoe UI',
    Roboto,
    sans-serif;

  &:first-child {
    border-radius: ${({$reverse:a})=>a?r:q};
  }

  &:last-child {
    border-radius: ${({$reverse:a})=>a?q:r};
  }

  &:first-child:last-child {
    border-radius: ${p};
  }
`,t=c.z.div`
  padding: 4px;
  display: flex;
  gap: 2px;
  background-color: ${k};
  border: 1px solid ${l};
  backdrop-filter: blur(40px);
  -webkit-backdrop-filter: blur(40px);
  box-shadow:
    0 5px 10px rgba(0, 0, 0, 0.3),
    inset 0 1px 0 rgba(255, 255, 255, 0.06);
  justify-content: center;
  pointer-events: all;
  border-radius: 14px;
  align-items: center;
`,u=c.z.button`
  background-color: transparent;
  border: none;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: ${d};
  border-radius: 8px;
  height: 28px;
  min-width: 28px;
  padding: 0 6px;
  transition: all 0.15s ease-in-out;
  text-transform: none;
  box-shadow: none;
  font-family:
    system-ui,
    -apple-system,
    'Segoe UI',
    Roboto,
    sans-serif;

  &:hover {
    background-color: rgba(255, 255, 255, 0.06);
  }

  &:active {
    background-color: rgba(255, 255, 255, 0.1);
  }

  &:focus {
    outline: none;
  }
`,v=c.z.div`
  background-color: ${({$pressed:a})=>a?n:m};
  border: none;
  display: flex;
  align-items: center;
  justify-content: center;
  color: ${d};
  border-radius: 8px;
  font-size: 14px;
  font-family:
    system-ui,
    -apple-system,
    'Segoe UI',
    Roboto,
    sans-serif;
  height: 30px;
  width: 30px;
  transition: all 0.2s ease-in-out;
`,w=c.z.div`
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 3px;
  margin-bottom: 3px;

  &:last-child {
    margin-bottom: 0;
  }
`,x=c.z.div`
  flex: none;
  box-sizing: border-box;
  width: 30px;
  height: 30px;
  border-radius: 50%;
  border: 1px solid ${l};
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace;
  font-size: 9px;
  font-weight: 600;
  color: ${e};
`;c.z.div`
  display: flex;
  align-items: center;
  height: 30px;
  margin-bottom: 3px;
  justify-content: flex-start;
  flex-direction: ${({$reverse:a})=>a?"row-reverse":"row"};

  &:last-child {
    margin-bottom: 0;
  }
`,c.z.div`
  display: flex;
  flex-direction: ${({$reverse:a})=>a?"row-reverse":"row"};
  height: 100%;
  justify-content: space-between;
  align-items: center;
  margin: ${({$reverse:a})=>a?"0 5px 0 0":"0 0 0 5px"};
  gap: 3px;
`,c.z.button`
  background-color: rgba(255, 255, 255, 0.3);
  border: none;
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 0;
  pointer-events: none;
  width: 50px;
  height: 50px;
  border-radius: 50%;
  position: relative;
  margin: 0 5px;
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
`,c.z.div`
  position: absolute;
  background-color: ${i};
  box-shadow: 0 0 8px ${j};
  border-radius: 50%;
  width: 36px;
  height: 36px;
  cursor: pointer;
  pointer-events: auto;
`,c.z.input.attrs({type:"range"})`
  -webkit-appearance: none;
  appearance: none;
  background: ${o};
  border: none;
  height: 100%;
  width: ${"70px"};
  cursor: pointer;
  margin: 0;
  transition: all 0.2s ease-in-out;
  border-radius: ${({$reverse:a})=>a?q:r};

  &::-webkit-slider-thumb {
    -webkit-appearance: none;
    appearance: none;
    width: 8px;
    height: 30px;
    background-color: ${i};
    border-radius: ${"3px"};
  }

  &::-moz-range-thumb {
    width: 10px;
    height: 30px;
    background-color: ${i};
    border-radius: ${"3px"};
  }

  &::-ms-thumb {
    width: 8px;
    height: 24px;
    background-color: ${i};
    border-radius: ${"3px"};
  }
`,c.z.div`
  display: flex;
  flex-direction: column;
  align-items: ${({$reverse:a})=>a?"flex-start":"flex-end"};
  justify-content: center;
  margin: ${({$reverse:a})=>a?"2px -26px 0 0":"2px 0 0 -26px"};
`,c.z.div`
  display: flex;
  flex-direction: ${({$reverse:a})=>a?"row-reverse":"row"};
  align-items: center;
  justify-content: center;
`;let y="40px",z="52px",A="26px",B="rgba(0, 0, 0, 0.25)",C="rgba(45, 127, 249, 0.18)",D=c.z.span`
  flex: none;
  width: ${y};
  font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace;
  font-size: 10px;
  color: ${e};
`,E=c.z.div`
  position: fixed;
  padding: 5px;
  font-family:
    system-ui,
    -apple-system,
    'Segoe UI',
    Roboto,
    sans-serif;
  color: ${d};
  pointer-events: all;
  background-color: ${k};
  border: 1px solid ${l};
  backdrop-filter: blur(40px);
  -webkit-backdrop-filter: blur(40px);
  border-radius: 12px;
  box-shadow: 0 5px 10px rgba(0, 0, 0, 0.3);
  overflow: hidden;
  display: flex;
  flex-direction: column;
`,F=c.z.hr`
  width: ${({$horizontal:a=!0})=>a?"unset":"1px"};
  height: ${({$horizontal:a=!0})=>a?"1px":"unset"};
  background-color: ${l};
  margin: 5px 3px;
  border: none;
`,G=c.z.button`
  background-color: transparent;
  border: none;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: ${({$isRed:a})=>a?g:d};
  font-size: 12px;
  padding: 3px;
  text-transform: none;
  box-shadow: none;

  &:hover {
    color: ${({$isRed:a})=>a?h:"#ffffff"};
  }

  &:active {
    color: ${({$isRed:a})=>a?h:"#ffffff"};
  }

  &:focus {
    outline: none;
  }
`,H=c.z.div`
  display: flex;
  flex-direction: row;
  gap: ${"4px"};
  height: ${A};
`,I=c.z.input.attrs({type:"text"})`
  width: ${z};
  outline: none;
  background: ${B};
  border: 1px solid ${l};
  border-radius: ${"8px"};
  height: ${A};
  color: ${d};
  padding: 0 10px 0 5px;
  box-sizing: border-box;
  font-size: 10px;
  font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace;

  &:read-only {
    background: ${B};
    cursor: default;
  }

  &:invalid {
    background-color: ${g};
  }
`,J=c.z.span`
  position: absolute;
  right: 5px;
  top: 50%;
  transform: translateY(-50%);
  pointer-events: none;
  color: ${e};
  font-size: 10px;
  font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace;
`;var K=a.i(147924),L=a.i(797695),M=a.i(896343);let N={name:"arrow-big-up",size:24,node:[["path",{d:"M9 19a1 1 0 0 0 1 1h4a1 1 0 0 0 1-1v-6a1 1 0 0 1 1-1h3.293a.707.707 0 0 0 .5-1.207l-7.086-7.086a1 1 0 0 0-1.414 0l-7.086 7.086a.707.707 0 0 0 .5 1.207H8a1 1 0 0 1 1 1z",key:"106j91"}]]};N.node;let O=(0,M.f)(N);var P=a.i(324287),Q=a.i(903192),R=a.i(794749);let S={name:"arrow-right-to-line",size:24,node:[["path",{d:"M17 12H3",key:"8awo09"}],["path",{d:"m11 18 6-6-6-6",key:"8c2y43"}],["path",{d:"M21 5v14",key:"nzette"}]]};S.node;let T=(0,M.f)(S);var U=a.i(751874);let V={name:"atom",size:24,node:[["circle",{cx:"12",cy:"12",r:"1",key:"41hilf"}],["path",{d:"M20.2 20.2c2.04-2.03.02-7.36-4.5-11.9-4.54-4.52-9.87-6.54-11.9-4.5-2.04 2.03-.02 7.36 4.5 11.9 4.54 4.52 9.87 6.54 11.9 4.5",key:"csjd9w"}],["path",{d:"M15.7 15.7c4.52-4.54 6.54-9.87 4.5-11.9-2.03-2.04-7.36-.02-11.9 4.5-4.52 4.54-6.54 9.87-4.5 11.9 2.03 2.04 7.36.02 11.9-4.5",key:"48s74k"}]]};V.node;let W=(0,M.f)(V),X={name:"ban",size:24,node:[["circle",{cx:"12",cy:"12",r:"10",key:"1mglay"}],["path",{d:"M4.929 4.929 19.07 19.071",key:"196cmz"}]]};X.node;let Y=(0,M.f)(X);var Z=a.i(573633);let $={name:"bug",size:24,node:[["path",{d:"M12 20v-9",key:"1qisl0"}],["path",{d:"M14 7a4 4 0 0 1 4 4v3a6 6 0 0 1-12 0v-3a4 4 0 0 1 4-4z",key:"uouzyp"}],["path",{d:"M14.12 3.88 16 2",key:"qol33r"}],["path",{d:"M21 21a4 4 0 0 0-3.81-4",key:"1b0z45"}],["path",{d:"M21 5a4 4 0 0 1-3.55 3.97",key:"5cxbf6"}],["path",{d:"M22 13h-4",key:"1jl80f"}],["path",{d:"M3 21a4 4 0 0 1 3.81-4",key:"1fjd4g"}],["path",{d:"M3 5a4 4 0 0 0 3.55 3.97",key:"1d7oge"}],["path",{d:"M6 13H2",key:"82j7cp"}],["path",{d:"m8 2 1.88 1.88",key:"fmnt4t"}],["path",{d:"M9 7.13V6a3 3 0 1 1 6 0v1.13",key:"1vgav8"}]]};$.node;let _=(0,M.f)($);var aa=a.i(935698),ab=a.i(220708),ac=a.i(479428);let ad={name:"circle-play",size:24,node:[["path",{d:"M9 9.003a1 1 0 0 1 1.517-.859l4.997 2.997a1 1 0 0 1 0 1.718l-4.997 2.997A1 1 0 0 1 9 14.996z",key:"kmsa83"}],["circle",{cx:"12",cy:"12",r:"10",key:"1mglay"}]],aliases:["play-circle"]};ad.node;let ae=(0,M.f)(ad);var af=a.i(905116),af=af;let ag={name:"corner-down-left",size:24,node:[["path",{d:"M20 4v7a4 4 0 0 1-4 4H4",key:"6o5b7l"}],["path",{d:"m9 10-5 5 5 5",key:"1kshq7"}]]};ag.node;let ah=(0,M.f)(ag),ai={name:"delete",size:24,node:[["path",{d:"M10 5a2 2 0 0 0-1.344.519l-6.328 5.74a1 1 0 0 0 0 1.481l6.328 5.741A2 2 0 0 0 10 19h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2z",key:"1yo7s0"}],["path",{d:"m12 9 6 6",key:"anjzzh"}],["path",{d:"m18 9-6 6",key:"1fp51s"}]]};ai.node;let aj=(0,M.f)(ai),ak={name:"gamepad-2",size:24,node:[["line",{x1:"6",x2:"10",y1:"11",y2:"11",key:"1gktln"}],["line",{x1:"8",x2:"8",y1:"9",y2:"13",key:"qnk9ow"}],["line",{x1:"15",x2:"15.01",y1:"12",y2:"12",key:"krot7o"}],["line",{x1:"18",x2:"18.01",y1:"10",y2:"10",key:"1lcuu1"}],["path",{d:"M17.32 5H6.68a4 4 0 0 0-3.978 3.59l-.017.152C2.604 9.416 2 14.456 2 16a3 3 0 0 0 3 3c1 0 1.5-.5 2-1l1.414-1.414A2 2 0 0 1 9.828 16h4.344a2 2 0 0 1 1.414.586L17 18c.5.5 1 1 2 1a3 3 0 0 0 3-3c0-1.545-.604-6.584-.685-7.258q-.01-.075-.017-.151A4 4 0 0 0 17.32 5",key:"lku51s"}]]};ak.node;let al=(0,M.f)(ak),am={name:"glasses",size:24,node:[["circle",{cx:"6",cy:"15",r:"4",key:"vux9w4"}],["circle",{cx:"18",cy:"15",r:"4",key:"18o8ve"}],["path",{d:"M14 15a2 2 0 0 0-2-2 2 2 0 0 0-2 2",key:"1ag4bs"}],["path",{d:"M2.5 13 5 7c.7-1.3 1.4-2 3-2",key:"1hm1gs"}],["path",{d:"M21.5 13 19 7c-.7-1.3-1.5-2-3-2",key:"1r31ai"}]]};am.node;let an=(0,M.f)(am),ao={name:"hand",size:24,node:[["path",{d:"M18 11V6a2 2 0 0 0-2-2 2 2 0 0 0-2 2",key:"9oxfbm"}],["path",{d:"M14 10V4a2 2 0 0 0-2-2 2 2 0 0 0-2 2v2",key:"xd57qx"}],["path",{d:"M10 10.5V6a2 2 0 0 0-2-2 2 2 0 0 0-2 2v8",key:"1ej2ej"}],["path",{d:"M18 8a2 2 0 1 1 4 0v6a8 8 0 0 1-8 8h-2c-2.8 0-4.5-.86-5.99-2.34l-3.6-3.6a2 2 0 0 1 2.83-2.82L7 15",key:"1s1gnw"}]]};ao.node;let ap=(0,M.f)(ao);var aq=a.i(74219),ar=a.i(711522);let as={name:"log-out",size:24,node:[["path",{d:"m16 17 5-5-5-5",key:"1bji2h"}],["path",{d:"M21 12H9",key:"dn1m92"}],["path",{d:"M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4",key:"1uf3rs"}]]};as.node;let at=(0,M.f)(as),au={name:"mouse",size:24,node:[["rect",{x:"5",y:"2",width:"14",height:"20",rx:"7",key:"11ol66"}],["path",{d:"M12 6v4",key:"16clxf"}]]};au.node;let av=(0,M.f)(au),aw={name:"mouse-left",size:24,node:[["path",{d:"M12 7.318V10",key:"17s7lh"}],["path",{d:"M5 10v5a7 7 0 0 0 14 0V9c0-3.527-2.608-6.515-6-7",key:"imk5ea"}],["circle",{cx:"7",cy:"4",r:"2",key:"ra7k3"}]]};aw.node;let ax=(0,M.f)(aw),ay={name:"mouse-right",size:24,node:[["path",{d:"M12 7.318V10",key:"17s7lh"}],["path",{d:"M19 10v5a7 7 0 0 1-14 0V9c0-3.527 2.608-6.515 6-7",key:"2es5nn"}],["circle",{cx:"17",cy:"4",r:"2",key:"y5j2s2"}]]};ay.node;let az=(0,M.f)(ay);var aA=a.i(555415);let aB={name:"plug",size:24,node:[["path",{d:"M12 22v-5",key:"1ega77"}],["path",{d:"M15 8V2",key:"18g5xt"}],["path",{d:"M17 8a1 1 0 0 1 1 1v4a4 4 0 0 1-4 4h-4a4 4 0 0 1-4-4V9a1 1 0 0 1 1-1z",key:"1xoxul"}],["path",{d:"M9 8V2",key:"14iosj"}]]};aB.node;let aC=(0,M.f)(aB);var aD=a.i(32619),aE=a.i(137128),aF=a.i(828596);let aG={name:"shapes",size:24,node:[["path",{d:"M8.3 10a.7.7 0 0 1-.626-1.079L11.4 3a.7.7 0 0 1 1.198-.043L16.3 8.9a.7.7 0 0 1-.572 1.1Z",key:"1bo67w"}],["rect",{x:"3",y:"14",width:"7",height:"7",rx:"1",key:"1bkyp8"}],["circle",{cx:"17.5",cy:"17.5",r:"3.5",key:"w3z12y"}]]};aG.node;let aH=(0,M.f)(aG);var aI=a.i(49991),aJ=a.i(843550);let aK={"rotate-ccw":aD.f,"circle-play":ae,"gamepad-2":al,hand:ap,keyboard:aq.f,armchair:L.f,layers:ar.f,box:Z.f,shapes:aH,save:aE.f,"log-out":at,atom:W,bug:_,x:aJ.X,settings:aF.f,"circle-x":af.f,plug:aC,glasses:an,video:aI.f,pin:aA.f,"circle-dot":ac.f,"chevron-left":aa.f,"chevron-right":ab.f,ban:Y,mouse:av,"mouse-left":ax,"mouse-right":az,"corner-down-left":ah,"arrow-big-up":O,"arrow-up":U.f,"arrow-down":P.f,"arrow-left":Q.f,"arrow-right":R.f,"arrow-right-to-line":T,delete:aj},aL=({size:a,color:c,style:d})=>(0,b.jsxs)("svg",{xmlns:"http://www.w3.org/2000/svg",width:a,height:a,viewBox:"0 0 14 14",fill:"none",style:d,children:[(0,b.jsx)("path",{fill:c,d:"M10.5 8.367a1.4 1.4 0 1 0 0-2.8 1.4 1.4 0 0 0 0 2.8Z"}),(0,b.jsx)("path",{fill:c,fillRule:"evenodd",d:"M0 5.8A2.8 2.8 0 0 1 2.8 3h8.4A2.8 2.8 0 0 1 14 5.8v2.8a2.8 2.8 0 0 1-2.8 2.8H9.526c-.619 0-1.184-.35-1.46-.903l-.108-.214a.933.933 0 0 0-.835-.516h-.246c-.354 0-.677.2-.835.516l-.107.214a1.633 1.633 0 0 1-1.461.903H2.8A2.8 2.8 0 0 1 0 8.6V5.8Zm4.9 1.167a1.4 1.4 0 1 1-2.8 0 1.4 1.4 0 0 1 2.8 0Zm8.367-.768a.268.268 0 0 0 .076-.292 2.942 2.942 0 0 0-.187-.407l-.055-.096a3.012 3.012 0 0 0-.262-.37.27.27 0 0 0-.29-.08l-.66.21a2.279 2.279 0 0 0-.522-.302l-.148-.676a.268.268 0 0 0-.215-.211 3.062 3.062 0 0 0-1.008.001.268.268 0 0 0-.215.21l-.148.677a2.28 2.28 0 0 0-.522.301l-.66-.21a.268.268 0 0 0-.29.081c-.096.116-.184.24-.262.37l-.056.096c-.072.13-.135.265-.187.406a.268.268 0 0 0 .076.292l.513.467a2.293 2.293 0 0 0 0 .603l-.513.467a.268.268 0 0 0-.076.291c.052.141.115.276.187.407l.056.096c.078.13.166.253.262.37a.27.27 0 0 0 .29.08l.66-.211c.158.122.333.224.52.3l.149.677a.268.268 0 0 0 .215.211 3.06 3.06 0 0 0 1.007 0 .268.268 0 0 0 .216-.21l.148-.677a2.28 2.28 0 0 0 .521-.301l.66.21c.105.033.22.004.29-.08.097-.117.184-.24.263-.37l.055-.097c.073-.13.135-.265.188-.406a.268.268 0 0 0-.076-.292l-.513-.466a2.299 2.299 0 0 0 0-.602l.513-.467Z"})]}),aM=({name:a,size:c=16,color:d="currentColor",strokeWidth:e=2,style:f})=>{if("iwer"===a)return(0,b.jsx)(aL,{size:c,color:d,style:f});let g=aK[a];return g?(0,b.jsx)(g,{size:c,color:d,strokeWidth:e,style:f}):null},aN={KeyA:"A",KeyB:"B",KeyC:"C",KeyD:"D",KeyE:"E",KeyF:"F",KeyG:"G",KeyH:"H",KeyI:"I",KeyJ:"J",KeyK:"K",KeyL:"L",KeyM:"M",KeyN:"N",KeyO:"O",KeyP:"P",KeyQ:"Q",KeyR:"R",KeyS:"S",KeyT:"T",KeyU:"U",KeyV:"V",KeyW:"W",KeyX:"X",KeyY:"Y",KeyZ:"Z",Digit0:"0",Digit1:"1",Digit2:"2",Digit3:"3",Digit4:"4",Digit5:"5",Digit6:"6",Digit7:"7",Digit8:"8",Digit9:"9",Tab:(0,b.jsx)(aM,{name:"arrow-right-to-line",size:15}),Backspace:(0,b.jsx)(aM,{name:"delete",size:15}),Enter:(0,b.jsx)(aM,{name:"corner-down-left",size:15}),ShiftLeft:(0,b.jsx)(aM,{name:"arrow-big-up",size:15}),ShiftRight:(0,b.jsx)(aM,{name:"arrow-big-up",size:15}),Space:" ",ArrowUp:(0,b.jsx)(aM,{name:"arrow-up",size:15}),ArrowDown:(0,b.jsx)(aM,{name:"arrow-down",size:15}),ArrowLeft:(0,b.jsx)(aM,{name:"arrow-left",size:15}),ArrowRight:(0,b.jsx)(aM,{name:"arrow-right",size:15}),Semicolon:";",Equal:"=",Comma:",",Minus:"-",Period:".",Slash:"/",Backquote:"`",BracketLeft:"[",Backslash:"\\",BracketRight:"]",Quote:"'",MouseLeft:(0,b.jsx)(aM,{name:"mouse-left",size:15}),MouseRight:(0,b.jsx)(aM,{name:"mouse-right",size:15})};var aO=a.i(928370);let aP="iwer-prefs";function aQ(a){if("u"<typeof window||!a)return;let b="null"===window.location.origin?"*":window.location.origin;window.postMessage({channel:aP,scope:"origin",patch:a},b)}let aR=null,aS=null,aT=null;function aU(){return aT}let aV={thumbstick:"Press",trigger:"Trig",squeeze:"Grip","x-button":"X","y-button":"Y","a-button":"A","b-button":"B",thumbrest:"Rest",pose:"Pose",pinch:"Pinch"},aW={"thumbstick-up":"arrow-up","thumbstick-down":"arrow-down","thumbstick-left":"arrow-left","thumbstick-right":"arrow-right"},aX=["thumbstick-up","thumbstick-down","thumbstick-left","thumbstick-right","thumbstick"],aY=["trigger","squeeze","a-button","b-button","x-button","y-button","thumbrest","pose","pinch"],aZ={left:{"thumbstick-up":"KeyW","thumbstick-down":"KeyS","thumbstick-left":"KeyA","thumbstick-right":"KeyD",thumbstick:"KeyR","x-button":"KeyX","y-button":"KeyZ",trigger:"KeyQ",squeeze:"KeyE",pinch:"MouseLeft",pose:"KeyF"},right:{"thumbstick-up":"ArrowUp","thumbstick-down":"ArrowDown","thumbstick-left":"ArrowLeft","thumbstick-right":"ArrowRight",thumbstick:"Slash","a-button":"Enter","b-button":"ShiftRight",trigger:"MouseLeft",squeeze:"MouseRight",pinch:"MouseRight",pose:"Backslash"}},a$=(0,aO.$)(a=>({keyMap:aZ,bindKey:(b,c,d="Unmapped")=>{aQ({keymap:{[b]:{[c]:d}}}),a(a=>({keyMap:{...a.keyMap,[b]:{...a.keyMap[b],[c]:d}}}))},resetKeyMap:b=>{let c={...aZ[b]};aQ({keymap:{[b]:c}}),a(a=>({keyMap:{...a.keyMap,[b]:c}}))}})),a_=c.z.div`
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 8px;
  background-color: ${B};
  border-radius: ${"8px"};
  margin-bottom: ${"4px"};
  color: ${f};
  font-size: 10px;
  line-height: 1.3;
`,a0=c.z.div`
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.5px;
  text-transform: uppercase;
  color: ${f};
  margin: 4px 0 1px;
`,a1=c.z.div`
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: ${"4px"};
  height: ${A};
  margin-bottom: ${"4px"};
`,a2=c.z.div`
  flex: none;
  width: ${y};
  height: ${A};
  display: flex;
  align-items: center;
  font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace;
  font-size: 10px;
  color: ${e};
`,a3=c.z.button`
  flex: 1 1 auto;
  height: ${A};
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  border-radius: ${"8px"};
  border: 1px solid
    ${({$listening:a})=>a?i:l};
  background-color: ${({$listening:a})=>a?C:m};
  color: ${({$listening:a})=>a?i:d};
  cursor: pointer;
  font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace;
  font-size: 12px;
  transition: all 0.12s ease;

  &:hover {
    background-color: ${({$listening:a})=>a?C:n};
  }
  &:focus {
    outline: none;
  }
`,a4=c.z.button`
  flex: none;
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: none;
  border-radius: 6px;
  background-color: transparent;
  color: ${e};
  cursor: pointer;
  transition: all 0.12s ease;

  &:hover {
    background-color: rgba(255, 255, 255, 0.06);
    color: ${d};
  }
  &:focus {
    outline: none;
  }
`,a5=c.z.button`
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  width: 100%;
  height: ${A};
  border: none;
  border-radius: ${"8px"};
  background-color: transparent;
  color: ${e};
  cursor: pointer;
  font-family:
    system-ui,
    -apple-system,
    'Segoe UI',
    Roboto,
    sans-serif;
  font-size: 12px;
  transition: all 0.12s ease;

  &:hover {
    background-color: rgba(255, 255, 255, 0.06);
    color: ${d};
  }
  &:focus {
    outline: none;
  }
`,a6=({handedness:a,actions:c})=>{var d;let{keyMap:e,bindKey:f,resetKeyMap:g}=a$(),[h,i]=(0,K.useState)(null);(0,K.useEffect)(()=>{if(!h)return;let b=b=>{aN[b.code]&&(f(a,h,b.code),i(null))},c=b=>{let c=0===b.button?"MouseLeft":2===b.button?"MouseRight":null;c&&aN[c]&&(f(a,h,c),i(null))},d=a=>a.preventDefault();return window.addEventListener("keydown",b),window.addEventListener("mousedown",c),window.addEventListener("contextmenu",d),()=>{window.removeEventListener("keydown",b),window.removeEventListener("mousedown",c),window.removeEventListener("contextmenu",d)}},[h,a,f]);let j=null!=(d=e[a])?d:{},k=Object.keys(j).filter(a=>c.includes(a)),l=aX.filter(a=>k.includes(a)),m=k.filter(a=>!a.startsWith("thumbstick")).sort((a,b)=>aY.indexOf(a)-aY.indexOf(b)),n=c=>{var d;let e=aN[j[c]];return(0,b.jsxs)(a1,{children:[(0,b.jsx)(a2,{children:aW[c]?(0,b.jsx)(aM,{name:aW[c],size:14}):null!=(d=aV[c])?d:c}),(0,b.jsx)(a3,{type:"button",$listening:h===c,onClick:()=>i(h===c?null:c),onContextMenu:a=>a.preventDefault(),title:"Click, then press a key or mouse button",children:h===c?"press a key…":null!=e?e:"—"}),(0,b.jsx)(a4,{type:"button",onClick:()=>f(a,c),onContextMenu:a=>a.preventDefault(),title:"Clear binding",children:(0,b.jsx)(aM,{name:"ban",size:12})})]},c)};return(0,b.jsxs)(b.Fragment,{children:[(0,b.jsx)(F,{}),(0,b.jsxs)(a_,{children:[(0,b.jsx)(aM,{name:"keyboard",size:12}),"Click a binding, then press a key or mouse button"]}),l.length>0&&(0,b.jsx)(a0,{children:"Thumbstick"}),l.map(n),m.length>0&&l.length>0&&(0,b.jsx)(a0,{children:"Buttons"}),m.map(n),(0,b.jsx)(F,{}),(0,b.jsxs)(a5,{type:"button",onClick:()=>g(a),children:[(0,b.jsx)(aM,{name:"rotate-ccw",size:12}),"Reset to defaults"]})]})},a7=c.z.div`
  display: flex;
  flex-direction: row;
  align-items: flex-start;
  gap: 0;
  margin-bottom: ${"4px"};
`,a8=c.z.div`
  position: relative;
  flex: none;
  width: ${z};
  height: ${z};
  border-radius: 50%;
  background-color: ${B};
  box-shadow: inset 0 0 8px rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
`,a9=c.z.div`
  position: absolute;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background-color: ${i};
  box-shadow: 0 0 8px ${j};
  cursor: grab;
  pointer-events: auto;
`,ba=c.z.div`
  display: flex;
  flex-direction: column;
  gap: ${"4px"};
  flex: 1 1 auto;
  /* Joystick occupies column 1 (= label-width's first field). Offset the X/Y
     stack by one grid gap so the fields land exactly in columns 2 and 3,
     lining up with the Position/Rotation fields above. */
  margin-left: ${"4px"};
`,bb=c.z.div`
  display: flex;
  gap: ${"4px"};
  align-items: center;
`,bc=c.z.div`
  position: relative;
  display: inline-block;
  height: ${A};
`,bd=c.z.div`
  flex: 1 1 auto;
  height: ${A};
  border-radius: ${"8px"};
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  user-select: none;
  font-size: 11px;
  color: ${d};
  background-color: ${({$active:a})=>a?C:B};
  transition: background-color 0.12s ease;
`,be=c.z.button`
  flex: none;
  width: 22px;
  height: ${A};
  display: flex;
  align-items: center;
  justify-content: center;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  background-color: ${({$active:a})=>a?C:"transparent"};
  color: ${({$active:a})=>a?i:e};

  &:hover {
    background-color: rgba(255, 255, 255, 0.06);
  }
  &:focus {
    outline: none;
  }
`,bf=c.z.div`
  flex: none;
  display: flex;
  align-items: center;
  gap: ${"4px"};
  margin-left: ${"4px"};
`,bg=({xrController:a,pointerLocked:c,buttonId:d,mappedKeyUp:e,mappedKeyDown:f,mappedKeyLeft:g,mappedKeyRight:h,mappedKeyPressed:i})=>{let j=(0,K.useRef)(null),k=(0,K.useRef)({x:0,y:0}),l=(0,K.useRef)(!1),[m,n]=(0,K.useState)({x:0,y:0}),[o,p]=(0,K.useState)(!1),[q,r]=(0,K.useState)(!1),s=(0,K.useRef)(!1);s.current=q;let[t,u]=(0,K.useState)(!1),[y,z]=(0,K.useState)({up:!1,down:!1,left:!1,right:!1,pressed:!1}),A=(0,K.useRef)(y);return(A.current=y,(0,K.useEffect)(()=>{let b=b=>{if(!l.current||!j.current)return;let c=b.clientX-k.current.x,e=b.clientY-k.current.y,f=Math.sqrt(c*c+e*e),g=c,h=e;if(f>16){let a=Math.atan2(e,c);g=16*Math.cos(a),h=16*Math.sin(a)}j.current.style.transform=`translate(${g}px, ${h}px)`;let i=g/16,m=h/16;a.updateAxes(d,i,m),n({x:i,y:m})},c=()=>{l.current&&(l.current=!1,j.current&&(j.current.style.transform="translate(0, 0)"),a.updateAxes(d,0,0),n({x:0,y:0}))};return document.addEventListener("mousemove",b),document.addEventListener("mouseup",c),()=>{document.removeEventListener("mousemove",b),document.removeEventListener("mouseup",c)}},[d,a]),(0,K.useEffect)(()=>{let b=()=>{o&&!s.current&&(p(!1),a.updateButtonValue(d,0))};return window.addEventListener("mouseup",b),()=>window.removeEventListener("mouseup",b)},[o,d,a]),(0,K.useEffect)(()=>{if(!c)return;let b=(b,c)=>{if(!b)return;let j={...A.current},k=!1;if(b===e&&(j.up=c,k=!0),b===f&&(j.down=c,k=!0),b===g&&(j.left=c,k=!0),b===h&&(j.right=c,k=!0),b===i&&(j.pressed=c,k=!0,a.updateButtonValue(d,+!!c)),k){let b,c,e;z(j),b=!!j.right-!!j.left,0===(e=Math.sqrt(b*b+(c=!!j.down-!!j.up)*c))?a.updateAxes(d,0,0):a.updateAxes(d,b/e,c/e)}},j=a=>0===a.button?"MouseLeft":2===a.button?"MouseRight":null,k=a=>b(a.code,!0),l=a=>b(a.code,!1),m=a=>b(j(a),!0),n=a=>b(j(a),!1);return window.addEventListener("keydown",k),window.addEventListener("keyup",l),window.addEventListener("mousedown",m),window.addEventListener("mouseup",n),()=>{window.removeEventListener("keydown",k),window.removeEventListener("keyup",l),window.removeEventListener("mousedown",m),window.removeEventListener("mouseup",n)}},[c,e,f,g,h,i,d,a]),c)?(0,b.jsxs)(b.Fragment,{children:[(0,b.jsxs)(w,{children:[(0,b.jsx)(x,{children:"Stick"}),(0,b.jsx)(v,{$pressed:y.up,children:aN[e]}),(0,b.jsx)(v,{$pressed:y.pressed,children:aN[i]})]}),(0,b.jsxs)(w,{children:[(0,b.jsx)(v,{$pressed:y.left,children:aN[g]}),(0,b.jsx)(v,{$pressed:y.down,children:aN[f]}),(0,b.jsx)(v,{$pressed:y.right,children:aN[h]})]})]}):(0,b.jsxs)(a7,{children:[(0,b.jsx)(D,{children:"Stick"}),(0,b.jsx)(a8,{children:(0,b.jsx)(a9,{ref:j,onMouseDown:a=>{let b=j.current;if(!b)return;let c=b.getBoundingClientRect();k.current={x:c.left+c.width/2,y:c.top+c.height/2},l.current=!0,a.preventDefault()}})}),(0,b.jsxs)(ba,{children:[(0,b.jsxs)(bb,{children:[(0,b.jsxs)(bc,{children:[(0,b.jsx)(I,{readOnly:!0,value:m.x.toFixed(2)}),(0,b.jsx)(J,{children:"X"})]}),(0,b.jsxs)(bc,{children:[(0,b.jsx)(I,{readOnly:!0,value:m.y.toFixed(2)}),(0,b.jsx)(J,{children:"Y"})]})]}),(0,b.jsxs)(bb,{style:{gap:0},children:[(0,b.jsx)(bd,{$active:o||q,onMouseDown:()=>{q||(p(!0),a.updateButtonValue(d,1))},children:"click"}),(0,b.jsxs)(bf,{children:[(0,b.jsx)(be,{$active:q,onClick:()=>{let b=!q;r(b),p(b),a.updateButtonValue(d,+!!b)},type:"button",title:"Hold (latch)",children:(0,b.jsx)(aM,{name:"pin",size:12})}),(0,b.jsx)(be,{$active:t,onClick:()=>{let b=!t;u(b),a.updateButtonTouch(d,b)},type:"button",title:"Toggle touch state",children:(0,b.jsx)(aM,{name:"circle-dot",size:12})})]})]})]})]})},bh=c.z.div`
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 0;
  height: ${A};
  margin-bottom: ${"4px"};

  &:last-child {
    margin-bottom: 0;
  }
`,bi=c.z.div`
  flex: none;
  display: flex;
  align-items: center;
  gap: ${"4px"};
  margin-left: ${"4px"};
`,bj=c.z.div`
  position: relative;
  flex: 1 1 auto;
  height: ${A};
  border-radius: ${"8px"};
  cursor: pointer;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 8px;
  user-select: none;
  background-color: ${({$active:a})=>a?C:B};
  transition: background-color 0.12s ease;
`,bk=c.z.div`
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  background-color: ${"rgba(45, 127, 249, 0.45)"};
  pointer-events: none;
`,bl=c.z.span`
  position: relative;
  z-index: 1;
  font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace;
  font-size: 11px;
  color: ${d};
  pointer-events: none;
`,bm=c.z.button`
  flex: none;
  width: 22px;
  height: ${A};
  display: flex;
  align-items: center;
  justify-content: center;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  background-color: ${({$active:a})=>a?C:"transparent"};
  color: ${({$active:a})=>a?i:e};
  transition: all 0.12s ease;

  &:hover {
    background-color: rgba(255, 255, 255, 0.06);
  }
  &:focus {
    outline: none;
  }
`,bn=({label:a,analog:c,supportsTouch:d,mappedKey:e,pointerLocked:f,onValue:g,onTouch:h})=>{let[i,j]=(0,K.useState)(0),[k,l]=(0,K.useState)(!1),[m,n]=(0,K.useState)(!1),[o,p]=(0,K.useState)(!1),q=(0,K.useRef)(null),r=(0,K.useRef)(!1),s=(0,K.useRef)(!1);s.current=k;let t=a=>{let b=Math.min(1,Math.max(0,a));j(b),g(b)};if((0,K.useEffect)(()=>{if(!f)return;let a=a=>{g(+!!a),p(a)},b=a=>"MouseLeft"===e&&0===a.button||"MouseRight"===e&&2===a.button,c=b=>{b.code===e&&a(!0)},d=b=>{b.code===e&&a(!1)},h=c=>{b(c)&&a(!0)},i=c=>{b(c)&&a(!1)};return window.addEventListener("keydown",c),window.addEventListener("keyup",d),window.addEventListener("mousedown",h),window.addEventListener("mouseup",i),()=>{window.removeEventListener("keydown",c),window.removeEventListener("keyup",d),window.removeEventListener("mousedown",h),window.removeEventListener("mouseup",i)}},[e,f,g]),(0,K.useEffect)(()=>{let a=a=>{if(!r.current||!c||!q.current)return;let b=q.current.getBoundingClientRect();t((a.clientX-b.left)/b.width)},b=()=>{r.current&&(r.current=!1,s.current||t(0))};return window.addEventListener("mousemove",a),window.addEventListener("mouseup",b),()=>{window.removeEventListener("mousemove",a),window.removeEventListener("mouseup",b)}},[c]),f)return(0,b.jsxs)(w,{children:[(0,b.jsx)(x,{children:a}),(0,b.jsx)(v,{$pressed:o,children:aN[e]})]});let u=c?i.toFixed(2):k?"hold":"press";return(0,b.jsxs)(bh,{children:[(0,b.jsx)(D,{children:a}),(0,b.jsxs)(bj,{ref:q,$active:!c&&i>0,onMouseDown:()=>{k||(r.current=!0,t(1))},title:"Click to press; drag to set value",children:[c&&(0,b.jsx)(bk,{style:{width:`${100*i}%`}}),(0,b.jsx)(bl,{children:u})]}),(0,b.jsxs)(bi,{children:[(0,b.jsx)(bm,{$active:k,onClick:()=>{let a=!k;l(a),t(a?i>0?i:1:0)},title:"Hold (latch)",type:"button",children:(0,b.jsx)(aM,{name:"pin",size:12})}),d&&(0,b.jsx)(bm,{$active:m,onClick:()=>{let a=!m;n(a),null==h||h(a)},title:"Toggle touch state",type:"button",children:(0,b.jsx)(aM,{name:"circle-dot",size:12})})]})]})};function bo(a,b){let c=Math.pow(10,b);return Math.round(a*c)/c}let bp=c.z.div`
  width: 100%;
  display: flex;
  flex-direction: row;
  align-items: center;
  margin-bottom: ${({$mb:a})=>null!=a?a:"0"};
`,bq=c.z.div`
  position: relative;
  display: inline-block;
  height: 26px;
`,br=({vector:a,label:c="",multiplier:d=1,precision:e=2,onValidInput:f=()=>{},marginBottom:g="0"})=>{let[h,i]=(0,K.useState)({x:(a.x/d).toFixed(e),y:(a.y/d).toFixed(e),z:(a.z/d).toFixed(e)}),j=(0,K.useRef)({x:bo(a.x/d,e),y:bo(a.y/d,e),z:bo(a.z/d,e)}),k=(0,K.useRef)(null),l=(0,K.useRef)({x:0,y:0,z:0}),m=()=>{let b=l.current;b.x=bo(a.x/d,e),b.y=bo(a.y/d,e),b.z=bo(a.z/d,e);let{x:c,y:f,z:g}=j.current;(b.x!==c||b.y!==f||b.z!==g)&&(j.current={x:b.x,y:b.y,z:b.z},i({x:b.x.toFixed(e),y:b.y.toFixed(e),z:b.z.toFixed(e)})),k.current=requestAnimationFrame(m)};return(0,K.useEffect)(()=>(k.current=requestAnimationFrame(m),()=>{k.current&&cancelAnimationFrame(k.current)}),[a,d,e]),(0,b.jsxs)(bp,{$mb:g,children:[(0,b.jsx)(D,{children:c}),(0,b.jsx)(H,{children:["x","y","z"].map(e=>(0,b.jsxs)(bq,{children:[(0,b.jsx)(I,{value:h[e],onChange:b=>{let c=b.target.value,g=parseFloat(c);i(a=>({...a,[e]:c})),isNaN(g)||(j.current[e]=g,a[e]=g*d,f())},className:parseFloat(h[e])!==j.current[e]?"invalid":void 0}),(0,b.jsx)(J,{children:e.toUpperCase()})]},`${c}-${e}`))})]})},bs={thumbstick:"Stick",trigger:"Trig",squeeze:"Grip","a-button":"A","b-button":"B","x-button":"X","y-button":"Y",thumbrest:"Rest",menu:"Menu"},bt=({controller:a,handle:c,handedness:d,pointerLocked:e})=>{let{keyMap:f}=a$(),[g,h]=K.default.useState(a.connected),[i,j]=K.default.useState(!1),k=function(a){let b=new Set;for(let c of a.axes)c&&c.id&&b.add(c.id);let c=a.buttons.filter(a=>null!==a).map(a=>({id:a.id,type:a.type,hasAxes:b.has(a.id)}));return c.sort((a,b)=>a.hasAxes&&!b.hasAxes?-1:!a.hasAxes&&b.hasAxes?1:0),c}(a.gamepadConfig),l=k.flatMap(a=>a.hasAxes?[`${a.id}-left`,`${a.id}-right`,`${a.id}-up`,`${a.id}-down`,a.id]:a.id);return K.default.useEffect(()=>{e&&j(!1)},[e]),(0,b.jsxs)(E,{style:"left"===d?{left:"8px",bottom:"8px"}:{right:"8px",bottom:"8px"},children:[!e&&(0,b.jsxs)("div",{style:{display:"flex",flexDirection:"row",justifyContent:"space-between",alignItems:"center"},children:[(0,b.jsxs)("div",{style:{fontSize:"14px",fontWeight:600,display:"flex",flexDirection:"row",alignItems:"center",gap:"6px"},children:[(0,b.jsx)(aM,{name:"gamepad-2",size:15}),"Controller [","left"===d?"L":"R","]"]}),(0,b.jsx)("div",{style:{display:"flex",flexDirection:"row",gap:"1px"},children:g?(0,b.jsxs)(b.Fragment,{children:[(0,b.jsx)(G,{title:`Click to ${i?"close":"change"} key bindings`,onClick:()=>j(!i),children:(0,b.jsx)(aM,{name:"settings",size:14})}),(0,b.jsx)(G,{title:`Click to disconnect ${d} controller`,$isRed:!0,onClick:()=>{a.connected=!1,h(!1)},children:(0,b.jsx)(aM,{name:"circle-x",size:14})})]}):(0,b.jsx)(G,{title:`Click to reconnect ${d} controller`,onClick:()=>{a.connected=!0,h(!0)},style:{marginLeft:"5px"},children:(0,b.jsx)(aM,{name:"plug",size:14})})})]}),g&&!e&&(0,b.jsxs)(b.Fragment,{children:[!i&&(0,b.jsxs)(b.Fragment,{children:[(0,b.jsx)(F,{}),(0,b.jsx)(br,{vector:c.position,label:"Pos",marginBottom:"4px"}),(0,b.jsx)(br,{vector:c.rotation,label:"Rot"})]}),(0,b.jsx)(F,{})]}),g&&(i?(0,b.jsx)(a6,{handedness:d,actions:l}):k.map(c=>{var g;let h=f[d];return c.hasAxes?(0,b.jsx)(bg,{xrController:a,pointerLocked:e,buttonId:c.id,mappedKeyUp:h[`${c.id}-up`],mappedKeyDown:h[`${c.id}-down`],mappedKeyLeft:h[`${c.id}-left`],mappedKeyRight:h[`${c.id}-right`],mappedKeyPressed:h[c.id]},c.id):(0,b.jsx)(bn,{label:bs[g=c.id]?bs[g]:g.charAt(0).toUpperCase()+g.slice(1).replace(/-button$/,""),analog:"analog"===c.type,supportsTouch:!0,mappedKey:h[c.id],pointerLocked:e,onValue:b=>a.updateButtonValue(c.id,b),onTouch:b=>a.updateButtonTouch(c.id,b)},c.id)}))]},d)},bu=["default","pinch","point"],bv=c.z.div`
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 0;
  height: ${A};
  margin-bottom: ${"4px"};
`,bw=c.z.div`
  flex: 1 1 auto;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: ${"4px"};
  height: ${A};
`,bx=c.z.button`
  flex: none;
  width: 22px;
  height: ${A};
  display: flex;
  align-items: center;
  justify-content: center;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  background-color: ${B};
  color: ${e};

  &:hover {
    color: ${d};
  }
  &:focus {
    outline: none;
  }
`,by=c.z.div`
  flex: 1 1 auto;
  height: ${A};
  border-radius: ${"8px"};
  background-color: ${B};
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  color: ${d};
`,bz=({hand:a,pointerLocked:c,mappedKey:d})=>{let[e,f]=(0,K.useState)(a.poseId),[g,h]=(0,K.useState)(!1),i=a.inputSource.handedness,j=b=>{let c=(bu.indexOf(a.poseId)+bu.length+b)%bu.length;f(bu[c]),a.poseId=bu[c],aQ({handPoses:{[i]:bu[c]}})};return((0,K.useEffect)(()=>{let a=a=>"MouseLeft"===d&&0===a.button||"MouseRight"===d&&2===a.button,b=a=>{a.repeat||a.code===d&&(j(1),h(!0))},e=a=>{a.code===d&&h(!1)},f=b=>{a(b)&&(j(1),h(!0))},g=b=>{a(b)&&h(!1)};return c&&(window.addEventListener("keydown",b),window.addEventListener("keyup",e),window.addEventListener("mousedown",f),window.addEventListener("mouseup",g)),()=>{window.removeEventListener("keydown",b),window.removeEventListener("keyup",e),window.removeEventListener("mousedown",f),window.removeEventListener("mouseup",g)}},[d,c,a]),c)?(0,b.jsxs)(w,{children:[(0,b.jsx)(x,{children:"Pose"}),(0,b.jsx)(v,{$pressed:g,children:aN[d]})]}):(0,b.jsxs)(bv,{children:[(0,b.jsx)(D,{children:"Pose"}),(0,b.jsxs)(bw,{children:[(0,b.jsx)(bx,{type:"button",onClick:()=>j(-1),title:"Previous pose",children:(0,b.jsx)(aM,{name:"chevron-left",size:14})}),(0,b.jsx)(by,{children:e}),(0,b.jsx)(bx,{type:"button",onClick:()=>j(1),title:"Next pose",children:(0,b.jsx)(aM,{name:"chevron-right",size:14})})]})]})},bA=({hand:a,handle:c,handedness:d,pointerLocked:e})=>{let{keyMap:f}=a$(),[g,h]=K.default.useState(a.connected),[i,j]=K.default.useState(!1);return K.default.useEffect(()=>{e&&j(!1)},[e]),(0,b.jsxs)(E,{style:"left"===d?{left:"8px",bottom:"8px"}:{right:"8px",bottom:"8px"},children:[!e&&(0,b.jsxs)("div",{style:{display:"flex",flexDirection:"row",justifyContent:"space-between",alignItems:"center"},children:[(0,b.jsxs)("div",{style:{fontSize:"14px",fontWeight:600,display:"flex",flexDirection:"row",alignItems:"center",gap:"6px"},children:[(0,b.jsx)(aM,{name:"hand",size:15}),"Hand [","left"===d?"L":"R","]"]}),(0,b.jsx)("div",{style:{display:"flex",flexDirection:"row",gap:"1px"},children:g?(0,b.jsxs)(b.Fragment,{children:[(0,b.jsx)(G,{title:`Click to ${i?"close":"change"} key bindings`,onClick:()=>j(!i),children:(0,b.jsx)(aM,{name:"settings",size:14})}),(0,b.jsx)(G,{title:`Click to disconnect ${d} hand`,$isRed:!0,onClick:()=>{a.connected=!1,h(!1)},children:(0,b.jsx)(aM,{name:"circle-x",size:14})})]}):(0,b.jsx)(G,{title:`Click to reconnect ${d} hand`,onClick:()=>{a.connected=!0,h(!0)},style:{marginLeft:"5px"},children:(0,b.jsx)(aM,{name:"plug",size:14})})})]}),g&&!e&&(0,b.jsxs)(b.Fragment,{children:[!i&&(0,b.jsxs)(b.Fragment,{children:[(0,b.jsx)(F,{}),(0,b.jsx)(br,{vector:c.position,label:"Pos",marginBottom:"4px"}),(0,b.jsx)(br,{vector:c.rotation,label:"Rot"})]}),(0,b.jsx)(F,{})]}),g&&(i?(0,b.jsx)(a6,{handedness:d,actions:["pose","pinch"]}):(0,b.jsxs)(b.Fragment,{children:[(0,b.jsx)(bz,{hand:a,pointerLocked:e,mappedKey:f[d].pose}),(0,b.jsx)(bn,{label:"Pinch",analog:!0,supportsTouch:!1,mappedKey:f[d].pinch,pointerLocked:e,onValue:b=>a.updatePinchValue(b)})]}))]},d)},bB=(0,aO.$)(a=>({inputMode:"controller",setInputMode:b=>a(()=>({inputMode:b}))})),bC=({xrDevice:a,inputLayer:c,pointerLocked:d})=>{let e=bB(a=>a.inputMode);return(0,b.jsx)(b.Fragment,{children:"controller"===e?Object.entries(a.controllers).map(([a,e])=>(0,b.jsx)(bt,{controller:e,handle:c.transformHandles.get(a),handedness:a,pointerLocked:d},`controller-${a}`)):Object.entries(a.hands).map(([a,e])=>(0,b.jsx)(bA,{hand:e,handle:c.transformHandles.get(a),handedness:a,pointerLocked:d},`hand-${a}`))})},bD=c.z.td`
  text-align: right;
  color: ${d};
  padding: 0 8px 0 0;
  font-weight: bold;
`,bE=c.z.td`
  text-align: left;
  color: ${e};
  padding: 0;
`,bF=["meeting_room","living_room","music_room","office_large","office_small","none"],bG=(0,aO.$)(a=>({infoPanelOpen:!1,envDropDownOpen:!1,headsetOpen:!1,setInfoPanelOpen:b=>a(()=>({infoPanelOpen:b})),setEnvDropDownOpen:b=>a(()=>({envDropDownOpen:b})),setHeadsetOpen:b=>a(()=>({headsetOpen:b}))})),bH=({xrDevice:a,inputLayer:c})=>{var f,g,h;let[j,k]=K.default.useState(!!(null==(f=a.sem)?void 0:f.planesVisible)),[l,m]=K.default.useState(!!(null==(g=a.sem)?void 0:g.boundingBoxesVisible)),[n,o]=K.default.useState(!!(null==(h=a.sem)?void 0:h.meshesVisible)),{inputMode:q,setInputMode:r}=bB(),{infoPanelOpen:v,setInfoPanelOpen:w,envDropDownOpen:x,setEnvDropDownOpen:y,headsetOpen:z,setHeadsetOpen:A}=bG(),B=a=>a?i:e;return(0,b.jsxs)("div",{style:{display:"flex",justifyContent:"center",flexDirection:"row",alignItems:"center",gap:"6px",padding:"8px"},children:[(0,b.jsxs)("div",{style:{position:"relative"},children:[(0,b.jsxs)(t,{children:[(0,b.jsx)(u,{title:"Reset device transforms",onClick:()=>c.resetDeviceTransforms(),children:(0,b.jsx)(aM,{name:"rotate-ccw",size:16})}),(0,b.jsx)(u,{title:"Play mode (lock pointer)",onClick:()=>{c.lockPointer(),y(!1),w(!1)},children:(0,b.jsx)(aM,{name:"circle-play",size:16})}),(0,b.jsx)(u,{title:"Toggle input mode",onClick:()=>{let b="controller"===q?"hand":"controller";r(b),a.primaryInputMode=b,aQ({inputMode:b})},children:(0,b.jsx)(aM,{name:"controller"===q?"gamepad-2":"hand",size:16})}),(0,b.jsx)(u,{title:"Headset position",onClick:()=>{A(!z),y(!1),w(!1)},children:(0,b.jsx)(aM,{name:"glasses",size:16,color:z?i:d})}),a.sem&&(0,b.jsxs)(b.Fragment,{children:[(0,b.jsx)(F,{$horizontal:!1}),(0,b.jsx)(u,{title:"Select emulated environment",onClick:()=>y(!x),children:(0,b.jsx)(aM,{name:"armchair",size:16})}),(0,b.jsx)(u,{title:"Toggle plane visibility",onClick:()=>{a.sem.planesVisible=!j,k(!j)},children:(0,b.jsx)(aM,{name:"layers",size:16,color:B(j)})}),(0,b.jsx)(u,{title:"Toggle bounding-box visibility",onClick:()=>{a.sem.boundingBoxesVisible=!l,m(!l)},children:(0,b.jsx)(aM,{name:"box",size:16,color:B(l)})}),(0,b.jsx)(u,{title:"Toggle mesh visibility",onClick:()=>{a.sem.meshesVisible=!n,o(!n)},children:(0,b.jsx)(aM,{name:"shapes",size:16,color:B(n)})})]}),(0,b.jsx)(F,{$horizontal:!1}),(0,b.jsx)(u,{title:"Save current device pose as the default for this site",onClick:()=>{let a=c.captureDefaultPose();c.applyDefaultPose(a),aQ({defaultPose:a})},children:(0,b.jsx)(aM,{name:"save",size:16})}),(0,b.jsx)(F,{$horizontal:!1}),(0,b.jsx)(u,{title:"Exit XR session",onClick:()=>{var b;return null==(b=a.activeSession)?void 0:b.end()},children:(0,b.jsx)(aM,{name:"log-out",size:16})})]}),z&&(0,b.jsxs)(E,{style:{position:"absolute",top:"calc(100% + 6px)",left:0,gap:"6px",padding:"10px"},children:[(0,b.jsxs)("div",{style:{display:"flex",alignItems:"center",gap:"6px",fontSize:"13px",fontWeight:600},children:[(0,b.jsx)(aM,{name:"glasses",size:15}),a.name]}),(0,b.jsx)(F,{}),(0,b.jsx)(br,{vector:c.combinedCameraPosition,label:"Pos"})]}),x&&(0,b.jsx)(E,{style:{position:"absolute",top:"calc(100% + 6px)",left:0,gap:"2px"},children:bF.map(c=>(0,b.jsx)(u,{style:{fontSize:"12px",width:"100%",justifyContent:"start",borderRadius:"8px",padding:"6px 10px"},onClick:()=>{let b=aU();b?b(c):"none"===c?a.sem.deleteAll():a.sem.loadDefaultEnvironment(c),aQ({environment:c})},children:c.split("_").map(a=>a.charAt(0).toUpperCase()+a.slice(1)).join(" ")},c))})]}),(0,b.jsxs)(t,{children:[(0,b.jsx)(u,{title:"About IWER",onClick:()=>w(!v),children:(0,b.jsx)(aM,{name:"iwer",size:16})}),(0,b.jsx)(u,{title:"Report issues",onClick:()=>window.open("https://github.com/meta-quest/immersive-web-emulation-runtime/issues","_blank"),children:(0,b.jsx)(aM,{name:"bug",size:16})})]}),v&&(0,b.jsxs)(E,{style:{top:"50vh",left:"50vw",transform:"translate(-50%, -50%)",maxWidth:"240px",gap:"4px",padding:"16px"},children:[(0,b.jsx)("div",{style:{display:"flex",justifyContent:"end"},children:(0,b.jsx)(G,{$isRed:!0,onClick:()=>w(!1),children:(0,b.jsx)(aM,{name:"circle-x",size:14})})}),(0,b.jsx)("div",{style:{display:"flex",justifyContent:"center"},children:(0,b.jsx)(aM,{name:"iwer",size:72})}),(0,b.jsxs)("p",{style:{textAlign:"center",padding:"0 5px",margin:"0"},children:[(0,b.jsx)("b",{children:"Immersive Web Emulation Runtime"})," (IWER) is a free, open-source WebXR developer tool created by Meta Platforms, Inc."]}),(0,b.jsx)("table",{style:{width:"100%",borderCollapse:"collapse",display:"flex",justifyContent:"center",fontSize:"12px",padding:"8px"},children:(0,b.jsxs)("tbody",{children:[(0,b.jsxs)("tr",{children:[(0,b.jsx)(bD,{children:"IWER"}),(0,b.jsxs)(bE,{children:["v",a.version]})]}),(0,b.jsxs)("tr",{children:[(0,b.jsx)(bD,{children:"DevUI"}),(0,b.jsxs)(bE,{children:["v",a.devui.version]})]}),a.sem&&(0,b.jsxs)("tr",{children:[(0,b.jsx)(bD,{children:"SEM"}),(0,b.jsxs)(bE,{children:["v",a.sem.version]})]})]})}),(0,b.jsx)(s,{style:{borderRadius:p},onClick:()=>window.open("https://github.com/meta-quest/immersive-web-emulation-runtime/blob/main/LICENSE","_blank"),children:"MIT License"}),(0,b.jsx)(s,{style:{borderRadius:p},onClick:()=>window.open("https://github.com/meta-quest/immersive-web-emulation-runtime","_blank"),children:"View Source on GitHub"})]})]})};var bI=a.i(752203),bJ=a.i(954439);a.i(467831);var bK=a.i(346436);a.i(86920);var bL=a.i(162319);Symbol("@@iwer/devui/input-scene");class bM{constructor(a){this.xrDevice=a,this.combinedCameraPosition=new bI.cE,this.isPointerLocked=!1,this.vec3=new bI.cE,this.quat=new bI.as,this.quatB=new bI.as,this.quatInv=new bI.as,this.quatMouse=new bI.as,this.euler=new bI.FS,this.keyState={ShiftLeft:!1,KeyW:!1,KeyA:!1,KeyS:!1,KeyD:!1,ArrowUp:!1,ArrowDown:!1},this.lastTime=0,this.isInProgrammaticMode=!1,this.interactionsEnabled=!0,this.scene=new bI.P6,this.camera=new bI.zm(50,window.innerWidth/window.innerHeight,.1,40),this.playerRig=new bI.C9,this.cameraRig=new bI.C9,this.scene.add(this.playerRig),this.playerRig.add(this.cameraRig),this.cameraRig.position.fromArray(a.position.vec3),this.cameraRig.quaternion.fromArray(a.quaternion.quat),this.cameraRig.add(this.camera),this.camera.position.x-=a.ipd/2;let b=new bI.kE(new bI.qZ(.25,.27,32),new bI.p$({color:0xffffff,side:bI.de}));b.rotateX(-Math.PI/2),this.scene.add(b),this.renderer=new bJ.T({alpha:!0}),this.renderer.setPixelRatio(window.devicePixelRatio),this.renderer.setSize(window.innerWidth,window.innerHeight),this.renderer.setClearColor(0,0),this.renderer.domElement.style.position="fixed",this.renderer.domElement.style.top="50vh",this.renderer.domElement.style.left="50vw",this.renderer.domElement.style.transform="translate(-50%, -50%)",this.transformHandles=new Map,["left","right"].forEach(b=>{let c=new bK.f;c.scale.setScalar(.1),c.position.fromArray(a.controllers[b].position.vec3),c.quaternion.fromArray(a.controllers[b].quaternion.quat),this.cameraRig.attach(c),c.userData={defaultPosition:c.position.toArray(),defaultQuaternion:c.quaternion.toArray()},c.userData.setMode=a=>{var b,d;null==(d=(b=c.userData).modeCleanup)||d.call(b),c.userData.modeCleanup=c.bind(a),c.userData.mode=a},c.userData.setMode("translate"),c.space="local",this.transformHandles.set(b,c),c.addEventListener("click",()=>{"translate"===c.userData.mode?c.userData.setMode("rotate"):c.userData.setMode("translate")})}),window.transformHandles=this.transformHandles,this.mouseMoveHandler=b=>{if(!this.isPointerLocked||this.isInProgrammaticMode)return;let c=b.movementX||b.mozMovementX||b.webkitMovementX||0,d=b.movementY||b.mozMovementY||b.webkitMovementY||0;this.playerRig.rotation.y-=.002*c,this.cameraRig.rotation.x-=.002*d,a.quaternion.copy(this.cameraRig.getWorldQuaternion(this.quatMouse))},this.cameraRig.getWorldPosition(this.combinedCameraPosition),this.headsetDefaultPosition=this.cameraRig.position.clone(),this.headsetDefaultQuaternion=this.cameraRig.quaternion.clone(),this.forwardHtmlEvents=(0,bL.p)(this.renderer.domElement,()=>this.camera,this.scene).update,this.pointerLockChangeHandlerBound=this.pointerLockChangeHandler.bind(this),this.keyDownHandlerBound=this.keyDownHandler.bind(this),this.keyUpHandlerBound=this.keyUpHandler.bind(this),document.addEventListener("pointerlockchange",this.pointerLockChangeHandlerBound,!1),document.addEventListener("mozpointerlockchange",this.pointerLockChangeHandlerBound,!1),document.addEventListener("webkitpointerlockchange",this.pointerLockChangeHandlerBound,!1),document.addEventListener("keydown",this.keyDownHandlerBound,!1),document.addEventListener("keyup",this.keyUpHandlerBound,!1)}lockPointer(){!this.isInProgrammaticMode&&this.interactionsEnabled&&(this.renderer.domElement.requestPointerLock=this.renderer.domElement.requestPointerLock||this.renderer.domElement.mozRequestPointerLock||this.renderer.domElement.webkitRequestPointerLock,this.renderer.domElement.requestPointerLock())}pointerLockChangeHandler(){this.isPointerLocked=document.pointerLockElement===this.renderer.domElement||document.mozPointerLockElement===this.renderer.domElement||document.webkitPointerLockElement===this.renderer.domElement,this.isPointerLocked?document.addEventListener("mousemove",this.mouseMoveHandler,!1):document.removeEventListener("mousemove",this.mouseMoveHandler,!1)}keyDownHandler(a){let{keyState:b}=this;a.code in b&&(b[a.code]=!0),!this.isInProgrammaticMode&&(b.ShiftLeft&&b.ArrowUp&&(this.cameraRig.position.y+=.05),b.ShiftLeft&&b.ArrowDown&&(this.cameraRig.position.y-=.05))}keyUpHandler(a){let{keyState:b}=this;a.code in b&&(b[a.code]=!1)}movePlayerRig(a){let{playerRig:b,keyState:c,vec3:d}=this;d.set(!!c.KeyD-!!c.KeyA,0,!!c.KeyS-!!c.KeyW),d.lengthSq()>0&&c.ShiftLeft&&(d.normalize().multiplyScalar(2*a).applyQuaternion(b.quaternion),b.position.add(d))}resetDeviceTransforms(){let{playerRig:a,cameraRig:b,transformHandles:c}=this;b.position.copy(this.headsetDefaultPosition),b.quaternion.copy(this.headsetDefaultQuaternion),a.position.set(0,0,0),a.quaternion.set(0,0,0,1),c.forEach(a=>{a.position.fromArray(a.userData.defaultPosition),a.quaternion.fromArray(a.userData.defaultQuaternion)})}captureDefaultPose(){let a=this.cameraRig.getWorldPosition(this.vec3).toArray(),b=this.cameraRig.getWorldQuaternion(this.quat).toArray(),c={},d={};return this.transformHandles.forEach((a,b)=>{let e=a.getWorldPosition(this.vec3).toArray(),f=a.getWorldQuaternion(this.quat).toArray();c[b]={position:e,quaternion:f},d[b]={position:[...e],quaternion:[...f]}}),{headset:{position:a,quaternion:b},controllers:c,hands:d}}applyDefaultPose(a){let{headset:b,controllers:c,hands:d}=a;this.headsetDefaultPosition.fromArray(b.position),this.headsetDefaultQuaternion.fromArray(b.quaternion),this.quatInv.copy(this.headsetDefaultQuaternion).invert(),this.transformHandles.forEach((a,b)=>{var e;let f=null!=(e=null==c?void 0:c[b])?e:null==d?void 0:d[b];f&&(this.vec3.fromArray(f.position).sub(this.headsetDefaultPosition).applyQuaternion(this.quatInv),this.quat.fromArray(f.quaternion).premultiply(this.quatInv),a.userData.defaultPosition=this.vec3.toArray(),a.userData.defaultQuaternion=this.quat.toArray())}),this.resetDeviceTransforms(),this.combinedCameraPosition.copy(this.headsetDefaultPosition)}syncDeviceTransforms(){let{xrDevice:a,cameraRig:b,transformHandles:c}=this;a.position.copy(b.getWorldPosition(this.vec3)),a.quaternion.copy(b.getWorldQuaternion(this.quat)),c.forEach((b,c)=>{let d="controller"===a.primaryInputMode?a.controllers[c]:a.hands[c];d.position.copy(b.getWorldPosition(this.vec3)),d.quaternion.copy(b.getWorldQuaternion(this.quat))})}syncFromDevice(){let{xrDevice:a,playerRig:b,cameraRig:c,transformHandles:d}=this,e=a.position,f=a.quaternion;this.combinedCameraPosition.set(e.x,e.y,e.z),this.quatB.set(f.x,f.y,f.z,f.w),this.euler.setFromQuaternion(this.quatB,"YXZ"),b.position.set(e.x,0,e.z),b.rotation.set(0,this.euler.y,0),c.position.set(0,e.y,0),this.quat.setFromEuler(this.euler.set(0,this.euler.y,0,"YXZ")),c.quaternion.multiplyQuaternions(this.quat.invert(),this.quatB),b.updateMatrixWorld(!0),c.getWorldQuaternion(this.quatInv).invert(),d.forEach((b,d)=>{let e="controller"===a.primaryInputMode?a.controllers[d]:a.hands[d],f=this.vec3.set(e.position.x,e.position.y,e.position.z);c.worldToLocal(f),b.position.copy(f),this.quatB.set(e.quaternion.x,e.quaternion.y,e.quaternion.z,e.quaternion.w),this.quatB.premultiply(this.quatInv),b.quaternion.copy(this.quatB)})}setInteractionsEnabled(a){this.interactionsEnabled=a,!a&&this.isPointerLocked&&document.exitPointerLock()}renderScene(a){let b=this.xrDevice.fovy/Math.PI*180,c=!1;this.camera.fov!==b&&(this.camera.fov=b,c=!0);let d=this.xrDevice.canvasDimensions;if(d){let a=this.renderer.domElement;(a.width!==d.width||a.height!==d.height)&&(this.camera.aspect=d.width/d.height,this.renderer.setSize(d.width,d.height),c=!0)}c&&this.camera.updateProjectionMatrix(),this.isInProgrammaticMode||(this.isPointerLocked?this.cameraRig.getWorldPosition(this.combinedCameraPosition):(this.cameraRig.position.y=this.combinedCameraPosition.y,this.playerRig.position.x=this.combinedCameraPosition.x,this.playerRig.position.z=this.combinedCameraPosition.z)),this.forwardHtmlEvents(),this.transformHandles.forEach((b,c)=>{var d;let e=!!(null==(d=this.xrDevice.controllers[c])?void 0:d.connected);b.visible=e&&!this.isPointerLocked&&!this.isInProgrammaticMode,e&&b.update(a,this.camera)});let e=Math.min((a-this.lastTime)/1e3,.1);this.isInProgrammaticMode||(this.movePlayerRig(e),this.syncDeviceTransforms()),this.renderer.render(this.scene,this.camera),this.lastTime=a}get domElement(){return this.renderer.domElement}dispose(){this.renderer.dispose(),document.removeEventListener("pointerlockchange",this.pointerLockChangeHandlerBound,!1),document.removeEventListener("mozpointerlockchange",this.pointerLockChangeHandlerBound,!1),document.removeEventListener("webkitpointerlockchange",this.pointerLockChangeHandlerBound,!1),document.removeEventListener("mousemove",this.mouseMoveHandler,!1),document.removeEventListener("keydown",this.keyDownHandlerBound,!1),document.removeEventListener("keyup",this.keyUpHandlerBound,!1)}}let bN="2.3.0";var bO=a.i(883668);let bP=({xrDevice:a,inputLayer:d,shadowRoot:e})=>{let[f,g]=(0,K.useState)(!1),[h,i]=(0,K.useState)(a.controlMode);return(0,K.useEffect)(()=>{let b=()=>{g(!!(document.pointerLockElement||document.mozPointerLockElement||document.webkitPointerLockElement))};document.addEventListener("pointerlockchange",b,!1),document.addEventListener("mozpointerlockchange",b,!1),document.addEventListener("webkitpointerlockchange",b,!1);let c=a.onControlModeChange(a=>{i(a)});return()=>{document.removeEventListener("pointerlockchange",b,!1),document.removeEventListener("mozpointerlockchange",b,!1),document.removeEventListener("webkitpointerlockchange",b,!1),c()}},[a]),(0,b.jsx)(c.r,{target:e,disableCSSOMInjection:!0,children:(0,b.jsxs)("div",{style:{width:"100vw",height:"100vh",display:"flex",flexDirection:"column",justifyContent:"space-between",pointerEvents:"none"},children:["programmatic"===h&&(0,b.jsxs)(b.Fragment,{children:[(0,b.jsx)("div",{style:{position:"absolute",top:0,left:0,right:0,bottom:0,pointerEvents:"none",zIndex:999,boxShadow:"inset 0 0 20px 5px rgba(59, 130, 246, 0.5)"}}),(0,b.jsxs)("div",{style:{position:"absolute",bottom:"8px",left:"50%",transform:"translateX(-50%)",backgroundColor:"rgba(59, 130, 246, 0.9)",color:"white",padding:"6px 16px",borderRadius:"16px",fontSize:"12px",fontFamily:"system-ui, sans-serif",fontWeight:500,zIndex:1e3,display:"flex",alignItems:"center",gap:"6px",boxShadow:"0 2px 8px rgba(0,0,0,0.3)"},children:[(0,b.jsx)("span",{style:{fontSize:"14px"},children:"●"}),"Remote Control Active"]})]}),"programmatic"!==h&&(0,b.jsxs)(b.Fragment,{children:[(0,b.jsx)(bH,{xrDevice:a,inputLayer:d}),(0,b.jsx)(bC,{xrDevice:a,inputLayer:d,pointerLocked:f})]})]})})},bQ=({xrDevice:a,shadowRoot:d})=>{let[e,f]=K.default.useState(a.sessionOffered&&!a.activeSession);return K.default.useEffect(()=>{let b=setInterval(()=>{f(a.sessionOffered&&!a.activeSession)},1e3);return()=>{clearInterval(b)}},[]),(0,b.jsx)(c.r,{target:d,disableCSSOMInjection:!0,children:(0,b.jsxs)(t,{style:{zIndex:899,position:"fixed",top:"8px",display:"flex",flexDirection:"row",alignItems:"center",justifyItems:"space-between",left:"50vw",transform:e?"translateX(-50%)":"translateX(-50%) translateY(calc(-100% - 12px))",transition:"transform 0.2s ease-in-out",paddingLeft:"5px",gap:"3px"},children:[(0,b.jsx)(aM,{name:"iwer",size:24}),(0,b.jsx)(u,{onClick:()=>{a.grantOfferedSession()},style:{fontSize:"16px"},children:"Enter XR"})]})})};a.s(["DEFAULT_KEYMAP",0,aZ,"DevUI",0,class{constructor(a){this.version=bN,a.ipd=0,bB.getState().setInputMode(a.primaryInputMode),this.devUIContainer=document.createElement("div"),this.devUIContainer.style.position="fixed",this.devUIContainer.style.width="100vw",this.devUIContainer.style.height="100vh",this.devUIContainer.style.top="50vh",this.devUIContainer.style.left="50vw",this.devUIContainer.style.transform="translate(-50%, -50%)",this.devUIContainer.style.pointerEvents="none";let c=this.devUIContainer.attachShadow({mode:"open"});this.inputLayer=new bM(a),this.unsubscribeControlMode=a.onControlModeChange(a=>{this.inputLayer.isInProgrammaticMode="programmatic"===a,"programmatic"===a?(this.inputLayer.syncFromDevice(),this.inputLayer.setInteractionsEnabled(!1)):this.inputLayer.setInteractionsEnabled(!0)}),this.unsubscribeStateChange=a.onStateChange(()=>{this.inputLayer.isInProgrammaticMode&&this.inputLayer.syncFromDevice()}),(0,bO.createRoot)(c).render((0,b.jsx)(bP,{xrDevice:a,inputLayer:this.inputLayer,shadowRoot:c}));let d=()=>{let c=document.createElement("div");document.body.appendChild(c);let d=c.attachShadow({mode:"open"});(0,bO.createRoot)(d).render((0,b.jsx)(bQ,{xrDevice:a,shadowRoot:d}))};document.body?d():window.onload=d}render(a){this.inputLayer.renderScene(a)}applyDefaultPose(a){this.inputLayer.applyDefaultPose(a)}dispose(){this.unsubscribeControlMode(),this.unsubscribeStateChange(),this.inputLayer.dispose()}get devUICanvas(){return this.inputLayer.domElement}},"IWE_PREFS_CHANNEL",0,aP,"VERSION",0,bN,"emitPrefsPatch",0,aQ,"emitPrefsPatchDebounced",0,function(a,b=200){"u">typeof window&&a&&(aS={...null!=aS?aS:{},...a},null!=aR&&clearTimeout(aR),aR=setTimeout(()=>{let a=aS;aS=null,aR=null,a&&aQ(a)},b))},"getEnvironmentLoader",0,aU,"setEnvironmentLoader",0,function(a){aT=a},"useKeyMapStore",0,a$],601756)}]);