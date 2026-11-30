(function(){
var initialized=false;
var LETTERS='ABCDEFGHIJKLMNO'.split('');
var moves=[];
var currentPlayer='black';
var occupied={};
function cellKey(coord){ return coord; }
function findCell(coord){
var board=document.getElementById('board');
if(!board) return null;
return board.querySelector('.intersection[data-cell="'+coord+'"]');
}
function updateStatus(){
var sb=document.getElementById('status-bar');
if(!sb) return;
if(currentPlayer==='black') sb.textContent='Black to move';
else sb.textContent='White to move';
}
function moveIndicatorTo(cell){
var old=document.getElementById('last-move-indicator');
if(old && old.parentNode) old.parentNode.removeChild(old);
if(!cell) return null;
var ind=document.createElement('div');
ind.id='last-move-indicator';
cell.appendChild(ind);
return ind;
}
function renderStone(cell,color){
var s=document.createElement('div');
s.className='placed-stone '+color;
s.setAttribute('data-color',color);
cell.appendChild(s);
return s;
}
function tryPlace(coord){
if(occupied[coord]) return false;
var cell=findCell(coord);
if(!cell) return false;
var color=currentPlayer;
occupied[coord]=color;
moves.push({coord:coord,color:color});
renderStone(cell,color);
moveIndicatorTo(cell);
currentPlayer=(color==='black')?'white':'black';
updateStatus();
return true;
}
function onCellClick(e){
var coord=e.currentTarget.getAttribute('data-cell');
tryPlace(coord);
}
function initializeBoard(){
var board=document.getElementById('board');
if(!board) return null;
if(initialized){
var ex=board.querySelectorAll('.intersection');
if(ex.length===225 && document.querySelectorAll('#board').length===1) { updateStatus(); return describeLayout(); }
}
board.innerHTML='';
moves=[];occupied={};currentPlayer='black';
for(var r=1;r<=15;r++){
for(var c=0;c<15;c++){
var d=document.createElement('div');
d.className='intersection';
d.setAttribute('data-cell',LETTERS[c]+r);
d.addEventListener('click',onCellClick);
board.appendChild(d);
}
}
for(var i=0;i<15;i++){
var lt=document.createElement('span');lt.className='axis-label';lt.textContent=LETTERS[i];lt.style.left='calc(28px + (578px / 15) * ('+i+' + 0.5))';lt.style.top='6px';lt.style.transform='translateX(-50%)';board.appendChild(lt);
var lb=document.createElement('span');lb.className='axis-label';lb.textContent=LETTERS[i];lb.style.left='calc(28px + (578px / 15) * ('+i+' + 0.5))';lb.style.bottom='6px';lb.style.transform='translateX(-50%)';board.appendChild(lb);
}
for(var rr=1;rr<=15;rr++){
var ll=document.createElement('span');ll.className='axis-label';ll.textContent=String(rr);ll.style.top='calc(28px + (578px / 15) * ('+(rr-1)+' + 0.5))';ll.style.left='6px';ll.style.transform='translateY(-50%)';board.appendChild(ll);
var lr=document.createElement('span');lr.className='axis-label';lr.textContent=String(rr);lr.style.top='calc(28px + (578px / 15) * ('+(rr-1)+' + 0.5))';lr.style.right='6px';lr.style.transform='translateY(-50%)';board.appendChild(lr);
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
var sb=document.getElementById('status-bar');
if(!sb){
sb=document.createElement('div');sb.id='status-bar';document.body.appendChild(sb);
}
sb.textContent='Black to move';
var btn=document.getElementById('start-btn');
if(btn) btn.textContent='Start Match';
initialized=true;
updateStatus();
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
var startButton=null;
if(btn){
var br=btn.getBoundingClientRect();
startButton={x:br.left,y:br.top,left:br.left,top:br.top,width:br.width,height:br.height,centerX:br.left+br.width/2,centerY:br.top+br.height/2};
}
var legendInfo=null;
if(legend&&board){
var lr2=legend.getBoundingClientRect();
var bor=board.getBoundingClientRect();
var boardBottom=bor.top+bor.height;
var gap=lr2.top-boardBottom;
legendInfo={x:lr2.left,y:lr2.top,top:lr2.top,left:lr2.left,width:lr2.width,height:lr2.height,boardBottom:boardBottom,gap:gap,topEdge:lr2.top};
}else if(legend){
var lr3=legend.getBoundingClientRect();
legendInfo={x:lr3.left,y:lr3.top,top:lr3.top,left:lr3.left,width:lr3.width,height:lr3.height,topEdge:lr3.top,gap:0};
}
return {startButton:startButton,legend:legendInfo,cells:cells};
}
function debugState(){
return {moves:moves.map(function(m){return {coord:m.coord,color:m.color};}),currentPlayer:currentPlayer,current:currentPlayer,player:currentPlayer,turn:currentPlayer};
}
function setDemoMoves(sequence){
var board=document.getElementById('board');
if(!board) return debugState();
if(!initialized) initializeBoard();
var cells=board.querySelectorAll('.intersection');
for(var i=0;i<cells.length;i++){
var st=cells[i].querySelectorAll('.placed-stone');
for(var j=0;j<st.length;j++) st[j].parentNode.removeChild(st[j]);
var ind=cells[i].querySelector('#last-move-indicator');
if(ind) ind.parentNode.removeChild(ind);
}
var old=document.getElementById('last-move-indicator');
if(old && old.parentNode) old.parentNode.removeChild(old);
moves=[];occupied={};currentPlayer='black';
if(!sequence||!sequence.length){ updateStatus(); return debugState(); }
for(var k=0;k<sequence.length;k++){
var entry=sequence[k];
var coord=entry.coord||entry.coordName||entry.cell;
var color=entry.color||entry.colour||'black';
color=String(color).toLowerCase();
if(!coord) continue;
if(occupied[coord]) continue;
var cell=findCell(coord);
if(!cell) continue;
occupied[coord]=color;
moves.push({coord:coord,color:color});
renderStone(cell,color);
moveIndicatorTo(cell);
}
if(moves.length){
var last=moves[moves.length-1].color;
currentPlayer=(last==='black')?'white':'black';
}
updateStatus();
return debugState();
}
window.app={initializeBoard:initializeBoard,describeLayout:describeLayout,debugState:debugState,setDemoMoves:setDemoMoves};
})();
