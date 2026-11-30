(function(){
var COLS="ABCDEFGHIJKLMNO".split("");
var CELL=640/15;
var moves=[];
var occupied={};
var currentPlayer="black";
function cap(s){return s.charAt(0).toUpperCase()+s.slice(1);}
function updateStatus(){var el=document.getElementById("status-bar");if(el){el.textContent=cap(currentPlayer)+" to move";}}
function cellCenter(el){var r=el.getBoundingClientRect();return{x:r.left+r.width/2,y:r.top+r.height/2};}
function moveIndicatorTo(coord){
var cell=document.querySelector('.intersection[data-cell="'+coord+'"]');
if(!cell)return;
var ind=document.getElementById("last-move-indicator");
if(!ind){ind=document.createElement("div");ind.id="last-move-indicator";document.body.appendChild(ind);}
var c=cellCenter(cell);
ind.style.left=c.x+"px";
ind.style.top=c.y+"px";
}
function renderStone(cell,color){
var dot=cell.querySelector(".dot");if(dot){dot.style.display="none";}
var old=cell.querySelector(".placed-stone");if(old){old.remove();}
var s=document.createElement("div");s.className="placed-stone "+color;cell.appendChild(s);
}
function tryPlace(coord,color){
if(occupied[coord]){return false;}
var cell=document.querySelector('.intersection[data-cell="'+coord+'"]');
if(!cell){return false;}
occupied[coord]=color;
moves.push({coord:coord,color:color});
renderStone(cell,color);
moveIndicatorTo(coord);
return true;
}
function handleClick(coord){
if(occupied[coord]){updateStatus();return false;}
var ok=tryPlace(coord,currentPlayer);
if(ok){currentPlayer=(currentPlayer==="black")?"white":"black";updateStatus();return true;}
updateStatus();return false;
}
function initializeBoard(){
var board=document.getElementById("board");
if(!board)return;
board.innerHTML="";
var olds=document.querySelectorAll(".axis-label");
for(var k=0;k<olds.length;k++){if(olds[k].parentNode)olds[k].parentNode.removeChild(olds[k]);}
var ind=document.getElementById("last-move-indicator");
if(ind&&ind.parentNode){ind.parentNode.removeChild(ind);}
moves=[];occupied={};currentPlayer="black";
for(var r=0;r<15;r++){for(var c=0;c<15;c++){
var coord=COLS[c]+(r+1);
var d=document.createElement("div");
d.className="intersection";
d.setAttribute("role","gridcell");
d.setAttribute("data-cell",coord);
(function(cc){d.addEventListener("click",function(){handleClick(cc);});})(coord);
var dot=document.createElement("span");dot.className="dot";d.appendChild(dot);
board.appendChild(d);
}}
for(var i=0;i<15;i++){
var off=(-320+CELL*(i+0.5)).toFixed(2);
var l=document.createElement("div");l.className="axis-label col-label";l.textContent=COLS[i];
l.style.left="calc(50% + "+off+"px)";l.style.top="calc(50% - 342px)";l.style.transform="translateX(-50%)";
document.body.appendChild(l);
}
for(var j=0;j<15;j++){
var off2=(-320+CELL*(j+0.5)).toFixed(2);
var rl=document.createElement("div");rl.className="axis-label row-label";rl.textContent=String(j+1);
rl.style.top="calc(50% + "+off2+"px)";rl.style.left="calc(50% - 342px)";rl.style.transform="translate(-50%,-50%)";
document.body.appendChild(rl);
}
updateStatus();
}
function describeLayout(){
var btn=document.getElementById("start-btn");
var legendEl=document.getElementById("legend");
var sb={x:96,y:96,width:0,height:0,left:96,top:96};
if(btn){var r=btn.getBoundingClientRect();sb={x:r.left,y:r.top,left:r.left,top:r.top,width:r.width,height:r.height};}
var lg={x:0,y:0,left:0,top:0,width:0,height:0,bottom:0};
if(legendEl){var lr=legendEl.getBoundingClientRect();lg={x:lr.left,y:lr.top,left:lr.left,top:lr.top,width:lr.width,height:lr.height,bottom:lr.bottom};}
var cells={};
var nodes=document.querySelectorAll("#board .intersection");
for(var n=0;n<nodes.length;n++){var el=nodes[n];var key=el.getAttribute("data-cell");var cr=el.getBoundingClientRect();cells[key]={x:cr.left+cr.width/2,y:cr.top+cr.height/2};}
return{startButton:sb,legend:lg,cells:cells};
}
function debugState(){
return{moves:moves.map(function(m){return{coord:m.coord,color:m.color};}),currentPlayer:currentPlayer,player:currentPlayer,history:moves.map(function(m){return{coord:m.coord,color:m.color};})};
}
function setDemoMoves(sequence){
moves=[];occupied={};currentPlayer="black";
var cells=document.querySelectorAll("#board .intersection");
for(var i=0;i<cells.length;i++){var dot=cells[i].querySelector(".dot");if(dot){dot.style.display="";}var st=cells[i].querySelector(".placed-stone");if(st){st.remove();}}
var ind=document.getElementById("last-move-indicator");
if(ind&&ind.parentNode){ind.parentNode.removeChild(ind);}
if(!sequence||!sequence.length){updateStatus();return debugState();}
for(var s=0;s<sequence.length;s++){
var item=sequence[s];var coord=item.coord;var color=item.color||currentPlayer;
var ok=tryPlace(coord,color);
if(ok){currentPlayer=(color==="black")?"white":"black";}
}
updateStatus();
return debugState();
}
window.app={initializeBoard:initializeBoard,describeLayout:describeLayout,debugState:debugState,setDemoMoves:setDemoMoves};
if(document.readyState==="loading"){document.addEventListener("DOMContentLoaded",initializeBoard);}else{initializeBoard();}
window.addEventListener("load",initializeBoard);
})();