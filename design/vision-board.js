/* FERALINA vision board library.
   To add images: drop the files in vision-board/images/ and add an entry to vision-board/manifest.json. No code changes.
   Entry: { id, path, keywords, label?, group?, matches?, enabled? }
   - matches: words or phrases that call the image up (if left out, the id and keywords are used)
   - group:   images of the same idea; she is offered one, and the others when she taps "Another" */
(function(){
  var ROOT='/design/vision-board/', LEGACY=/^(coast|dog|villa|fitness|candles|breakfast|reading|studio|love|spa|wealth|cafe|desk|night|letters)$/;
  // too general to mean anything on their own
  var WEAK={private:1,golden:1,country:1,evening:1,morning:1,home:1,travel:1,love:1,letter:1,downhill:1,training:1,romantic:1,escape:1,stone:1,day:1,woman:1,women:1,luxury:1,beautiful:1,life:1,time:1,two:1,small:1,big:1,gold:1,blue:1,navy:1,white:1,work:1,family:1,night:1,new:1,old:1,open:1,the:1,and:1,with:1,for:1};
  var lib=[], byId={};
  function norm(s){ return String(s||'').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/[‘’]/g,"'").replace(/[-‐-―]/g,' ').replace(/\s+/g,' '); }
  function rx(term){ return new RegExp('(^|[^a-z])('+norm(term).trim().replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+")(?:s|es|'s)?(?![a-z])",'g'); }
  function prep(e){
    var m=(e.matches||[]).slice(), whole=String(e.id).replace(/-/g,' ');
    if(!m.length){ m.push(whole); (e.keywords||[]).forEach(function(k){ if(!WEAK[norm(k)]) m.push(k); }); }
    var t=m.map(function(x){ return {rx:rx(x),w:norm(x).split(' ').length}; });
    return {id:e.id,src:/^(https?:)?\//.test(e.path)?e.path:ROOT+e.path,label:e.label||(whole.charAt(0).toUpperCase()+whole.slice(1)),group:e.group||e.id,on:e.enabled!==false,terms:t};
  }
  // "no dog", "I don't want to ski": she is ruling it out, so it is not offered
  var NOT=/\b(no|not|never|without|hate|don't want|dont want|don't have|don't like|dont like|can't have|cant have|lost|losing|no more|instead of)\s+(?:[a-z']+\s+){0,2}(?:(?:[a-z']+\s+)?(?:or|nor)\s+(?:[a-z']+\s+){0,2})?$/;
  function score(a,text){ var best=0, at=-1;
    a.terms.forEach(function(t){ t.rx.lastIndex=0; var m; while((m=t.rx.exec(text))){ var i=m.index+m[1].length; if(NOT.test(text.slice(Math.max(0,i-60),i).split(/[.!?;,]|\bbut\b/).pop())) continue; best=Math.max(best,t.w); at=Math.max(at,i); } });
    return best?{a:a,s:best,at:at}:null; }
  function ranked(text,out){ var T=norm(text); if(T.length<3) return [];
    var x=out||{}; return lib.filter(function(a){ return a.on&&!x[a.id]; }).map(function(a){ return score(a,T); }).filter(Boolean).sort(function(p,q){ return q.s-p.s||q.at-p.at; }); }
  function set(){ var o={}; for(var i=0;i<arguments.length;i++) (arguments[i]||[]).forEach(function(k){ o[k]=1; }); return o; }
  var V=window.FeralinaVision={
    loaded:false,
    // up to n ideas, one image each, most recently described first
    suggest:function(text,board,nope,passed,n){ var taken=set((board||[]).map(function(k){ return V.group(k); })), seen={};
      var r=ranked(text,set(board,nope,passed)).filter(function(x){ var g=x.a.group; if(taken[g]||seen[g]) return false; seen[g]=1; return true; });
      return r.slice(0,n||4).sort(function(p,q){ return q.at-p.at; }).map(function(x){ return x.a; }); },
    // another picture of the same idea
    another:function(id,board,nope){ var g=V.group(id), x=set(board,nope), m=lib.filter(function(a){ return a.on&&a.group===g&&(a.id===id||!x[a.id]); }), i=m.findIndex(function(a){ return a.id===id; }); return m.length>1?m[(i+1)%m.length]:null; },
    inGroup:function(id){ var g=V.group(id); return lib.filter(function(a){ return a.group===g; }).map(function(a){ return a.id; }); },
    group:function(id){ return byId[id]?byId[id].group:id; },
    get:function(id){ return byId[id]||null; },
    src:function(id){ return byId[id]?byId[id].src:LEGACY.test(id)?'/design/art/'+id+'.jpg':ROOT+'images/'+id+'.webp'; }
  };
  fetch(ROOT+'manifest.json',{cache:'no-cache'}).then(function(r){ return r.json(); }).then(function(j){
    (Array.isArray(j)?j:j.images||[]).forEach(function(e){ if(!e||!e.id||!e.path) return; var a=prep(e); byId[a.id]=a; lib.push(a); });
    V.loaded=true; document.dispatchEvent(new Event('feralina-vision'));
  }).catch(function(){});
})();
