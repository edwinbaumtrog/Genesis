// Python liefert alle möglichen Zustände des Zwei-Schalter-Demonstrators.
const $=id=>document.getElementById(id);
const show=(id,v)=>{$(id).textContent=String(v)};
const html=(id,v)=>{$(id).innerHTML=v};
const selected=(id,on)=>$(id).setAttribute("aria-pressed",String(on));
const on=(id,fn)=>$(id).onclick=fn;
const fmt=(x,k=2)=>Number(x).toLocaleString("de-DE",{minimumFractionDigits:k,maximumFractionDigits:k});
const where=s=>s.split("").map((b,i)=>"ABCDEF"[i]+" "+(b==="1"?"an":b==="0"?"aus":"egal")).join(" · ");
const stateName=v=>v?"offen":"zu";
const badge=(s)=>'<span class="bits">'+[...s].map((x,i)=>'<span class="bit '+(x==="1"?"y":x==="0"?"n":"")+'">'+"ABCDEF"[i]+" "+(x==="1"?"an":x==="0"?"aus":"egal")+'</span>').join("")+'</span>';
const describe=s=>s.split("").map((b,i)=>b==="*"?"":"ABCDEF"[i]+(b==="1"?" muss an sein":" muss aus sein")).filter(Boolean).join(" und ")||"Die Tür ist immer offen";
const modes=["door","repair","inquire","results"];
function selectTab(name){
 for(const k of modes){selected("tab-"+k,k===name);$(k).hidden=k!==name}
}
for(const k of modes)on("tab-"+k,()=>selectTab(k));

