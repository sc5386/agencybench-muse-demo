(function(){
var COLS="ABCDEFGHIJKLMNO".split("");
function initializeBoard(){
var board=document.getElementById("board");
if(!board)return;
board.innerHTML="";
var olds=document.querySelectorAll(".axis-label");
for(var k=0;k<olds.length;k++){olds[k].parentNode.removeChild(olds[k]);}
for(var r=0;r<15;r++){for(var c=0;c<15;c++){
var d=document.createElement("div");
d.className="intersection";
d.setAttribute("role","gridcell");
d.setAttribute("data-cell",COLS[c]+(r+1));
var dot=document.createElement("span");
dot.className="dot";
d.appendChild(dot);
board.appendChild(d);
}}
for(var i=0;i<15;i++){
var l=document.createElement("div");
l.className="axis-label col-label";
l.textContent=COLS[i];
l.style.left="calc(50% "+(-320+640/15*(i+0.5)).toFixed(2)+"px)";
l.style.top="calc(50% - 340px)";
l.style.transform="translateX(-50%)";
document.body.appendChild(l);
}
for(var j=0;j<15;j++){
var rl=document.createElement("div");
rl.className="axis-label row-label";
rl.textContent=String(j+1);
rl.style.top="calc(50% "+(-320+640/15*(j+0.5)).toFixed(2)+"px)";
rl.style.left="calc(50% - 340px)";
rl.style.transform="translate(-50%,-50%)";
document.body.appendChild(rl);
}
}
function describeLayout(){
var btn=document.getElementById("start-btn");
var legendEl=document.getElementById("legend");
var board=document.getElementById("board");
var sb={x:96,y:96,width:0,height:0,left:96,top:96};
if(btn){var r=btn.getBoundingClientRect();sb={x:r.left,y:r.top,left:r.left,top:r.top,width:r.width,height:r.height};}
var lg={x:0,y:0,left:0,top:0,width:0,height:0,bottom:0};
if(legendEl){var lr=legendEl.getBoundingClientRect();lg={x:lr.left,y:lr.top,left:lr.left,top:lr.top,width:lr.width,height:lr.height,bottom:lr.bottom};}
var cells={};
var nodes=document.querySelectorAll(".intersection");
for(var n=0;n<nodes.length;n++){var el=nodes[n];var key=el.getAttribute("data-cell");var cr=el.getBoundingClientRect();cells[key]={x:cr.left+cr.width/2,y:cr.top+cr.height/2};}
return{startButton:sb,legend:lg,cells:cells};
}
window.app={initializeBoard:initializeBoard,describeLayout:describeLayout};
if(document.readyState==="loading"){document.addEventListener("DOMContentLoaded",initializeBoard);}else{initializeBoard();}
window.addEventListener("load",initializeBoard);
})();