// Nur Vorwärtsrechnung. Absichtlich weder Raum noch Ziel als Parameter im Netz.
function doorEngine(model) {
  "use strict";
  const {weights, memory, width, mode} = model;
  const cell = weights.slice(0, memory);
  const hidden = weights.slice(memory, memory+width);
  const output = weights[weights.length-1];
  function dot(row, x) {
    if(row.length !== x.length) throw Error("Falsche Vektorgröße");
    let sum = 0;
    for(let i=0; i<x.length; i++) sum += row[i]*x[i];
    return sum;
  }
  const layer = (M,x) => M.map(row => Math.tanh(dot(row,x)));
  const empty = () => Array(memory).fill(0);
  function decide(x, h) {
    const score = dot(output,layer(hidden,[...x,...h]));
    return {score,choice:score>0 ? 1 : -1,chance:1/(1+Math.exp(-Math.abs(score)))};
  }
  function observe(x,h,choice,success) {
    const r=success ? 1 : -1;
    const side=choice*r;
    if(mode==="raw") return layer(cell,[...x,...h,choice,r]);
    if(mode==="signed") return layer(cell,[...x,...h,side,1]);
    return layer(cell,[...x.map(v=>v*side),...h,choice,r]);
  }
  return {decide,observe,empty};
}