const {demo,memory,journey,results}=DATA;
let kind="simple",historyBits="01--",setting="11",tip="",seen=["00","10"],currentPlan="",actions=[];
const model=()=>demo.graph[historyBits];
const doorAt=s=>demo.answers[kind][demo.order.indexOf(s)];
const toggle=(s,i)=>s.slice(0,i)+(s[i]==="1"?"0":"1")+s.slice(i+1);
const observe=s=>historyBits[demo.order.indexOf(s)];
const openUnder=(rule,s)=>[...rule].every((r,i)=>r==="*"||r===s[i]);
function begin(type="simple",empty=false){
 kind=type;historyBits=empty?"----":"01--";setting=empty?"00":"11";tip="";
 seen=empty?[]:["00","10"];actions=[];currentPlan="";paint();
}
function pick(s){
 setting=s;tip="";paint();
}
function tryDoor(){
 if(observe(setting)!=="-")return;
 let prev=model(),q=prev.questions[setting],i=demo.order.indexOf(setting);
 const actual=doorAt(setting);
 historyBits=historyBits.slice(0,i)+(actual?"1":"0")+historyBits.slice(i+1);
 seen.push(setting);
 tip=where(setting)+" → "+stateName(actual)+". ";
 if(!model().names.length){
  tip+="Die bisherige Erklärung erwartete das Gegenteil. Keine unserer neun Regeln passt zu allen Beobachtungen.";
 }else if(!Math.min(q.yes,q.no)){
  tip+="Das war bei allen übrigen Erklärungen gleich. Keine davon fällt weg.";
 }else{
  tip+=(prev.names.length-model().names.length)+" "+(prev.names.length-model().names.length===1?"Erklärung entfällt.":"Erklärungen entfallen.");
 }
 actions=[];currentPlan="";paint();
}
function paint(){
 const d=model(), count=d.names.length, q=d.questions[setting], tried=observe(setting)!=="-";
 const answer=tried?doorAt(setting):null;
 for(const i of [0,1]){
  const enabled=setting[i]==="1";
  selected("s"+i,enabled);show("v"+i,enabled?"An":"Aus");
  $("knob"+i).setAttribute("cx",enabled?126:94);
  for(const name of ["led","knob"])$(name+i).setAttribute("fill",enabled?"#ffbb64":"#91a9a7");
 }
 $("leaf").setAttribute("d",answer?"M282 29L322 43V173L282 187Z":"M282 29H386V187H282Z");
 $("handle").setAttribute("cx",answer?313:369);
 $("resultDoor").setAttribute("fill",answer?"#8aefbf":"#ffcc80");
 show("resultDoor",answer===null?"?":answer?"Auf":"Zu");
 show("outcome",answer===null?"Noch nicht getestet":answer?"Tür ist offen":"Tür bleibt zu");
 $("probe").disabled=tried;
 const rem=demo.order.filter(s=>observe(s)==="-");
 $("suggest").disabled=!d.chosen;
 show("suggest",d.chosen?"Genesis wählt":"Keine offene Frage");
 show("probe",tried?"Schon geprüft":count===1?"Regel überprüfen":"Tür prüfen");
 show("ruleCount",fmt(count,0)+" von 9 Regeln");
 html("observations",seen.length?seen.map(s=>'<div class="entry">'+badge(s)+'<span class="chip '+(doorAt(s)?"good":"muted")+'">Tür '+stateName(doorAt(s))+'</span></div>').join(""):'<small>Noch keine Beobachtung. Die erste Stellung ist eine freie Wahl.</small>');
 html("hypotheses",count===0?'<p>Es passt keine Regel mehr. Genesis meldet einen Widerspruch und plant nicht weiter.</p>':
 d.names.map(r=>'<div class="box"><div class="row">'+badge(r)+'<span class="chip '+(openUnder(r,setting)?"good":"muted")+'">'+(openUnder(r,setting)?"Offen":"Zu")+'</span></div><div class="track-label">'+describe(r)+'.</div></div>').join(""));
 let reason="";
 if(count===0)reason="Ein neues Modell wäre nötig, etwa eine Regel mit zwei alternativen Öffnungswegen. Genesis erweitert seine Sprache hier nicht selbst.";
 else if(count===1){
  reason=rem.length?"Unter unseren Annahmen steht die Regel fest. Teste zur Kontrolle noch "+where(rem[0])+".":"Alle vier Stellungen sind geprüft. Die Regel erklärt jede Beobachtung an dieser Tür.";
 }else if(count===2&&d.chosen==="11"&&historyBits.startsWith("01")){
  reason="Die Regeln streiten nur darüber, ob B aus sein muss. A an, B an entscheidet das. Bei A aus, B an erwarten beide eine geschlossene Tür.";
 }else if(d.chosen){
  reason="Genesis würde "+where(d.chosen)+" wählen. Damit trennt es die übrigen Regeln möglichst gleichmäßig. Vor der ersten Beobachtung sind alle Stellungen gleich gut.";
 }
 $("insight").className=count?"hint":"hint error";
 html("insight",'<strong>'+(count===0?"Widerspruch":count===1?"Eine Erklärung bleibt":kind==="outside"?"Andere Tür · neue Prüfung":"Welche Frage lohnt sich?")+'</strong>'+(tip?'<p>'+tip+'</p>':'')+reason);
 let info=count?"Bei dieser Stellung erwarten "+q.yes+" Regeln „offen“ und "+q.no+" „zu“.":"Es gibt keine passende Vorhersage mehr.";
 if(tried)info="Diese Stellung wurde bereits geprüft. Die Tür ist "+stateName(answer)+".";
 else if(count&&q.yes*q.no===0)info+=" Ein Test unterscheidet keine Regeln. Er kann die Annahmen prüfen.";
 else if(count)info+=" Der Versuch schließt mindestens "+Math.min(q.yes,q.no)+" aus.";
 show("probeInfo",info);
 show("xor",kind==="outside"?"Zur ersten Tür":"Andere Tür testen");
 $("planBox").hidden=count!==1;
 if(count===1){
  const r=d.names[0];
  if(currentPlan!==r){currentPlan=r;actions=[]}
  drawPlan();
 }
}
function drawPlan(){
 const start=kind==="outside"?"11":"01";
 const current=actions.reduce((s,i)=>toggle(s,i),start);
 const missing=[0,1].filter(i=>currentPlan[i]!=="*"&&current[i]!==currentPlan[i]);
 const done=!missing.length;
 html("todo",'<div class="row">Aktuell '+badge(current)+'</div><div class="row">Ziel '+badge(currentPlan)+'</div>');
 show("donePlan",done?"Prüfung: Tür "+stateName(doorAt(current))+". "+actions.length+" Schalter umgelegt.":
 "Noch "+missing.length+(missing.length===1?" Schalter stimmt":" Schalter stimmen")+" nicht mit dem Ziel überein.");
 show("doPlan",done?"Plan zurücksetzen":"Schritt "+(actions.length+1)+": "+"AB"[missing[0]]+(current[missing[0]]==="1"?" ausschalten":" einschalten"));
 $("doPlan").onclick=()=>{if(done)actions=[];else actions.push(missing[0]);drawPlan()};
}
for(const i of [0,1])on("s"+i,()=>pick(toggle(setting,i)));
on("probe",tryDoor);
on("suggest",()=>{const q=model().chosen;if(q){pick(q);tip="Genesis wählt "+where(q)+". Erst „Tür prüfen“ gibt die Antwort.";paint()}});
on("restart",()=>begin());
on("startEmpty",()=>begin(kind,true));
on("xor",()=>begin(kind==="simple"?"outside":"simple"));
on("challenge",()=>{begin("outside");tryDoor();pick("01");tip="Eine Regel übrig. Jetzt kommt der Kontrollversuch. Prüfe die Tür.";paint();selectTab("door")});

