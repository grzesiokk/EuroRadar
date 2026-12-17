const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const snapshot=JSON.parse(fs.readFileSync("europe/snapshot.json","utf8")),geometry=fs.readFileSync("europe/map.json","utf8");
const doc={activeElement:null};
class Node{
  constructor(tag=""){this.tag=tag;this.children=[];this.handlers={};this.attributes={};this.dataset={};this.style={};this.value="";}
  get id(){return this.attributes.id}
  get options(){return this.children}
  append(...nodes){this.children.push(...nodes)}
  replaceChildren(){if(this.children.includes(doc.activeElement))doc.activeElement=null;this.children=[]}
  setAttribute(k,v){this.attributes[k]=v}
  addEventListener(k,v){(this.handlers[k]??=[]).push(v)}
  emit(k,event={}){for(const handler of this.handlers[k]??[])handler(event)}
  getBoundingClientRect(){return {left:20,width:339}}
  focus(){doc.activeElement=this}
}
const ids={};for(const [,id] of fs.readFileSync("europe/index.html","utf8").matchAll(/id="([\w-]+)"/g))ids[id]=new Node;
ids.fallback.textContent=JSON.stringify(snapshot);ids.geometry.textContent=geometry;
doc.getElementById=id=>ids[id];doc.createElement=t=>new Node(t);doc.createElementNS=(_,t)=>new Node(t);doc.createTextNode=t=>({textContent:t});
let url;
vm.runInNewContext(fs.readFileSync("europe/ui.js","utf8"),{document:doc,Intl,URLSearchParams,location:{search:"?a=PL&b=CZ&k=gdp",protocol:"file:"},history:{replaceState:(_,__,v)=>{url=v}}});
const handle=()=>ids.trend.children.find(n=>n.id==="trend-control");
const periods=Object.keys(snapshot.metrics.gdp.values.PL).filter(t=>t in snapshot.metrics.gdp.values.CZ).sort();
assert.equal(ids["period-label"].textContent,"Kwartał");
assert.equal(ids.month.value,periods.at(-1));
assert.equal(handle().attributes.role,"slider");
assert.match(handle().attributes["aria-valuetext"],/Polska: .*Czechy:/);
const initial=url;
handle().emit("pointermove",{pointerType:"mouse",clientX:26});
assert.ok(ids["trend-readout"].textContent.startsWith(periods[0]));
assert.equal(url,initial,"hover only previews");
handle().emit("pointerleave");
assert.ok(ids["trend-readout"].textContent.startsWith(periods.at(-1)));
handle().emit("click",{clientX:26});
assert.equal(ids.month.value,periods[0]);
assert.ok(ids["map-caption"].textContent.includes(periods[0]));
assert.equal(new URLSearchParams(url).get("m"),periods[0]);
assert.equal(ids.history.children.find(n=>n.dataset.selected==="true").children[0].textContent,periods[0]);
const prev=handle();prev.focus();prev.emit("keydown",{key:"ArrowRight",preventDefault(){}});
assert.equal(ids.month.value,periods[1]);
assert.equal(doc.activeElement,handle());
handle().emit("keydown",{key:"End",preventDefault(){}});
assert.equal(ids.month.value,periods.at(-1));
ids.metric.value="hicp";ids.metric.emit("change");
assert.equal(ids["period-label"].textContent,"Miesiąc");
assert.match(ids.month.value,/^\d{4}-\d{2}$/);
assert.match(handle().attributes["aria-valuetext"],/^\d{4}-\d{2}; Polska:/);
handle().emit("click",{clientX:26,pointerType:"touch"});
assert.ok(ids["map-caption"].textContent.includes(ids.month.value));
console.log("EuroRadar: hover, klik/dotyk, strzałki, zachowanie fokusu, mapa, URL, tabela i oba typy okresów — OK.");
