(function () {
  var LETTERS = 'ABCDEFGHIJKLMNO'.split('');
  var initialized = false;
  var cachedLayout = null;
  function clearBoard() {
    var board = document.getElementById('board');
    board.innerHTML = '';
    var wrap = document.getElementById('board-wrap');
    if (wrap) {
      var olds = wrap.querySelectorAll('.axis-label');
      for (var i = 0; i < olds.length; i++) olds[i].remove();
    }
  }
  function initializeBoard() {
    var board = document.getElementById('board');
    if (!board) return null;
    var existing = board.querySelectorAll('.intersection');
    if (initialized && existing.length === 225) {
      return describeLayout();
    }
    clearBoard();
    var frag = document.createDocumentFragment();
    for (var r = 0; r < 15; r++) {
      for (var c = 0; c < 15; c++) {
        var d = document.createElement('div');
        d.className = 'intersection';
        d.setAttribute('data-cell', LETTERS[c] + (r + 1));
        d.setAttribute('role', 'gridcell');
        frag.appendChild(d);
      }
    }
    board.appendChild(frag);
    var wrap = document.getElementById('board-wrap');
    var boardW = 640;
    var step = boardW / 15;
    for (var c2 = 0; c2 < 15; c2++) {
      var top = document.createElement('div');
      top.className = 'axis-label col-axis';
      top.textContent = LETTERS[c2];
      top.style.left = (c2 * step) + 'px';
      top.style.width = step + 'px';
      wrap.appendChild(top);
    }
    for (var r2 = 0; r2 < 15; r2++) {
      var left = document.createElement('div');
      left.className = 'axis-label row-axis';
      left.textContent = String(r2 + 1);
      left.style.top = (r2 * step) + 'px';
      left.style.height = step + 'px';
      wrap.appendChild(left);
    }
    initialized = true;
    cachedLayout = describeLayout();
    return cachedLayout;
  }
  function center(rect) {
    return { x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 };
  }
  function describeLayout() {
    var board = document.getElementById('board');
    var btn = document.getElementById('start-btn');
    var legend = document.getElementById('legend');
    var btnRect = btn ? btn.getBoundingClientRect() : { left: 0, top: 0, width: 0, height: 0, right: 0, bottom: 0 };
    var legRect = legend ? legend.getBoundingClientRect() : { left: 0, top: 0, width: 0, height: 0, right: 0, bottom: 0 };
    var boardRect = board ? board.getBoundingClientRect() : { left: 0, top: 0, width: 0, height: 0, right: 0, bottom: 0 };
    var bc = center(btnRect);
    var lc = center(legRect);
    var cells = {};
    if (board) {
      var nodes = board.querySelectorAll('.intersection');
      for (var i = 0; i < nodes.length; i++) {
        var el = nodes[i];
        var key = el.getAttribute('data-cell');
        var rc = el.getBoundingClientRect();
        var cc = center(rc);
        cells[key] = { x: cc.x, y: cc.y };
      }
    }
    var payload = {
      startButton: { x: bc.x, y: bc.y, left: btnRect.left, top: btnRect.top, right: btnRect.right, bottom: btnRect.bottom, width: btnRect.width, height: btnRect.height },
      legend: { x: lc.x, y: lc.y, left: legRect.left, top: legRect.top, right: legRect.right, bottom: legRect.bottom, width: legRect.width, height: legRect.height },
      board: { left: boardRect.left, top: boardRect.top, right: boardRect.right, bottom: boardRect.bottom, width: boardRect.width, height: boardRect.height, x: boardRect.left + boardRect.width / 2, y: boardRect.top + boardRect.height / 2 },
      cells: cells
    };
    cachedLayout = payload;
    return payload;
  }
  window.app = {
    initializeBoard: initializeBoard,
    describeLayout: describeLayout
  };
  function auto() { try { initializeBoard(); } catch (e) {} }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', auto);
  } else {
    auto();
  }
  window.addEventListener('load', auto);
})();