let mem=0;
function memoryView(i){
 const total=memory.trace.length;
 mem=Math.min(Math.max(0,i),total+1);
 const trials=memory.trace.slice(0,Math.max(0,mem-1)),current=trials.at(-1),solved=mem===total+1;
 html("memoryRule","<div><p class='sub'>"+(mem===0?"Vollständig gelernt":solved?"Rekonstruierte Regel":"Übrig gebliebene Voraussetzung")+"</p>"+badge(mem===0||solved?memory.learned:memory.retained)+"</div>"+
 (mem>0&&!solved?"<div class='sub'>„Egal“ ist jetzt nur eine Vermutung. Aus den verbliebenen Bedingungen und "+trials.length+" neuen Beobachtungen ergeben sich noch "+(current?current.left:27)+" mögliche Regeln.</div>":""));
 let msg=mem===0?"<strong>Genesis kennt die Tür.</strong>Sie braucht A an und B aus. C und D haben keinen Einfluss. Wir löschen die zweite Bedingung, ohne Genesis zu sagen, welche es war.":
 mem===1?"<strong>Eine Lücke, noch kein Fehlersignal.</strong>Genesis erwartet jetzt eine offene Tür, sobald A an ist. Es prüft seine eigenen Zusagen in zufälliger Reihenfolge.":
 current.probe?(current.result?"<strong>Der erste Versuch klappt.</strong>Das beschädigte Wissen hat eine richtige Antwort geliefert. Der Fehler ist noch nicht erkennbar.":"<strong>Erwartet: offen. Tatsächlich: zu.</strong>A allein genügt offenbar nicht. Genesis hält an A fest, lässt aber weitere Bedingungen zu."):
 solved?"<strong>Die fehlende Bedingung ist zurück.</strong>Nur A an und B aus erklärt alle neuen Daten und passt zum verbliebenen Wissen.":
 "<strong>"+current.left+" Erklärungen bleiben.</strong>Der nächste Versuch soll möglichst viele davon ausschließen – unabhängig davon, wie die Tür reagiert.";
 $("memExplanation").className=current&&current.probe&&!current.result?"hint tone":"hint";
 html("memExplanation",msg);$("memBack").disabled=mem===0;
 show("memNext",mem===0?"Bedingung löschen":solved?"Erneut abspielen":memory.trace[mem-1].probe?"Öffnung prüfen":"Nächste Frage testen");
 show("memCaption","Beispiel mit Startwert "+memory.seed+" aus dem Gedächtnisversuch. Jeder Eintrag ist ein tatsächlicher Versuch aus dem Python-Protokoll.");
 html("memLog",trials.length?trials.map(e=>'<div class="box" style="margin-bottom:9px"><div class="row">'+badge(e.state)+'<b>'+stateName(e.result)+'</b></div><div class="sub">'+(e.probe?"Erwartet: offen"+(e.result?" · stimmt":" · Widerspruch"):"Vorher: "+e.yes+" für offen, "+e.no+" für zu")+" · "+e.left+(e.left===1?" Regel":" Regeln")+'</div></div>').join(""):'<small>Alte Erfahrungsbeispiele werden bei der Löschung nicht übernommen.</small>');
 show("memSummary",solved?"Dieser Fall: "+memory.kept+" Versuche mit Restwissen, "+memory.reset+" nach vollständigem Neustart bei denselben ersten Kontrollen. Die Mittelwerte stehen unter Ergebnisse.":"Neue Versuche: "+trials.length+" von "+total+". Die überprüfte Regel sehen wir erst wieder, wenn eine Erklärung übrig ist.");
}
on("memBack",()=>memoryView(mem-1));on("memNext",()=>memoryView(mem>memory.trace.length?0:mem+1));on("memReset",()=>memoryView(0));
let moment=0;
function frame(k){
 const total=journey.events.length;
 moment=Math.max(0,Math.min(k,total));
 const it=journey.frames[moment],chosen=it.choice, r=it.topics.find(a=>a.name===chosen);
 show("clock",moment+" von "+total+" Fragen");
 show("which",chosen?"Nächste Wahl: "+chosen:"Alle drei Türen sind erklärt");
 html("rooms",it.topics.map(t=>{
   let q=t.next,d=q?100*q.yes/(q.yes+q.no):0;
   return '<div class="box '+(t.name===chosen?"chosen":"")+'"><div class="row"><h3>'+t.name+'</h3><span class="tag">'+t.n+' Schalter</span></div><div>'+t.count+(t.count===1?" Regel":" Regeln")+'</div>'+
    (q?'<div class="sub">Test: '+where(q.state)+'</div><div class="splitbar"><i style="width:'+d+'%"></i></div><div class="sub">'+q.yes+' offen · '+q.no+' zu</div>':
    '<span class="good">Gelernt: '+where(t.rule)+'</span>')+'</div>';
 }).join(""));
 const last=moment?journey.events[moment-1]:null;
 const before=last?"Zuletzt: "+last.topic+" war "+stateName(last.result)+". Dort "+(last.left===1?"bleibt eine Regel.":"bleiben "+last.left+" Erklärungen. "):"";
 let why="Keine Frage unterscheidet noch zwei mögliche Regeln. Genesis stoppt, auch wenn noch Versuche erlaubt wären.";
 if(r){const q=r.next;why="Bei "+r.name+" schließt dieser Versuch mindestens "+Math.min(q.yes,q.no)+" von "+r.count+" Regeln aus ("+fmt(100*Math.min(q.yes,q.no)/r.count,1)+" %). Die Auswahl vergleicht Anteile, nicht absolute Mengen."}
 show("motive",before+" "+why);$("progress").max=total;$("progress").value=String(moment);
 $("back").disabled=$("rewind").disabled=!moment;$("forward").disabled=$("finish").disabled=moment===total;
 show("forward",chosen?"Versuch zeigen":"Gestoppt");
 html("diary",moment?journey.events.slice(0,moment).map((e,i)=>'<div class="entry"><b>'+(i+1)+' · '+e.topic+'</b><span>'+where(e.state)+'</span><span class="chip">'+stateName(e.result)+'</span></div>').reverse().join(""):'<div class="more">Noch keine Tür geprüft. Klicke auf „Versuch zeigen“.</div>');
 $("diary").scrollTop=0;
 show("journeyInfo","Aufzeichnung aus Python, Startwert "+journey.seed+". Der Regler spult durch diesen Lauf. Andere Läufe startest du lokal mit python -m genesis doors --seed 23 --steps 5.");
}
on("forward",()=>frame(moment+1));on("back",()=>frame(moment-1));on("rewind",()=>frame(0));on("finish",()=>frame(journey.events.length));
$("progress").oninput=()=>frame(Number($("progress").value));
function bars(entries,limit){
 return entries.map(([name,value,color])=>'<div class="group"><div class="bar-title"><span>'+name+'</span><b class="number">'+fmt(value)+'</b></div><div class="track"><div class="fill" style="background:'+color+';width:'+Math.min(100,100*value/limit)+'%"></div></div></div>').join("");
}
function figures(n){
 for(const i of [2,4,6])selected("n"+i,n===i);
 const g=results.study[n],m=g.modes,v=g.useful_minus_split,a=g.repair,t=m.split;
 const c=["#9ca9aa","#51798f","#007964"];
 show("pairs",fmt(g.rules,0)+" Regeln × 4 Reihenfolgen = "+fmt(g.pairs,0)+" Vergleiche");
 const data=[["Zufall ohne Wiederholung",m.random.mean,c[0]],["Nur offene Fragen",m.useful.mean,c[1]],["Gezielt aufteilen",t.mean,c[2]]];
 html("queryBars",bars(data,Math.max(...data.map(x=>x[1]))));
 html("queryNote","<strong>"+fmt(v.mean)+" Versuche weniger als „Nur offene Fragen“ im Mittel.</strong>Gezielt war "+fmt(v.fewer,0)+"-mal schneller, "+fmt(v.more,0)+"-mal langsamer und "+fmt(v.equal,0)+"-mal gleich schnell. Die vier Wiederholungen pro Regel sind keine vier neuen Regeln.");
 show("limits","Gezielt: Median "+fmt(t.median,1)+" Versuche. In 90 % der Läufe höchstens "+t.p90+", im längsten Lauf "+t.maximum+". Nach höchstens "+(n+2)+" Versuchen waren "+fmt(100*t.early,1)+" % eindeutig.");
 html("restoreBars",bars([["Ganz von vorne",a.reset_total,c[0]],["Mit Restwissen",a.retain_total,c[2]]],Math.max(a.reset_total,a.retain_total)));
 show("restoreNote",fmt(a.cases,0)+" Eingriffe. Im Mittel "+fmt(a.probes)+" Versuche bis zum ersten Fehler. Danach noch "+fmt(a.retain)+" mit Restwissen oder "+fmt(a.reset)+" von vorne. Die Balken enthalten auch die Fehlersuche.");
 show("restoreDetail","Vor dem Löschen: "+a.false_before+" falsche Zusagen. Danach waren "+fmt(a.false_after,0)+" von "+fmt(a.promised,0)+" angeblich offenen Stellungen falsch. Genau die Hälfte ist hier eine Folge des Versuchsaufbaus.");
 const by=g.by_size;
 html("bySize",Object.entries(by).map(([k,r])=>'<tr><td>'+k+'</td>'+["random","useful","split"].map(mode=>'<td>'+fmt(r[mode])+'</td>').join("")+'</tr>').join(""));
 const loses=Object.keys(by).filter(k=>by[k].useful<by[k].split);
 show("exception",loses.length?"Gezielt braucht bei diesen Anzahlen notwendiger Bedingungen mehr Versuche als das bloße Überspringen: "+loses.join(", ")+". Die gezielte Auswahl ist nicht immer die schnellste.":"Kein Gruppennachteil bei dieser Größe. Das schließt einzelne langsamere Läufe nicht aus.");
 show("holdout","Nach dem gezielten Lernen: "+fmt(t.errors,0)+" Fehler bei "+fmt(t.unseen,0)+" nicht abgefragten Stellungen, gezählt über alle Durchläufe. Außerdem wurde der kürzeste Öffnungsplan von allen Startstellungen geprüft ("+fmt(t.starts,0)+" Prüfungen). Das ist bei einer passenden Regelsprache und eindeutiger Lösung zu erwarten.");
}
for(const n of [2,4,6])on("n"+n,()=>figures(n));
begin();memoryView(0);frame(0);figures(6);
