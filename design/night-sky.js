/* The night sky behind every Galaxy (owner, 2026-12-14): deep harbor blue, a faint Milky Way and a sprinkling of stars.
   Women create in darkness. Shared by the Life Designer and the Executive Assistant so both Galaxies match. */
window.nightSky=function(W,H,opts){
  opts=opts||{}; var id='ns'+Math.random().toString(36).slice(2,7), seed=opts.seed||7;
  var rnd=function(){ seed=(seed*16807)%2147483647; return (seed-1)/2147483646; };
  var r=Math.max(W,H), s='<defs>'+
    '<radialGradient id="'+id+'g" cx="50%" cy="45%" r="75%"><stop offset="0" stop-color="#34496B"/><stop offset=".55" stop-color="#26354F"/><stop offset="1" stop-color="#18212F"/></radialGradient>'+
        '<radialGradient id="'+id+'s"><stop offset="0" stop-color="#FFF7EC" stop-opacity=".9"/><stop offset="1" stop-color="#FFF7EC" stop-opacity="0"/></radialGradient></defs>';
  s+='<rect width="'+W+'" height="'+H+'" rx="'+(opts.rx||0)+'" fill="url(#'+id+'g)"/>';
  // the Milky Way: soft diagonal glows that fade to nothing at their edges, never a hard band
  var cx=W/2, cy=H/2, ang=-28;
  s=s.replace('</defs>','<radialGradient id="'+id+'m"><stop offset="0" stop-color="#C9D4EA" stop-opacity=".17"/><stop offset=".45" stop-color="#C9D4EA" stop-opacity=".09"/><stop offset="1" stop-color="#C9D4EA" stop-opacity="0"/></radialGradient>'+
    '<radialGradient id="'+id+'w"><stop offset="0" stop-color="#F1E3CC" stop-opacity=".16"/><stop offset="1" stop-color="#F1E3CC" stop-opacity="0"/></radialGradient></defs>');
  // stars: a river of fine speckles along the Milky Way, a scatter across the sky, a few in soft gold.
  // Kept tiny and pale so the planets' colors always read first.
  var n=opts.stars||Math.round(W*H/140), t=ang*Math.PI/180, ca=Math.cos(t), sa=Math.sin(t), cols=['#FFF7EC','#FFF7EC','#E4EAF6','#EBD29A','#E3C27F'];
  for(var i=0;i<n;i++){
    var x,y,band=i%10<7; if(band){ var u=(rnd()-0.5)*r*1.6, v=(rnd()+rnd()+rnd()+rnd()-2)*r*0.075; x=cx+u*ca-v*sa; y=cy+u*sa+v*ca; } else { x=rnd()*W; y=rnd()*H; }
    if(x<1||y<1||x>W-1||y>H-1) continue;
    var k=rnd(), big=k<0.025, rad=big?0.75+rnd()*0.45:band?0.18+rnd()*0.38:0.22+rnd()*0.4, op=(band?0.3+rnd()*0.55:0.3+rnd()*0.5).toFixed(2), col=cols[Math.floor(rnd()*cols.length)];
    if(big) s+='<circle cx="'+x.toFixed(1)+'" cy="'+y.toFixed(1)+'" r="'+(rad*3.2).toFixed(1)+'" fill="url(#'+id+'s)" opacity=".3"/>';
    s+='<circle cx="'+x.toFixed(1)+'" cy="'+y.toFixed(1)+'" r="'+rad.toFixed(2)+'" fill="'+col+'" opacity="'+op+'"/>';
  }
  return s;
};
