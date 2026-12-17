"use strict";
const $=id=>document.getElementById(id);
const names={AT:"Austria",BE:"Belgia",BG:"Bułgaria",HR:"Chorwacja",CY:"Cypr",CZ:"Czechy",DK:"Dania",EE:"Estonia",FI:"Finlandia",FR:"Francja",DE:"Niemcy",EL:"Grecja",HU:"Węgry",IE:"Irlandia",IT:"Włochy",LV:"Łotwa",LT:"Litwa",LU:"Luksemburg",MT:"Malta",NL:"Niderlandy",PL:"Polska",PT:"Portugalia",RO:"Rumunia",SK:"Słowacja",SI:"Słowenia",ES:"Hiszpania",SE:"Szwecja",EU27_2020:"UE-27"};
const metrics={
  hicp:{text:"Inflacja HICP r/r",desc:"Roczna zmiana cen konsumpcyjnych według HICP.",bounds:[0,2,4,6],colors:["#5885b3","#cfeae5","#6dc8b6","#168f7e","#05585a"]},
  unemployment:{text:"Bezrobocie",desc:"Stopa bezrobocia jako % populacji aktywnej zawodowo; dane wyrównane sezonowo.",bounds:[3,5,7,10],colors:["#e0e8ff","#b7c8f4","#8298df","#5a70c3","#384895"]},
  gdp:{quarter:true,text:"Realny PKB kw./kw.",desc:"Zmiana realnego PKB wobec poprzedniego kwartału; dane wyrównane sezonowo i kalendarzowo.",bounds:[-1,0,0.5,1.5],colors:["#b35b36","#e9ae83","#e0ebe2","#76c6ae","#08695d"]},
  wages:{quarter:true,text:"Wynagrodzenia godzinowe r/r",desc:"Roczna zmiana nominalnych wynagrodzeń brutto za godzinę (przemysł, budownictwo i usługi, NACE B–S; dane skorygowane o kalendarz). To dynamika, nie pensja na rękę ani siła nabywcza.",bounds:[0,3,6,9],colors:["#f4d2be","#e5e0f8","#afa1e3","#8068bd","#51358d"]}
};
let data=JSON.parse($("fallback").textContent),pick="b";
const geometry=JSON.parse($("geometry").textContent).paths;
const fmt=new Intl.NumberFormat("pl-PL",{minimumFractionDigits:1,maximumFractionDigits:1});
const f=n=>n==null?"—":fmt.format(n===0?0:n);
const diff=(a,b)=>a==null||b==null?null:Math.round((a-b)*1e6)/1e6;
const signed=n=>n==null?"—":(n>0?"+":"")+f(n);
const unit=(n,u)=>n==null?"—":f(n)+u;
const svg=(target,tag,attrs,text)=>{const el=document.createElementNS("http://www.w3.org/2000/svg",tag);for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);if(text!=null)el.textContent=text;target.append(el);return el};
const num=(v,g,m)=>v[g]?.[m]?.[0]??null;
const sState=()=>({a:$("a").value,b:$("b").value,k:$("metric").value,m:$("month").value});
const color=(k,v)=>{const M=metrics[k];return v==null?"#9eaeba":M.colors[M.bounds.filter(l=>v>=l).length]};
const params=new URLSearchParams(location.search);
const initKey=(key,choices,fallback)=>choices.includes(params.get(key))?params.get(key):fallback;
const countryList=Object.keys(names).filter(x=>x!=="EU27_2020").sort((a,b)=>names[a].localeCompare(names[b],"pl")).concat("EU27_2020");
function fill(id,items,selection){
  const el=$(id);el.replaceChildren();for(const [value,name] of items){const o=document.createElement("option");o.value=value;o.textContent=name;el.append(o);}el.value=selection;
}
fill("a",countryList.map(g=>[g,names[g]]),initKey("a",countryList,"PL"));
fill("b",countryList.map(g=>[g,names[g]]),initKey("b",countryList,$("a").value==="DE"?"CZ":"DE"));
if($("a").value===$("b").value)$("b").value=$("a").value==="DE"?"CZ":"DE";
$("metric").value=initKey("k",Object.keys(metrics),"hicp");
function choose(side,g){
  const other=side==="a"?"b":"a", old=$(side).value;
  if(g===$(other).value)$(other).value=old;
  $(side).value=g;render($("month").value);
}
const shapes={};
function installShape(el,g){
  const title=svg(el,"title",{},names[g]||g);
  if(!names[g])return;
  el.setAttribute("role","button");el.setAttribute("tabindex","0");
  el.addEventListener("click",()=>choose(pick,g));
  el.addEventListener("keydown",ev=>{if(ev.key===" "||ev.key==="Enter"){ev.preventDefault();choose(pick,g);}});
  (shapes[g]??=[]).push([el,title]);
}
for(const [g,d] of Object.entries(geometry)){
  const el=svg($("map"),"path",{d,fill:"#cdd8dd"});
  installShape(el,g);
}
// Visible targets for countries whose real polygons can be too small to tap.
for(const [g,lon,lat] of [["MT",14.4,35.9],["LU",6.13,49.75]]){
  const proj=x=>Math.log(Math.tan(Math.PI/4+x*Math.PI/360));
  const el=svg($("map"),"circle",{class:"marker",cx:(lon+26)*13,cy:15+(proj(72)-proj(lat))*550,r:10});
  installShape(el,g);
}
function trend(periods,v,a,b,selected){
  const chart=$("trend"),restoreFocus=document.activeElement?.id==="trend-control";
  chart.replaceChildren();
  chart.setAttribute("aria-label","Trend: "+names[a]+" i "+names[b]+", "+periods[0]+" do "+periods.at(-1));
  const all=periods.flatMap(t=>[num(v,a,t),num(v,b,t)]).filter(Number.isFinite);
  let min=Math.floor(Math.min(...all)),max=Math.ceil(Math.max(...all));if(max===min)max++;
  const left=36,plotWidth=327;
  const x=i=>left+i*plotWidth/Math.max(1,periods.length-1),y=n=>169-(n-min)/(max-min)*145;
  for(let i=0;i<5;i++){const n=min+(max-min)*i/4;svg(chart,"line",{x1:35,x2:368,y1:y(n),y2:y(n),stroke:"#dce7ed"});svg(chart,"text",{x:30,y:y(n)+4,"text-anchor":"end","font-size":11,fill:"#435d6e"},f(n));}
  const indexes=[0,Math.floor(periods.length/2),periods.length-1];
  for(const i of new Set(indexes))svg(chart,"text",{x:x(i),y:193,"text-anchor":i===0?"start":i===periods.length-1?"end":"middle","font-size":11,fill:"#435d6e"},periods[i]);
  const selectedIndex=periods.indexOf(selected);
  const marker=(i,col,dash)=>svg(chart,"line",{x1:x(i),x2:x(i),y1:20,y2:169,stroke:col,"stroke-dasharray":dash});
  marker(selectedIndex,"#748a98","2 3");
  const series=[[a,"#087566","0"],[b,"#5848aa","7 5"]];
  for(const [g,col,dash] of series){
    let pen=false;
    const d=periods.map((t,i)=>{const n=num(v,g,t);if(n==null){pen=false;return "";}const point=(pen?"L":"M")+x(i)+" "+y(n);pen=true;return point;}).join(" ");
    svg(chart,"path",{d,fill:"none",stroke:col,"stroke-width":3,"stroke-dasharray":dash});
    const n=num(v,g,selected);
    if(n!=null)svg(chart,"circle",{cx:x(selectedIndex),cy:y(n),r:4.5,fill:col,stroke:"white"});
  }
  const preview=marker(selectedIndex,"#425775","4 3");
  const dots=series.map(([,col])=>svg(chart,"circle",{r:4.5,fill:col,stroke:"white"}));
  const choice=periods.filter(t=>num(v,a,t)!=null&&num(v,b,t)!=null);
  const chosen=choice.indexOf(selected);
  const valueText=(g,t)=>{const row=v[g]?.[t];return row?unit(row[0],"%")+(row[1]?" ["+row[1]+"]":""):"brak danych";};
  const description=t=>t+"; "+names[a]+": "+valueText(a,t)+"; "+names[b]+": "+valueText(b,t);
  const hit=svg(chart,"rect",{id:"trend-control",x:left-6,y:12,width:plotWidth+12,height:164,fill:"transparent",tabindex:0,role:"slider","aria-label":"Okres na wykresie porównawczym","aria-describedby":"trend-instructions","aria-orientation":"horizontal","aria-valuemin":0,"aria-valuemax":Math.max(0,choice.length-1),"aria-valuenow":Math.max(0,chosen),"aria-valuetext":description(selected)});
  function show(i){
    const t=periods[i],isPreview=i!==selectedIndex;
    for(const el of [preview,...dots])el.setAttribute("visibility",isPreview?"visible":"hidden");
    preview.setAttribute("x1",x(i));preview.setAttribute("x2",x(i));
    for(let j=0;j<series.length;j++){
      const n=num(v,series[j][0],t);
      if(n==null){dots[j].setAttribute("visibility","hidden");continue;}
      dots[j].setAttribute("cx",x(i));dots[j].setAttribute("cy",y(n));
    }
    $("trend-readout").textContent=description(t)+(choice.includes(t)?"":" · Niepełny okres");
  }
  function hovered(ev){
    const rect=hit.getBoundingClientRect();
    const relative=(ev.clientX-rect.left)/rect.width*(plotWidth+12)-6;
    return Math.max(0,Math.min(periods.length-1,Math.round(relative/plotWidth*(periods.length-1))));
  }
  function select(t){
    if(!choice.includes(t)||t===selected)return;
    userChanged=true;
    render(t);
  }
  hit.addEventListener("pointermove",ev=>{if(ev.pointerType!=="touch")show(hovered(ev));});
  hit.addEventListener("pointerleave",()=>show(selectedIndex));
  hit.addEventListener("click",ev=>{const i=hovered(ev);show(i);select(periods[i]);});
  hit.addEventListener("blur",()=>show(selectedIndex));
  hit.addEventListener("keydown",ev=>{
    const moves={ArrowLeft:chosen-1,ArrowDown:chosen-1,ArrowRight:chosen+1,ArrowUp:chosen+1,Home:0,End:choice.length-1};
    if(!Object.hasOwn(moves,ev.key))return;
    ev.preventDefault();
    select(choice[Math.max(0,Math.min(choice.length-1,moves[ev.key]))]);
  });
  show(selectedIndex);
  if(restoreFocus)hit.focus({preventScroll:true});
}
function render(want){
  const {a,b,k}=sState(),v=data.metrics[k].values,M=metrics[k];
  const common=Object.keys(v[a]).filter(t=>num(v,b,t)!=null).sort();
  const m=common.includes(want)?want:common.at(-1);
  fill("month",[...common].reverse().map(t=>[t,t]),m);
  const periodName=M.quarter?"Kwartał":"Miesiąc";
  $("period-label").textContent=periodName;$("period-heading").textContent=periodName;
  $("trend-title").textContent=M.quarter?"Trend kwartalny":"Trend miesięczny";
  $("coverage").textContent="Wspólny zakres pary: "+common[0]+" – "+common.at(-1)+" · "+common.length+(M.quarter?" kw.":" mies.");
  const A=num(v,a,m),B=num(v,b,m),g=diff(A,B);
  $("pair-title").textContent=names[a]+" · "+names[b];$("definition").textContent=M.desc;
  const flagged=c=>v[c][m][1]?" ["+v[c][m][1]+"]":"";
  $("label-a").textContent=names[a]+flagged(a);$("label-b").textContent=names[b]+flagged(b);
  $("value-a").textContent=unit(A,"%");$("value-b").textContent=unit(B,"%");
  $("gap").textContent="A − B: "+signed(g)+" pkt proc. "+(g===0?"Wartości są równe.":(g>0?"Wartość wyższa dla A.":"Wartość niższa dla A."));
  $("map-caption").textContent=M.text+" · "+m+" · wartości w %";
  $("legend").replaceChildren();
  const limits=M.bounds;
  const ranges=["< "+limits[0],...limits.slice(1).map((max,i)=>limits[i]+" do < "+max),"≥ "+limits.at(-1),"Brak danych / poza UE"];
  ranges.forEach((s,i)=>{const tag=document.createElement("span");tag.className="swatch";const sw=document.createElement("i");sw.style.background=[...M.colors,"#9eaeba"][i];tag.append(sw,document.createTextNode(s));$("legend").append(tag);});
  for(const [code,nodes] of Object.entries(shapes)){
    const val=num(v,code,m),side=code===a?"a":code===b?"b":"";
    for(const [el,title] of nodes){el.setAttribute("fill",color(k,val));el.setAttribute("data-side",side);const l=names[code]+": "+(val==null?"brak danych":f(val)+"%")+(side?" · kraj "+side.toUpperCase():"");el.setAttribute("aria-label",l);title.textContent=l;}
  }
  $("th-a").textContent=names[a]+" [%]";$("th-b").textContent=names[b]+" [%]";
  $("history").replaceChildren();
  const cell=(c,t)=>v[c][t]?f(v[c][t][0])+(v[c][t][1]?" ["+v[c][t][1]+"]":""):"—";
  for(const t of [...common].reverse()){
    const row=document.createElement("tr");if(t===m)row.dataset.selected="true";[t,cell(a,t),cell(b,t),signed(diff(num(v,a,t),num(v,b,t)))].forEach((value,i)=>{const c=document.createElement(i?"td":"th");if(!i){c.scope="row";if(t===m)c.setAttribute("aria-current","date");}c.textContent=value;row.append(c)});$("history").append(row);
  }
  // Draw all calendar months represented across the pair; break lines across missing observations.
  const months=[...new Set([...Object.keys(v[a]),...Object.keys(v[b])])].sort();
  trend(months,v,a,b,m);
  $("source").href=data.metrics[k].url;
  const series=data.metrics[k];
  const stamp=new Intl.DateTimeFormat("pl-PL",{dateStyle:"medium",timeStyle:"short",timeZone:"Europe/Warsaw"}).format(new Date(series.retrieved??data.retrieved));
  $("source-status").textContent=(data.fallback||series.fallback?"Migawka zapasowa Eurostatu: ":"Odczyt Eurostatu: ")+stamp+" (czas polski).";
  const q=new URLSearchParams({a,b,k,m});history.replaceState(null,"","?"+q);
}
for(const side of ["a","b"]){
  const el=$(side);el.dataset.last=el.value;
  el.addEventListener("change",()=>{const other=$(side==="a"?"b":"a");if(el.value===other.value)other.value=el.dataset.last;render($("month").value);});
  $("pick-"+side).addEventListener("click",()=>{pick=side;for(const z of ["a","b"])$("pick-"+z).setAttribute("aria-pressed",String(z===side));});
}
const oldRender=render;
render=want=>{oldRender(want);for(const side of ["a","b"])$(side).dataset.last=$(side).value;};
$("metric").addEventListener("change",()=>render($("month").value));
$("month").addEventListener("change",()=>render($("month").value));
$("swap").addEventListener("click",()=>choose("a",$("b").value));
$("latest").addEventListener("click",()=>render(null));
$("csv").addEventListener("click",()=>{
  const {a,b,k,m}=sState(),v=data.metrics[k].values;
  const quarter=metrics[k].quarter;
  const lines=[[quarter?"quarter":"month",quarter?"selected_quarter":"selected_month","metric","country_a","country_b","a_pct","a_flag","b_pct","b_flag","a_minus_b_pp"]];
  for(const t of Object.keys(v[a]).filter(t=>v[b][t]).sort())lines.push([t,m,k,a,b,...v[a][t],...v[b][t],diff(v[a][t][0],v[b][t][0])]);
  const url=URL.createObjectURL(new Blob([lines.map(line=>line.join(",")).join("\r\n")+"\r\n"],{type:"text/csv;charset=utf-8"}));
  const link=document.createElement("a");link.href=url;link.download="euroradar-"+a+"-"+b+"-"+k+".csv";document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
data.fallback=true;render(params.get("m"));
if(location.protocol==="https:"||location.protocol==="http:")fetch("/api/europe",{headers:{Accept:"application/json"}}).then(r=>{if(!r.ok)throw Error();return r.json();}).then(fresh=>{
  if(!Object.keys(metrics).every(k=>fresh?.metrics?.[k]?.values)||!Number.isFinite(Date.parse(fresh.retrieved)))return;
  const current=$("month").value;
  const wasLatest=current===$("month").options[0]?.value&&!params.has("m")&&!userChanged;
  data=fresh;render(wasLatest?null:current);
}).catch(()=>{});
let userChanged=false;
for(const el of [$("a"),$("b"),$("metric"),$("month"),$("swap"),$("latest"),$("map")])for(const event of ["click","change","keydown"])el.addEventListener(event,()=>{userChanged=true;});
