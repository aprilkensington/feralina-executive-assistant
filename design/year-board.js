/* Her year vision board (owner's templates, 2026-12-14): her pictures edge to edge in a mosaic with fine gutters,
   a cream title card in the middle ("2027 / VISION BOARD" and her line) held by a gold clip, and small paper tags
   with the words she chose. One drawing shared by the Life Designer, its PDF, the saved picture and the Executive Assistant. */
(function(){
  var W=1080, H=1350, G=9, INK='#4A3426', TAUPE='#A08158', CREAM='#F4EEE4', PAPER='#EDE3D3', EDGE='#D3C4AE';
  // the mosaic: three rows of different rhythms, like a pinned board
  var CELLS=[[0,0,360,430],[360,0,360,430],[720,0,360,430],[0,430,540,470],[540,430,540,470],[0,900,310,450],[310,900,420,450],[730,900,350,450]];
  function load(src){ return new Promise(function(r){ var im=new Image(); im.onload=function(){ r(im); }; im.onerror=function(){ r(null); }; im.src=src; }); }
  function cover(x,im,cx,cy,cw,ch){ var sc=Math.max(cw/im.naturalWidth,ch/im.naturalHeight), w=im.naturalWidth*sc, h=im.naturalHeight*sc; x.drawImage(im,cx+(cw-w)/2,cy+(ch-h)/2,w,h); }
  function shadow(x,on){ x.shadowColor=on?'rgba(60,40,25,.22)':'transparent'; x.shadowBlur=on?26:0; x.shadowOffsetY=on?8:0; }
  function fit(x,text,font,max,size){ var s=size; do{ x.font=font.replace('{s}',s); s-=2; }while(x.measureText(text).width>max&&s>14); return s+2; }
  function wrap(x,text,max){ var w=String(text).split(/\s+/), lines=[], cur=''; w.forEach(function(t){ var n=cur?cur+' '+t:t; if(x.measureText(n).width>max&&cur){ lines.push(cur); cur=t; } else cur=n; }); if(cur) lines.push(cur); return lines; }
  function tag(x,text,cx,cy,rot,tape){
    x.save(); x.translate(cx,cy); x.rotate(rot); x.font='500 31px "Cormorant Garamond", Georgia, serif';
    var w=Math.min(x.measureText(text).width+44,420), h=58; shadow(x,true); x.fillStyle=PAPER; x.fillRect(-w/2,-h/2,w,h); shadow(x,false);
    x.fillStyle=INK; x.textAlign='center'; x.textBaseline='middle'; x.fillText(text,0,2,w-30);
    if(tape){ x.fillStyle='rgba(214,198,172,.75)'; x.save(); x.rotate(-.12); x.fillRect(-36,-h/2-16,72,26); x.restore(); }
    x.restore();
  }
  function clip(x,cx,cy){ // a gold binder clip holding the title card
    var g=x.createLinearGradient(cx-40,cy,cx+40,cy); g.addColorStop(0,'#9C7A3C'); g.addColorStop(.5,'#EBD49A'); g.addColorStop(1,'#9C7A3C');
    x.save(); x.strokeStyle='#C2A15E'; x.lineWidth=4; x.lineJoin='round';
    x.beginPath(); x.moveTo(cx-26,cy-14); x.lineTo(cx-20,cy-58); x.lineTo(cx+20,cy-58); x.lineTo(cx+26,cy-14); x.stroke();
    shadow(x,true); x.fillStyle=g; x.beginPath(); x.moveTo(cx-34,cy-16); x.lineTo(cx+34,cy-16); x.lineTo(cx+44,cy+30); x.lineTo(cx-44,cy+30); x.closePath(); x.fill(); shadow(x,false);
    x.fillStyle='rgba(255,255,255,.35)'; x.fillRect(cx-30,cy-12,60,4); x.restore();
  }
  window.drawYearBoard=async function(o){
    o=o||{}; var c=document.createElement('canvas'); c.width=W; c.height=H; var x=c.getContext('2d');
    try{ await Promise.all(['600 120px "Cormorant Garamond"','italic 500 40px "Cormorant Garamond"','400 40px "Pinyon Script"','500 20px Inter'].map(function(f){ return document.fonts.load(f); })); }catch(e){}
    x.fillStyle='#FBF8F3'; x.fillRect(0,0,W,H);
    var srcs=(o.images||[]).filter(Boolean), ims=[]; for(var i=0;i<srcs.length&&i<8;i++){ var im=await load(srcs[i]); if(im) ims.push(im); }
    // o.fill (optional): one picture per cell for the cells her own pictures do not reach, so nothing repeats. Without it, the drawing is as before.
    var fills=[]; if(o.fill&&o.fill.length){ for(var j=ims.length;j<CELLS.length;j++){ fills[j]=o.fill[j%o.fill.length]?await load(o.fill[j%o.fill.length]):null; } }
    var pic=function(i){ return i<ims.length?ims[i]:(o.fill&&o.fill.length?fills[i]:(ims.length?ims[i%ims.length]:null)); };
    CELLS.forEach(function(r,i){ var cx=r[0]+G/2, cy=r[1]+G/2, cw=r[2]-G, ch=r[3]-G, im=pic(i); if(im){ x.save(); x.beginPath(); x.rect(cx,cy,cw,ch); x.clip(); cover(x,im,cx,cy,cw,ch); x.restore(); } else { x.fillStyle=i%2?'#EDE3D3':'#E6DACB'; x.fillRect(cx,cy,cw,ch); } });
    // a soft veil so every photo sits in one warm, quiet palette
    x.fillStyle='rgba(250,244,234,.10)'; x.fillRect(0,0,W,H);
    // title card
    var tw=780, th=360, tx=(W-tw)/2, ty=470;
    shadow(x,true); x.fillStyle=CREAM; x.fillRect(tx,ty,tw,th); shadow(x,false);
    x.strokeStyle=EDGE; x.lineWidth=2; x.strokeRect(tx+14,ty+14,tw-28,th-28);
    x.textAlign='center'; x.textBaseline='alphabetic';
    var yr=String(o.year||new Date().getFullYear()); x.font='600 46px "Cormorant Garamond", Georgia, serif'; x.fillStyle=TAUPE; x.letterSpacing='10px'; x.fillText(yr,W/2+5,ty+92); x.letterSpacing='0px';
    var yw=x.measureText(yr).width+50; x.strokeStyle=TAUPE; x.lineWidth=1.5; x.beginPath(); x.moveTo(W/2-yw/2-90,ty+78); x.lineTo(W/2-yw/2-10,ty+78); x.moveTo(W/2+yw/2+10,ty+78); x.lineTo(W/2+yw/2+90,ty+78); x.stroke();
    x.fillStyle=INK; x.letterSpacing='2px'; fit(x,'VISION BOARD','600 {s}px "Cormorant Garamond", Georgia, serif',tw-90,124); x.fillText('VISION BOARD',W/2,ty+210); x.letterSpacing='0px';
    var line=o.line||(o.name?o.name+'’s rich, beautiful life':'My rich, beautiful life'); x.fillStyle='#6A5442'; fit(x,line,'italic 500 {s}px "Cormorant Garamond", Georgia, serif',tw-120,40); x.fillText(line,W/2,ty+278);
    x.font='500 17px Inter, system-ui, sans-serif'; x.letterSpacing='6px'; x.fillStyle=TAUPE; x.fillText(o.tag||'SAY IT ONCE · IT’S HANDLED',W/2+3,ty+326); x.letterSpacing='0px';
    clip(x,W/2,ty+6);
    // her words as paper tags
    var words=(o.words||[]).filter(Boolean).slice(0,4), spots=[[230,415,-.04,true],[860,395,.05,false],[210,905,.03,false],[880,880,-.05,true]];
    words.forEach(function(t,i){ tag(x,String(t).slice(0,28),spots[i][0],spots[i][1],spots[i][2],spots[i][3]); });
    // her quote card, in script
    if(o.quote){ var qx=40, qy=1030, qw=330, qh=260; x.save(); x.translate(qx+qw/2,qy+qh/2); x.rotate(-.025); shadow(x,true); x.fillStyle=CREAM; x.fillRect(-qw/2,-qh/2,qw,qh); shadow(x,false);
      x.fillStyle=INK; x.font='400 38px "Pinyon Script", "Snell Roundhand", cursive'; var L=wrap(x,o.quote,qw-50).slice(0,4), lh=46, y0=-(L.length-1)*lh/2+10; L.forEach(function(l,i){ x.fillText(l,0,y0+i*lh,qw-40); });
      x.fillStyle='rgba(214,198,172,.75)'; x.rotate(.1); x.fillRect(-40,-qh/2-14,80,28); x.restore(); }
    return c;
  };
})();
