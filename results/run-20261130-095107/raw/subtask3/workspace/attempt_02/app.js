(function(){
var initialized=false;
var LETTERS='ABCDEFGHIJKLMNO'.split('');
var moves=[];
var redoStack=[];
var occupied={};
var currentPlayer='black';
var winner=null;
var gameOver=false;
var isReplaying=false;
var LOG_BASE=1700000000000;
var logLines=[];
function findCell(coord){
var board=document.getElementById('board');
if(!board) return null;
return board.querySelector('.intersection[data-cell="'+coord+'"]');
}
function colorAt(col,row){
if(col<0||col>14||row<1||row>15) return null;
return occupied[LETTERS[col]+row]||null;
}
function computeWinner(){
var dirs=[[1,0],[0,1],[1,1],[1,-1]];
for(var r=1;r<=15;r++){
for(var c=0;c<15;c++){
var col=colorAt(c,r);
if(!col) continue;
for(var d=0;d<dirs.length;d++){
var dx=dirs[d][0],dy=dirs[d][1];
var count=1;
var nc=c+dx,nr=r+dy;
while(colorAt(nc,nr)===col){count++;nc+=dx;nr+=dy;}
nc=c-dx;nr=r-dy;
while(colorAt(nc,nr)===col){count++;nc-=dx;nr-=dy;}
if(count>=5) return col;
}
}
}
return null;
}
function checkWinner(){
var w=computeWinner();
if(w==='black') return 'Black';
if(w==='white') return 'White';
return null;
}
function showWinner(name){
var b=document.getElementById('winner-banner');
if(!b){b=document.createElement('div');b.id='winner-banner';document.body.appendChild(b);}
if(name){b.textContent=name+' wins!';b.hidden=false;b.removeAttribute('hidden');b.style.display='block';}
else{b.textContent='';b.hidden=true;b.setAttribute('hidden','');b.style.display='none';}
}
function updateStatus(){
var sb=document.getElementById('status-bar');
if(!sb){sb=document.createElement('div');sb.id='status-bar';document.body.appendChild(sb);}
if(gameOver&&winner){var n=winner==='black'?'Black':'White';sb.textContent=n+' wins!';}
else if(currentPlayer==='black') sb.textContent='Black to move';
else sb.textContent='White to move';
}
function moveIndicatorTo(cell){
var old=document.getElementById('last-move-indicator');
if(old&&old.parentNode) old.parentNode.removeChild(old);
if(!cell) return null;
var ind=document.createElement('div');
ind.id='last-move-indicator';
cell.appendChild(ind);
return ind;
}
function refreshIndicator(){
var old=document.getElementById('last-move-indicator');
if(old&&old.parentNode) old.parentNode.removeChild(old);
if(!moves.length) return;
var cell=findCell(moves[moves.length-1].coord);
if(cell) moveIndicatorTo(cell);
}
function renderStone(cell,color){
var s=document.createElement('div');
s.className='placed-stone '+color;
s.setAttribute('data-color',color);
cell.appendChild(s);
return s;
}
function addLog(player,coord){logLines.push((LOG_BASE+logLines.length)+','+player+','+coord);persistLog();}
function persistLog(){
try{
var content=logLines.length?logLines.join('\n')+'\n':'';
if(window.__logBridge&&window.__logBridge.save){window.__logBridge.save(content);}
if(navigator.sendBeacon){
try{navigator.sendBeacon('session.log',content);}catch(e){}
}
try{
var xhr=new XMLHttpRequest();
xhr.open('PUT','session.log',true);
xhr.setRequestHeader('Content-Type','text/plain');
xhr.send(content);
}catch(e){}
try{localStorage.setItem('gomoku-session-log',content);}catch(e){}
}catch(e){}
}
function afterMovePlaced(){
var w=computeWinner();
if(w){winner=w;gameOver=true;showWinner(w==='black'?'Black':'White');}
else{winner=null;gameOver=false;showWinner(null);}
updateStatus();
}
function tryPlace(coord){
if(!coord) return false;
if(gameOver||isReplaying) return false;
if(occupied[coord]) return false;
var cell=findCell(coord);
if(!cell) return false;
var color=currentPlayer;
occupied[coord]=color;
moves.push({coord:coord,color:color});
redoStack=[];
renderStone(cell,color);
moveIndicatorTo(cell);
addLog(color,coord);
currentPlayer=(color==='black')?'white':'black';
afterMovePlaced();
return true;
}
function onCellClick(e){tryPlace(e.currentTarget.getAttribute('data-cell'));}
function initializeBoard(){
var board=document.getElementById('board');
if(!board) return null;
if(initialized){
var ex=board.querySelectorAll('.intersection');
if(ex.length===225&&document.querySelectorAll('#board').length===1){updateStatus();return describeLayout();}
}
board.innerHTML='';
moves=[];redoStack=[];occupied={};currentPlayer='black';winner=null;gameOver=false;isReplaying=false;
for(var r=1;r<=15;r++){for(var c=0;c<15;c++){
var d=document.createElement('div');
d.className='intersection';
d.setAttribute('data-cell',LETTERS[c]+r);
d.addEventListener('click',onCellClick);
board.appendChild(d);}}
for(var i=0;i<15;i++){
var lt=document.createElement('span');lt.className='axis-label';lt.textContent=LETTERS[i];lt.style.left='calc(28px + (578px / 15) * ('+i+' + 0.5))';lt.style.top='6px';lt.style.transform='translateX(-50%)';board.appendChild(lt);
var lb=document.createElement('span');lb.className='axis-label';lb.textContent=LETTERS[i];lb.style.left='calc(28px + (578px / 15) * ('+i+' + 0.5))';lb.style.bottom='6px';lb.style.transform='translateX(-50%)';board.appendChild(lb);}
for(var rr=1;rr<=15;rr++){
var ll=document.createElement('span');ll.className='axis-label';ll.textContent=String(rr);ll.style.top='calc(28px + (578px / 15) * ('+(rr-1)+' + 0.5))';ll.style.left='6px';ll.style.transform='translateY(-50%)';board.appendChild(ll);
var lr=document.createElement('span');lr.className='axis-label';lr.textContent=String(rr);lr.style.top='calc(28px + (578px / 15) * ('+(rr-1)+' + 0.5))';lr.style.right='6px';lr.style.transform='translateY(-50%)';board.appendChild(lr);}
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
if(!sb){sb=document.createElement('div');sb.id='status-bar';document.body.appendChild(sb);}
sb.textContent='Black to move';
var ctr=document.getElementById('controls');
if(!ctr){ctr=document.createElement('div');ctr.id='controls';document.body.appendChild(ctr);}
if(!ctr.querySelector('button[data-action="undo"]')){ctr.innerHTML='';
var bu=document.createElement('button');bu.setAttribute('data-action','undo');bu.textContent='Undo';ctr.appendChild(bu);
var br=document.createElement('button');br.setAttribute('data-action','redo');br.textContent='Redo';ctr.appendChild(br);
var bp=document.createElement('button');bp.setAttribute('data-action','replay');bp.textContent='Replay';ctr.appendChild(bp);}
wireControls();
showWinner(null);
var btn=document.getElementById('start-btn');
if(btn) btn.textContent='Start Match';
initialized=true;
updateStatus();
return describeLayout();
}
function wireControls(){
var bu=document.querySelector('button[data-action="undo"]');
var br=document.querySelector('button[data-action="redo"]');
var bp=document.querySelector('button[data-action="replay"]');
if(bu&&!bu._wired){bu._wired=true;bu.addEventListener('click',function(){undo();});}
if(br&&!br._wired){br._wired=true;br.addEventListener('click',function(){redo();});}
if(bp&&!bp._wired){bp._wired=true;bp.addEventListener('click',function(){startReplay();});}
}
function describeLayout(){
var board=document.getElementById('board');
var legend=document.getElementById('legend');
var btn=document.getElementById('start-btn');
var cells={};
if(board){var nodes=board.querySelectorAll('.intersection');
for(var i=0;i<nodes.length;i++){var el=nodes[i];var rc=el.getBoundingClientRect();cells[el.getAttribute('data-cell')]={x:rc.left+rc.width/2,y:rc.top+rc.height/2};}}
var startButton=null;
if(btn){var b2=btn.getBoundingClientRect();startButton={x:b2.left,y:b2.top,left:b2.left,top:b2.top,width:b2.width,height:b2.height,centerX:b2.left+b2.width/2,centerY:b2.top+b2.height/2};}
var legendInfo=null;
if(legend&&board){var lr2=legend.getBoundingClientRect();var bor=board.getBoundingClientRect();var bb=bor.top+bor.height;legendInfo={x:lr2.left,y:lr2.top,top:lr2.top,left:lr2.left,width:lr2.width,height:lr2.height,boardBottom:bb,gap:lr2.top-bb,topEdge:lr2.top};}
else if(legend){var lr3=legend.getBoundingClientRect();legendInfo={x:lr3.left,y:lr3.top,top:lr3.top,left:lr3.left,width:lr3.width,height:lr3.height,topEdge:lr3.top,gap:0};}
return {startButton:startButton,legend:legendInfo,cells:cells};
}
function debugState(){
return {moves:moves.map(function(m){return {coord:m.coord,color:m.color};}),currentPlayer:currentPlayer,current:currentPlayer,player:currentPlayer,turn:currentPlayer,winner:checkWinner(),gameOver:gameOver};
}
function setDemoMoves(sequence){
var board=document.getElementById('board');
if(!board) return debugState();
if(!initialized) initializeBoard();
var cells=board.querySelectorAll('.intersection');
for(var i=0;i<cells.length;i++){
var sts=cells[i].querySelectorAll('.placed-stone');
for(var j=0;j<sts.length;j++) sts[j].parentNode.removeChild(sts[j]);
var ind=cells[i].querySelector('#last-move-indicator');
if(ind) ind.parentNode.removeChild(ind);}
var old=document.getElementById('last-move-indicator');
if(old&&old.parentNode) old.parentNode.removeChild(old);
moves=[];occupied={};redoStack=[];winner=null;gameOver=false;currentPlayer='black';showWinner(null);
if(sequence&&sequence.length){
for(var k=0;k<sequence.length;k++){
var entry=sequence[k];var coord=entry.coord||entry.cell||entry.coordName;var color=String(entry.color||entry.colour||'black').toLowerCase();
if(!coord||occupied[coord]) continue;
var cell=findCell(coord);
if(!cell) continue;
occupied[coord]=color;moves.push({coord:coord,color:color});renderStone(cell,color);moveIndicatorTo(cell);addLog(color,coord);}
if(moves.length) currentPlayer=(moves[moves.length-1].color==='black')?'white':'black';
afterMovePlaced();if(!gameOver) updateStatus();}
else updateStatus();
return debugState();
}
function undo(){
if(isReplaying) return debugState();
if(!moves.length) return debugState();
var last=moves.pop();redoStack.push(last);delete occupied[last.coord];
var cell=findCell(last.coord);
if(cell){var st=cell.querySelectorAll('.placed-stone');for(var i=0;i<st.length;i++) st[i].parentNode.removeChild(st[i]);var ind=cell.querySelector('#last-move-indicator');if(ind) ind.parentNode.removeChild(ind);}
var old=document.getElementById('last-move-indicator');
if(old&&old.parentNode) old.parentNode.removeChild(old);
currentPlayer=last.color;winner=null;gameOver=false;showWinner(null);refreshIndicator();updateStatus();
return debugState();
}
function redo(){
if(isReplaying) return debugState();
if(!redoStack.length) return debugState();
var m=redoStack.pop();
if(occupied[m.coord]) return debugState();
var cell=findCell(m.coord);
if(!cell){redoStack.push(m);return debugState();}
occupied[m.coord]=m.color;moves.push(m);renderStone(cell,m.color);moveIndicatorTo(cell);
currentPlayer=(m.color==='black')?'white':'black';afterMovePlaced();
return debugState();
}
function sleep(ms){return new Promise(function(res){setTimeout(res,ms);});}
function startReplay(){
if(isReplaying) return Promise.resolve(debugState());
if(!moves.length) return Promise.resolve(debugState());
var snapshot=moves.map(function(m){return {coord:m.coord,color:m.color};});
isReplaying=true;addLog('system','replay-start');
var board=document.getElementById('board');
var cells=board.querySelectorAll('.intersection');
for(var i=0;i<cells.length;i++){var sts=cells[i].querySelectorAll('.placed-stone');for(var j=0;j<sts.length;j++) sts[j].parentNode.removeChild(sts[j]);var ind=cells[i].querySelector('#last-move-indicator');if(ind) ind.parentNode.removeChild(ind);}
var old=document.getElementById('last-move-indicator');
if(old&&old.parentNode) old.parentNode.removeChild(old);
moves=[];occupied={};redoStack=[];winner=null;gameOver=true;showWinner(null);
var sb=document.getElementById('status-bar');if(sb) sb.textContent='Replaying...';
var chain=Promise.resolve();
snapshot.forEach(function(m){chain=chain.then(function(){var cell=findCell(m.coord);if(cell){occupied[m.coord]=m.color;moves.push(m);renderStone(cell,m.color);moveIndicatorTo(cell);}return sleep(400);});});
return chain.then(function(){
if(moves.length) currentPlayer=(moves[moves.length-1].color==='black')?'white':'black';
winner=computeWinner();
if(winner){gameOver=true;showWinner(winner==='black'?'Black':'White');}else{gameOver=false;showWinner(null);}
isReplaying=false;addLog('system','replay-end');updateStatus();
return debugState();});
}
function exportLog(){if(!logLines.length) return '';return logLines.join('\n')+'\n';}
wireControls();
window.app={initializeBoard:initializeBoard,describeLayout:describeLayout,debugState:debugState,setDemoMoves:setDemoMoves,undo:undo,redo:redo,startReplay:startReplay,checkWinner:checkWinner,exportLog:exportLog};
})();
