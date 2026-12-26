/* Galaxy keepsake reveal. Additive: watches the page, never changes her answers, the questions or the hand-off. */
(function(){
  function lining(){ var L=window.FeralinaLook&&window.FeralinaLook(); if(!L||!L.colors) return ''; // her pattern or colors line the envelope's inside
    var bg=L.img?'url('+L.img+') center/46% auto, '+L.colors[0]:L.colors[0]; // solid choices line it in her main color
    return '<div class="rv-lining" style="background:'+bg+'"></div>'; }

  var scr=document.getElementById('screen'); if(!scr||!window.MutationObserver) return;
  var A='/design/art/ref/', box=null, ready=false, done=false, calm=window.matchMedia('(prefers-reduced-motion:reduce)').matches;
  ['env3-body','env3-flap','env3-card','env3-front','env3-monogram'].forEach(function(n){ if(/"step":1\d/.test(localStorage.getItem('feralina.design.v1')||'')) new Image().src=A+n+'.webp'; });
  function data(){ try{ return JSON.parse(localStorage.getItem('feralina.design.v1'))||{}; }catch(e){ return {}; } }
  function q(s){ return box.querySelector(s); }
  function el(tag,cls,txt){ var e=document.createElement(tag); if(cls) e.className=cls; if(txt) e.textContent=txt; return e; }
  function buzz(v){ try{ navigator.vibrate&&navigator.vibrate(v); }catch(e){} }
  function line(t){ var l=q('.rv-line'); l.style.opacity=0; setTimeout(function(){ l.textContent=t; l.style.opacity=1; },calm?0:350); }

  function build(){
    var d=data(), name=(d.name||'').trim(); ready=done=false;
    box=el('section'); box.id='reveal'; box.setAttribute('aria-label','Your Galaxy keepsake');
    box.innerHTML='<p class="rv-line" aria-live="polite">Drawing your Galaxy…</p><p class="rv-sub" aria-live="polite"></p><div class="rv-stage"><div class="rv-env"><img class="rv-body" src="'+A+'env3-body.webp" alt="">'+lining()+'<img class="rv-flap" src="'+A+'env3-flap.webp" alt=""><div class="rv-slot"><div class="rv-card"><img src="'+A+'env3-card.webp" alt=""><div class="rv-ini" aria-hidden="true"></div><div class="rv-sweep"></div></div></div><img class="rv-front" src="'+A+'env3-front.webp" alt=""><img class="rv-seal" src="'+A+'seal.png" alt=""></div></div><div class="rv-future"></div><div class="rv-go"><button class="btn" type="button" hidden></button></div>';
    var mg=new Image(); mg.src=A+'env3-monogram.webp'; mg.alt=''; q('.rv-ini').appendChild(mg);
    [[49.5,28.9],[33.6,29.1],[66.1,29.3],[23.4,33.2],[75.2,33.6],[49.7,34.3],[61.5,38.3],[29.8,49.4],[69.9,50.1],[32.5,59.1],[32.1,43.6],[49.4,57.9]].forEach(function(a,i){ var g=el('i','rv-glint'); g.style.left=a[0]+'%'; g.style.top=a[1]+'%'; g.style.animationDelay=(.5+i*.13)+'s'; q('.rv-card').appendChild(g); });
    future(d).forEach(function(t,i){ var e=el(t[0],t[1],t[2]); e.style.animationDelay=(calm?0:1.2+i*.9)+'s'; q('.rv-future').appendChild(e); });
    scr.parentNode.insertBefore(box,scr); document.body.classList.add('revealing'); window.scrollTo(0,0);
    q('.rv-stage').onclick=pull; q('.rv-go .btn').onclick=function(){ done?enter():pull(); };
  }
  // what is ahead of her, in her own chosen words
  function future(d){
    var top=(d.focuses||[]).filter(function(f){ return (d.tiers||{})[f.id]===1; }).slice(0,3).map(function(f){ return f.name; });
    var m=['The bills are paid, your shoulders have dropped, and there is a little extra for something lovely.','You book the trip without checking the account first. Treats are simply part of your week.','There is enough to save, to invest and to give generously, all at once.','The car you pictured is in the drive. You fly first class and sleep in beautiful hotels.','Work is a choice now. Your time is entirely your own.','You go anywhere, anytime, simply because you felt like it.'][(d.money||3)-1];
    var o=[['h2','','There is so much beauty ahead of you.'],['p','','Picture a morning in the life you just described. The light comes in softly. There is nowhere to rush to, and no one to become before you are allowed to enjoy it.']];
    if(top.length) o.push(['p','rv-lead','At the center of your days']);
    top.forEach(function(n){ o.push(['p','rv-dream',n]); });
    o.push(['p','',m+' You feel it in your body first: the deep breath, the ease, the quiet knowing that you are provided for.']);
    // what she is making room for, and what she chose to leave behind (both optional, her own words)
    var lab=window.FeralinaIntentLabels||[], lc=function(t){ return (lab.indexOf(t)>=0?t.charAt(0).toLowerCase()+t.slice(1):t).replace(/\bmyself\b/gi,'yourself').replace(/\bmy\b/gi,'your'); }, join=function(a){ a=a.slice(0,3).map(lc); return a.length<2?(a[0]||''):a.slice(0,-1).join(', ')+' and '+a[a.length-1]; };
    var room=d.room||[], rel=d.release||[], bnd=String(d.boundary||'').trim();
    if(room.length&&rel.length) o.push(['p','','You are making room for '+join(room)+', and setting down '+join(rel)+'. The space '+(rel.length>1?'they take':'it takes')+' becomes yours again.']);
    else if(room.length) o.push(['p','','You are making room for '+join(room)+'. It is yours to give.']);
    else if(rel.length) o.push(['p','','You are setting down '+join(rel)+'. The space '+(rel.length>1?'they take':'it takes')+' becomes yours again.']);
    if(bnd) o.push(['p','rv-choice','\u201c'+bnd+'\u201d']);
    o.push(['p','','The people around your table are the ones you chose. Your home feels like you. Your calendar has room for beauty, and for you.']);
    o.push(['p','rv-last','She is already in you, the woman who lives this way. This is the map back to her.']);
    return o;
  }
  function arrive(){ if(!box||ready) return; ready=true; var n=(data().name||'').trim(); line((n?n+', I’ve':'I’ve')+' created your bespoke life design and personal galaxy.');
    q('.rv-sub').textContent='Take your time savoring this map of your future.'; q('.rv-sub').style.opacity=1;
    var b=q('.rv-go .btn'); b.textContent='Open my life design'; b.hidden=false; buzz(12); }
  function pull(){ if(!ready||done) return; done=true; var b=q('.rv-go .btn'); b.disabled=true; b.style.visibility='hidden'; buzz(14); box.classList.add('open');
    setTimeout(function(){ if(!box) return; box.classList.add('out'); b.textContent='See my personal galaxy'; b.disabled=false; b.style.visibility=''; },calm?0:3600); }
  function enter(){ box.classList.add('enter'); setTimeout(close,calm?0:850); }
  function close(){ if(!box) return; document.body.classList.remove('revealing'); box.remove(); box=null; window.scrollTo(0,0); bloom(); }
  // the Galaxy draws itself: rings first, then each star and its name
  function bloom(){ var svg=scr.querySelector('.galaxy svg'); if(calm||!svg||!svg.animate) return; var i=0, o={duration:700,easing:'ease-out',fill:'backwards'};
    svg.querySelectorAll('ellipse').forEach(function(x,k){ x.style.transformOrigin='210px 186px'; x.animate([{opacity:0,transform:'scale(.3)'},{opacity:1,transform:'none'}],Object.assign({},o,{duration:1200,delay:k*220})); });
    // the night sky's stars (hundreds of tiny circles) arrive together; only her planets and their names arrive one by one
    var hers=function(x){ return x.tagName==='text'||!!x.closest('.pl')||parseFloat(x.getAttribute('r'))>=8; }; // her center, her planets and their names
    var sky=[], named=[]; svg.querySelectorAll('circle,text').forEach(function(x){ (hers(x)?named:sky).push(x); });
    sky.forEach(function(x){ x.animate([{opacity:0},{opacity:1}],Object.assign({},o,{duration:1400,delay:300})); });
    var step=Math.min(95,1500/Math.max(1,named.length));
    named.forEach(function(x){ x.animate([{opacity:0},{opacity:1}],Object.assign({},o,{delay:700+(i++)*step})); }); }

  new MutationObserver(function(){
    var loading=scr.querySelector('.loading p'), drawing=loading&&/Drawing your Galaxy/.test(loading.textContent);
    if(drawing&&!box) build();
    else if(box&&scr.querySelector('#dlg')) setTimeout(arrive,900);
    else if(box&&!drawing&&!scr.querySelector('#dlg')) close();
  }).observe(scr,{childList:true});
})();
