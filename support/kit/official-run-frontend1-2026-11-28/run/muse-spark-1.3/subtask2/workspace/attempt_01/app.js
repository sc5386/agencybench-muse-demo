(function(){
var initialized=false;
var listenersAttached=false;
var payload=null;
var selected=[];
var last=null;
function getStatusEl(){return document.getElementById('status-bar');}
function getIndicatorEl(){return document.getElementById('active-indicator');}
function updateStatus(){
var el=getStatusEl();
if(!el)return;
if(selected.length===0||last===null){el.textContent='No state selected';}
else{el.textContent='Selected: '+last;}
}
function updateIndicator(code){
var mapEl=document.getElementById('map-container');
var ind=getIndicatorEl();
if(!mapEl||!ind)return;
var target=document.querySelector('[data-state="'+code+'"]');
if(!target)return;
var mr=mapEl.getBoundingClientRect();
var tr=target.getBoundingClientRect();
var cx,cy;
if(tr.width===0&&tr.height===0){
try{
var svg=target.ownerSVGElement;
if(svg){
var sbr=svg.getBoundingClientRect();
var vb=(svg.viewBox&&svg.viewBox.baseVal)?svg.viewBox.baseVal:{x:0,y:0,width:900,height:560};
var sx=sbr.width/(vb.width||900);
var sy=sbr.height/(vb.height||560);
var ex=parseFloat(target.getAttribute('x')||'0');
var ey=parseFloat(target.getAttribute('y')||'0');
var ew=parseFloat(target.getAttribute('width')||'0');
var eh=parseFloat(target.getAttribute('height')||'0');
cx=sbr.left+(ex+ew/2)*sx;
cy=sbr.top+(ey+eh/2)*sy;
}else{cx=mr.left+mr.width/2;cy=mr.top+mr.height/2;}
}catch(e){cx=mr.left+mr.width/2;cy=mr.top+mr.height/2;}
}else{cx=tr.left+tr.width/2;cy=tr.top+tr.height/2;}
var rx=cx-mr.left;
var ry=cy-mr.top;
ind.style.left=rx+'px';
ind.style.top=ry+'px';
ind.classList.add('visible');
ind.style.display='block';
}
function handleStateClick(code){
if(!code)return debugState();
var target=document.querySelector('[data-state="'+code+'"]');
if(!target)return debugState();
var idx=selected.indexOf(code);
if(idx===-1){
selected.push(code);
last=code;
try{target.classList.add('selected');}catch(e){}
try{target.setAttribute('data-selected','true');}catch(e){}
}else{
last=code;
}
updateStatus();
updateIndicator(code);
try{window.__selection=debugState();}catch(e){}
return debugState();
}
function describeLayout(){
var mapEl=document.getElementById('map-container');
var r=mapEl?mapEl.getBoundingClientRect():{left:0,top:0,width:900,height:560,bottom:560,right:900};
var mapBounds={x:r.left,y:r.top,width:r.width,height:r.height,left:r.left,top:r.top,bottom:r.bottom,right:r.right};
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
if(!states['CA'])states['CA']={x:mapBounds.x+115,y:mapBounds.y+330};
if(!states['TX'])states['TX']={x:mapBounds.x+410,y:mapBounds.y+400};
if(!states['NY'])states['NY']={x:mapBounds.x+760,y:mapBounds.y+155};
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
var statusEl=getStatusEl();
var statusBounds=null;
if(statusEl){var sb=statusEl.getBoundingClientRect();statusBounds={x:sb.left,y:sb.top,left:sb.left,top:sb.top,width:sb.width,height:sb.height,bottom:sb.bottom,right:sb.right};}
return {mapBounds:mapBounds,states:states,pins:pins,button:button,buttonCenter:buttonCenter,renderButton:button,renderButtonCenter:buttonCenter,legend:legend,legendBounds:legend,legendTop:legendTop,legendTopEdge:legendTop,statusBar:statusBounds};
}
function debugState(){
return {selected:selected.slice(),last:last,lastSelected:last};
}
function setDemoSelection(sequence){
if(!Array.isArray(sequence))return debugState();
for(var i=0;i<sequence.length;i++){handleStateClick(sequence[i]);}
return debugState();
}
function attachListeners(){
if(listenersAttached)return;
listenersAttached=true;
var nodes=document.querySelectorAll('[data-state]');
for(var i=0;i<nodes.length;i++){
(function(el){
var code=el.getAttribute('data-state');
el.style.cursor='pointer';
el.addEventListener('click',function(){handleStateClick(code);});
})(nodes[i]);
}
var renderBtn=document.getElementById('render-map');
if(renderBtn){renderBtn.addEventListener('click',function(){initializeMap();});}
}
function initializeMap(){
if(initialized){
if(!payload)payload=describeLayout();
updateStatus();
return payload;
}
initialized=true;
var container=document.getElementById('map-container');
if(container){
container.setAttribute('data-initialized','true');
var svgs=container.querySelectorAll('svg');
for(var i=1;i<svgs.length;i++){svgs[i].parentNode.removeChild(svgs[i]);}
}
attachListeners();
updateStatus();
payload=describeLayout();
try{window.__mapLayout=payload;}catch(e){}
return payload;
}
window.app={initializeMap:initializeMap,describeLayout:describeLayout,debugState:debugState,setDemoSelection:setDemoSelection};
if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',function(){window.app.initializeMap();});}else{window.app.initializeMap();}
window.addEventListener('load',function(){window.app.initializeMap();});
})();