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
  s+='<g transform="rotate('+ang+' '+cx+' '+cy+')">'+
     '<ellipse cx="'+cx+'" cy="'+cy+'" rx="'+(r*0.85)+'" ry="'+(r*0.2)+'" fill="url(#'+id+'m)"/>'+
     '<ellipse cx="'+(cx+r*0.1)+'" cy="'+(cy-r*0.01)+'" rx="'+(r*0.42)+'" ry="'+(r*0.08)+'" fill="url(#'+id+'w)"/>'+
     '<ellipse cx="'+(cx-r*0.28)+'" cy="'+(cy+r*0.03)+'" rx="'+(r*0.3)+'" ry="'+(r*0.07)+'" fill="url(#'+id+'m)"/></g>';
  // stars: most gather along the band, a few scattered, a handful with a soft glow
  var n=opts.stars||Math.round(W*H/520), t=ang*Math.PI/180, ca=Math.cos(t), sa=Math.sin(t);
  for(var i=0;i<n;i++){
    var x,y; if(i%5<3){ var u=(rnd()-0.5)*r*1.5, v=(rnd()+rnd()+rnd()-1.5)*r*0.12; x=cx+u*ca-v*sa; y=cy+u*sa+v*ca; } else { x=rnd()*W; y=rnd()*H; }
    if(x<1||y<1||x>W-1||y>H-1) continue;
    var big=rnd()<0.04, rad=big?0.8+rnd()*0.6:0.2+rnd()*0.45, op=(0.2+rnd()*0.55).toFixed(2);
    if(big) s+='<circle cx="'+x.toFixed(1)+'" cy="'+y.toFixed(1)+'" r="'+(rad*4).toFixed(1)+'" fill="url(#'+id+'s)" opacity=".35"/>';
    s+='<circle cx="'+x.toFixed(1)+'" cy="'+y.toFixed(1)+'" r="'+rad.toFixed(2)+'" fill="#FFF7EC" opacity="'+op+'"/>';
  }
  return s;
};
