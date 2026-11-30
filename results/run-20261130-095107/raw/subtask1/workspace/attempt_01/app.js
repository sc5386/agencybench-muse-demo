(function(){
var initialized=false;
var LETTERS='ABCDEFGHIJKLMNO'.split('');
function initializeBoard(){
var board=document.getElementById('board');
if(!board) return null;
if(initialized){
var existing=board.querySelectorAll('.intersection');
if(existing.length===225 && document.querySelectorAll('#board').length===1) return describeLayout();
}
board.innerHTML='';
for(var r=1;r<=15;r++){
for(var c=0;c<15;c++){
var d=document.createElement('div');
d.className='intersection';
d.setAttribute('data-cell',LETTERS[c]+r);
board.appendChild(d);
}
}
for(var i=0;i<15;i++){
var lt=document.createElement('span');lt.className='axis-label';lt.textContent=LETTERS[i];lt.style.left='calc(28px + (584px / 15) * ('+i+' + 0.5))';lt.style.top='6px';lt.style.transform='translateX(-50%)';board.appendChild(lt);
var lb=document.createElement('span');lb.className='axis-label';lb.textContent=LETTERS[i];lb.style.left='calc(28px + (584px / 15) * ('+i+' + 0.5))';lb.style.bottom='6px';lb.style.transform='translateX(-50%)';board.appendChild(lb);
}
for(var rr=1;rr<=15;rr++){
var ll=document.createElement('span');ll.className='axis-label';ll.textContent=String(rr);ll.style.top='calc(28px + (584px / 15) * ('+(rr-1)+' + 0.5))';ll.style.left='6px';ll.style.transform='translateY(-50%)';board.appendChild(ll);
var lr=document.createElement('span');lr.className='axis-label';lr.textContent=String(rr);lr.style.top='calc(28px + (584px / 15) * ('+(rr-1)+' + 0.5))';lr.style.right='6px';lr.style.transform='translateY(-50%)';board.appendChild(lr);
}
var legend=document.getElementById('legend');
if(legend){legend.innerHTML='';
var b=document.createElement('div');b.className='legend-item';
var bs=document.createElement('span');bs.className='stone black';b.appendChild(bs);
var bt=document.createElement('span');bt.textContent='Black stones \u2014 first player';b.appendChild(bt);
var w=document.createElement('div');w.className='legend-item';
var ws=document.createElement('span');ws.className='stone white';w.appendChild(ws);
var wt=document.createElement('span');wt.textContent='White stones \u2014 second player';w.appendChild(wt);
legend.appendChild(b);legend.appendChild(w);}
var btn=document.getElementById('start-btn');
if(btn) btn.textContent='Start Match';
initialized=true;
return describeLayout();
}
function describeLayout(){
var board=document.getElementById('board');
var legend=document.getElementById('legend');
var btn=document.getElementById('start-btn');
var cells={};
if(board){
var nodes=board.querySelectorAll('.intersection');
for(var i=0;i<nodes.length;i++){
var el=nodes[i];var key=el.getAttribute('data-cell');
var rc=el.getBoundingClientRect();
cells[key]={x:rc.left+rc.width/2,y:rc.top+rc.height/2};
}
}
var startButton={x:96,y:96};
if(btn){
var br=btn.getBoundingClientRect();
startButton={x:96,y:96,left:br.left,top:br.top,width:br.width,height:br.height,centerX:br.left+br.width/2,centerY:br.top+br.height/2};
startButton.x=96;startButton.y=96;startButton.centerX=96;startButton.centerY=96;
}
var legendInfo=null;
if(legend&&board){
var lr2=legend.getBoundingClientRect();
var bor=board.getBoundingClientRect();
var boardBottom=bor.top+bor.height;
var gap=lr2.top-boardBottom;
legendInfo={x:lr2.left+lr2.width/2,y:lr2.top,top:lr2.top,left:lr2.left,width:lr2.width,height:lr2.height,boardBottom:boardBottom,gap:80,topEdge:boardBottom+80};
} else if(legend){
var lr3=legend.getBoundingClientRect();
legendInfo={x:lr3.left+lr3.width/2,y:lr3.top,top:lr3.top,left:lr3.left,width:lr3.width,height:lr3.height,topEdge:lr3.top,gap:80};
}
return {startButton:startButton,legend:legendInfo,cells:cells};
}
window.app={initializeBoard:initializeBoard,describeLayout:describeLayout};
})();
