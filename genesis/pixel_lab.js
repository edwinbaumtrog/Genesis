// Die Vorhersage bekommt nur zwei Bildausschnitte (Position des einzigen Pixels),
// die sichtbare Farbe und – je nach Variante – die beiden Kamerabefehle.
function pixelPredict(net,first,now,colour,past,action,blind=false){
  function delta(x,y){return (y-x+13)%9-4;}
  const dx=delta(first%9, now%9),dy=delta(Math.floor(first/9),Math.floor(now/9));
  if(Math.abs(dx)>2 || Math.abs(dy)>2) throw Error("Kein gültiges Bildpaar");
  const k=(dy+2)*5+dx+2;
  const h=net.hidden.map(w=>Math.tanh(w[k]+(blind?0:w[25+past]+w[30+action])+w[35]*colour+w[36]));
  const logits=net.head.map(row=>{
    let s=0; for(let i=0;i<net.width;i++)s+=row[i]*h[i];
    return row[net.width]+s;
  });
  const max=Math.max(...logits), total=logits.reduce((s,v)=>s+Math.exp(v-max),0);
  const win=logits.indexOf(max);
  const x=(now%9+win%5-2+9)%9, y=(Math.floor(now/9)+Math.floor(win/5)-2+9)%9;
  return {index:9*y+x,score:1/total,prob:logits.map(v=>Math.exp(v-max)/total)};
}
