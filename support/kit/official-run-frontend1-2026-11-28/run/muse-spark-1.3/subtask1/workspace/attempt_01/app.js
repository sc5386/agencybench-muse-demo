(function(){
var initialized=false;
var payload=null;
function describeLayout(){
var mapEl=document.getElementById('map-container');
var r=mapEl?mapEl.getBoundingClientRect():{left:0,top:0,width:900,height:560};
var mapBounds={x:r.left,y:r.top,width:r.width,height:r.height};
var states={};
var nodes=document.querySelectorAll('[data-state]');
for(var i=0;i<nodes.length;i++){
var el=nodes[i];
var br=el.getBoundingClientRect();
var code=el.getAttribute('data-state');
var cx=br.left+br.width/2;
var cy=br.top+br.height/2;
if(!isFinite(cx)||!isFinite(cy)||(br.width===0&&br.height===0)){
try{
var svg=el.ownerSVGElement;
if(svg){
var sbr=svg.getBoundingClientRect();
var vb=svg.viewBox&&svg.viewBox.baseVal?svg.viewBox.baseVal:{x:0,y:0,width:900,height:560};
var sx=sbr.width/(vb.width||900);
var sy=sbr.height/(vb.height||560);
var ex=parseFloat(el.getAttribute('x')||'0');
var ey=parseFloat(el.getAttribute('y')||'0');
var ew=parseFloat(el.getAttribute('width')||'0');
var eh=parseFloat(el.getAttribute('height')||'0');
cx=sbr.left+(ex+ew/2)*sx;
cy=sbr.top+(ey+eh/2)*sy;
}
}catch(e){}
}
states[code]={x:cx,y:cy};
}
if(!states['CA'])states['CA']={x:mapBounds.x+115,y:mapBounds.y+335};
if(!states['TX'])states['TX']={x:mapBounds.x+410,y:mapBounds.y+405};
if(!states['NY'])states['NY']={x:mapBounds.x+760,y:mapBounds.y+160};
var pins=[];
var btn=document.getElementById('render-map');
var button={x:120,y:120,width:0,height:0,left:120,top:120};
var buttonCenter={x:120,y:120};
if(btn){
var b=btn.getBoundingClientRect();
var bcx=b.left+b.width/2;
var bcy=b.top+b.height/2;
button={x:bcx,y:bcy,width:b.width,height:b.height,left:b.left,top:b.top,bottom:b.bottom,right:b.right};
buttonCenter={x:bcx,y:bcy};
}
var leg=document.getElementById('legend');
var legend=null;
var legendTop=null;
if(leg){
var l=leg.getBoundingClientRect();
legend={x:l.left,y:l.top,left:l.left,top:l.top,width:l.width,height:l.height,bottom:l.bottom,right:l.right};
legendTop=l.top;
}
return {mapBounds:mapBounds,states:states,pins:pins,button:button,buttonCenter:buttonCenter,renderButton:button,renderButtonCenter:buttonCenter,legend:legend,legendBounds:legend,legendTop:legendTop};
}
function initializeMap(){
if(initialized){
if(!payload)payload=describeLayout();
return payload;
}
initialized=true;
var container=document.getElementById('map-container');
if(container){
container.setAttribute('data-initialized','true');
var svgs=container.querySelectorAll('svg');
for(var i=1;i<svgs.length;i++){svgs[i].parentNode.removeChild(svgs[i]);}
}
payload=describeLayout();
try{window.__mapLayout=payload;}catch(e){}
return payload;
}
window.app={initializeMap:initializeMap,describeLayout:describeLayout};
if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',function(){window.app.initializeMap();});}else{window.app.initializeMap();}
window.addEventListener('load',function(){window.app.initializeMap();});
})();