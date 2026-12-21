(() => {
  const canvas = document.getElementById('game');
  const ctx = canvas.getContext('2d');
  const scoreEl = document.getElementById('score');
  const bestEl = document.getElementById('best');
  const levelEl = document.getElementById('level');
  const statusEl = document.getElementById('status');
  const overlay = document.getElementById('overlay');
  const overlayTitle = document.getElementById('overlay-title');
  const overlayText = document.getElementById('overlay-text');
  const startBtn = document.getElementById('start-btn');

  const TILE = 32;
  const COLS = 30; // 960
  const ROWS = 20; // 640
  const W = COLS * TILE;
  const H = ROWS * TILE;
  canvas.width = W;
  canvas.height = H;

  const assetNames = ['ground', 'wall', 'apple', 'snake_head', 'snake_body', 'snake_turn', 'snake_tail'];
  const images = {};
  let assetsReady = false;

  function loadAssets() {
    let loaded = 0;
    return new Promise((resolve) => {
      assetNames.forEach((name) => {
        const img = new Image();
        img.onload = () => { loaded++; if (loaded === assetNames.length) { assetsReady = true; resolve(); } };
        img.onerror = () => { loaded++; if (loaded === assetNames.length) { assetsReady = true; resolve(); } };
        img.src = `assets/${name}.png`;
        images[name] = img;
      });
    });
  }

  // Maze layout: 0 empty, 1 wall
  function buildMaze() {
    const m = Array.from({ length: ROWS }, () => Array(COLS).fill(0));
    // border
    for (let x = 0; x < COLS; x++) { m[0][x] = 1; m[ROWS - 1][x] = 1; }
    for (let y = 0; y < ROWS; y++) { m[y][0] = 1; m[y][COLS - 1] = 1; }

    const addRect = (x, y, w, h) => {
      for (let yy = y; yy < y + h; yy++) {
        for (let xx = x; xx < x + w; xx++) {
          if (yy > 0 && yy < ROWS - 1 && xx > 0 && xx < COLS - 1) m[yy][xx] = 1;
        }
      }
    };
    const carve = (x, y) => { if (y > 0 && y < ROWS - 1 && x > 0 && x < COLS - 1) m[y][x] = 0; };

    // Internal stone formations (maze-like but open)
    addRect(4, 3, 5, 1);
    addRect(8, 3, 1, 3);
    addRect(13, 2, 1, 4);
    addRect(13, 5, 4, 1);
    addRect(20, 3, 6, 1);
    addRect(25, 3, 1, 3);

    addRect(3, 7, 1, 4);
    addRect(3, 10, 5, 1);
    addRect(10, 8, 4, 1);
    addRect(12, 8, 1, 4);
    addRect(17, 8, 1, 5);
    addRect(17, 10, 4, 1);
    addRect(23, 7, 1, 4);
    addRect(23, 7, 4, 1);

    addRect(6, 14, 5, 1);
    addRect(6, 14, 1, 3);
    addRect(13, 14, 1, 4);
    addRect(13, 15, 4, 1);
    addRect(20, 14, 5, 1);
    addRect(24, 14, 1, 3);

    // small center accents
    addRect(2, 16, 2, 1);
    addRect(27, 16, 1, 1);

    // carve a few passages to keep flow
    carve(5, 3); carve(15, 5); carve(21, 3); carve(7, 14); carve(21, 14);
    carve(10, 10); carve(18, 10);

    // ensure spawn area clear
    for (let y = 8; y <= 12; y++) {
      for (let x = 4; x <= 12; x++) m[y][x] = 0;
    }
    // ensure around spawn
    for (let y = 9; y <= 11; y++) for (let x = 3; x <= 13; x++) m[y][x] = 0;
    return m;
  }

  let maze = buildMaze();

  const DIRS = {
    up: { x: 0, y: -1 },
    down: { x: 0, y: 1 },
    left: { x: -1, y: 0 },
    right: { x: 1, y: 0 },
  };
  const DIR_LIST = [DIRS.up, DIRS.down, DIRS.left, DIRS.right];

  function sameDir(a, b) { return a.x === b.x && a.y === b.y; }
  function isOpposite(a, b) { return a.x === -b.x && a.y === -b.y; }
  function dirKey(d) { if (d.x === 1) return 'right'; if (d.x === -1) return 'left'; if (d.y === 1) return 'down'; return 'up'; }

  let snake, dir, nextDir, food, score, best, gameOver, paused, won, started;
  let moveTimer = 0;
  let moveDelay = 120; // ms per step
  let lastTime = 0;
  let tickAlpha = 0; // interpolation 0..1 between steps
  let particles = [];
  let shake = 0;
  let turnQueued = false;

  best = parseInt(localStorage.getItem('snake_best_realistic') || '0', 10) || 0;
  bestEl.textContent = String(best);

  function reset() {
    maze = buildMaze();
    const startY = 10;
    const startX = 8;
    snake = [
      { x: startX, y: startY },
      { x: startX - 1, y: startY },
      { x: startX - 2, y: startY },
    ];
    // prev positions for interpolation
    snake.forEach(s => { s.px = s.x; s.py = s.y; });
    dir = { ...DIRS.right };
    nextDir = { ...DIRS.right };
    score = 0;
    moveDelay = 120;
    moveTimer = 0;
    tickAlpha = 0;
    particles = [];
    shake = 0;
    turnQueued = false;
    gameOver = false;
    paused = false;
    won = false;
    started = false;
    placeFood();
    syncHud();
    setStatus('Press Play or an arrow key to start.');
  }

  function syncHud() {
    scoreEl.textContent = String(score);
    bestEl.textContent = String(best);
    const level = 1 + Math.floor(score / 4);
    levelEl.textContent = String(level);
  }

  function setStatus(msg) { statusEl.textContent = msg; }

  function cellFree(x, y) {
    if (x < 0 || x >= COLS || y < 0 || y >= ROWS) return false;
    if (maze[y][x] === 1) return false;
    return !snake.some(s => s.x === x && s.y === y);
  }

  function placeFood() {
    const empties = [];
    for (let y = 0; y < ROWS; y++) {
      for (let x = 0; x < COLS; x++) {
        if (cellFree(x, y)) empties.push({ x, y });
      }
    }
    if (empties.length === 0) {
      food = null;
      won = true;
      gameOver = true;
      showOverlay('You Win!', `Perfect run. Score: ${score}. Press Play or R to go again.`, 'Play Again');
      return;
    }
    food = empties[Math.floor(Math.random() * empties.length)];
  }

  function spawnEatParticles(cx, cy) {
    for (let i = 0; i < 10; i++) {
      const a = Math.random() * Math.PI * 2;
      const sp = 20 + Math.random() * 60;
      particles.push({
        x: cx, y: cy,
        vx: Math.cos(a) * sp,
        vy: Math.sin(a) * sp - 20,
        life: 0.5 + Math.random() * 0.4,
        max: 0.5 + Math.random() * 0.4,
        size: 2 + Math.random() * 3,
        color: Math.random() < 0.5 ? '#d9c06a' : '#9fcb62'
      });
    }
  }

  function updateParticles(dt) {
    for (const p of particles) {
      p.life -= dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.vy += 40 * dt;
    }
    particles = particles.filter(p => p.life > 0);
    if (shake > 0) shake = Math.max(0, shake - dt * 8);
  }

  function step() {
    if (gameOver || paused || !started) return;
    turnQueued = false;

    // commit interpolation base
    for (const s of snake) { s.px = s.x; s.py = s.y; }

    dir = nextDir;
    const head = snake[0];
    const nx = head.x + dir.x;
    const ny = head.y + dir.y;

    // collision with walls
    if (nx < 0 || nx >= COLS || ny < 0 || ny >= ROWS || maze[ny][nx] === 1) {
      endGame(false);
      return;
    }
    // collision with self (allow tail move case handled after)
    const willEat = food && nx === food.x && ny === food.y;
    const bodyToCheck = willEat ? snake : snake.slice(0, -1);
    if (bodyToCheck.some(s => s.x === nx && s.y === ny)) {
      endGame(false);
      return;
    }

    snake.unshift({ x: nx, y: ny, px: head.x, py: head.y });

    if (willEat) {
      score += 1;
      if (score > best) {
        best = score;
        localStorage.setItem('snake_best_realistic', String(best));
      }
      spawnEatParticles(nx * TILE + TILE / 2, ny * TILE + TILE / 2);
      moveDelay = Math.max(65, 120 - Math.floor(score / 2) * 4);
      placeFood();
      syncHud();
      setStatus(score % 4 === 0 ? 'Faster now. Stay sharp.' : 'Crunch. Keep going.');
    } else {
      snake.pop();
    }
  }

  function endGame(victory) {
    gameOver = true;
    won = victory;
    shake = 0.5;
    if (victory) {
      showOverlay('You Win!', `The maze is cleared. Score: ${score}.`, 'Play Again');
      setStatus('You cleared the maze.');
    } else {
      showOverlay('Game Over', `The serpent hit an obstacle. Score: ${score}.`, 'Try Again');
      setStatus('Game over. Press R or Play to restart.');
    }
  }

  function showOverlay(title, text, button) {
    overlayTitle.textContent = title;
    overlayText.textContent = text;
    startBtn.textContent = button;
    overlay.classList.remove('hidden');
  }

  function hideOverlay() { overlay.classList.add('hidden'); }

  function togglePause() {
    if (gameOver || !started) return;
    paused = !paused;
    if (paused) {
      showOverlay('Paused', 'Take a breath. The serpent will wait.', 'Resume');
      setStatus('Paused.');
    } else {
      hideOverlay();
      setStatus('Back on the hunt.');
    }
  }

  function startOrResume() {
    if (gameOver) {
      reset();
      started = true;
      hideOverlay();
      setStatus('Hunt the apple. Avoid stone walls.');
      step();
      return;
    }
    if (!started) {
      started = true;
      hideOverlay();
      setStatus('Hunt the apple. Avoid stone walls.');
      step();
      moveTimer = 0;
      return;
    }
    if (paused) {
      paused = false;
      hideOverlay();
      setStatus('Back on the hunt.');
      return;
    }
    hideOverlay();
  }

  // Input
  window.addEventListener('keydown', (e) => {
    const k = e.key.toLowerCase();
    if (['arrowup','arrowdown','arrowleft','arrowright','w','a','s','d','p','r',' '].includes(k)) {
      e.preventDefault();
    }
    if (k === 'p') { togglePause(); return; }
    if (k === 'r') { reset(); started = true; hideOverlay(); setStatus('Hunt the apple. Avoid stone walls.'); return; }
    if (k === ' ' || k === 'enter') { startOrResume(); return; }

    let nd = null;
    if (k === 'arrowup' || k === 'w') nd = DIRS.up;
    else if (k === 'arrowdown' || k === 's') nd = DIRS.down;
    else if (k === 'arrowleft' || k === 'a') nd = DIRS.left;
    else if (k === 'arrowright' || k === 'd') nd = DIRS.right;
    if (!nd) return;

    if (!started && !gameOver) {
      started = true;
      hideOverlay();
      setStatus('Hunt the apple. Avoid stone walls.');
      nextDir = nd;
      turnQueued = true;
      step();
      moveTimer = 0;
      tickAlpha = 0;
      return;
    }
    if (paused || gameOver || isOpposite(nd, dir) || sameDir(nd, nextDir)) return;

    nextDir = nd;
    turnQueued = true;
    step();
    moveTimer = 0;
    tickAlpha = 0;
  });

  canvas.addEventListener('pointerdown', (e) => {
    if (gameOver || paused || !started) return;
    e.preventDefault();
    const rect = canvas.getBoundingClientRect();
    const px = ((e.clientX - rect.left) / rect.width) * COLS;
    const py = ((e.clientY - rect.top) / rect.height) * ROWS;
    const head = snake[0];
    const dx = px - (head.x + 0.5);
    const dy = py - (head.y + 0.5);

    let nd = null;
    if (Math.abs(dx) > Math.abs(dy)) nd = dx > 0 ? DIRS.right : DIRS.left;
    else if (Math.abs(dy) > 0.05) nd = dy > 0 ? DIRS.down : DIRS.up;
    if (!nd || paused || gameOver || isOpposite(nd, dir) || sameDir(nd, nextDir)) return;

    nextDir = nd;
    turnQueued = true;
    step();
    moveTimer = 0;
    tickAlpha = 0;
  });

  startBtn.addEventListener('click', startOrResume);

  function lerp(a, b, t) { return a + (b - a) * t; }

  function interpPos(seg) {
    // interpolate from previous to current cell
    const t = tickAlpha;
    return {
      x: lerp(seg.px, seg.x, t) * TILE,
      y: lerp(seg.py, seg.y, t) * TILE,
    };
  }

  function drawBackground() {
    // grass tiles
    const g = images.ground;
    for (let y = 0; y < ROWS; y++) {
      for (let x = 0; x < COLS; x++) {
        if (g && g.complete && g.naturalWidth) {
          ctx.drawImage(g, x * TILE, y * TILE, TILE, TILE);
        } else {
          ctx.fillStyle = (x + y) % 2 === 0 ? '#3f6b3a' : '#3a6336';
          ctx.fillRect(x * TILE, y * TILE, TILE, TILE);
        }
      }
    }
    // subtle vignette/lighting
    const grad = ctx.createRadialGradient(W * 0.45, H * 0.35, 80, W * 0.5, H * 0.55, 520);
    grad.addColorStop(0, 'rgba(255,255,220,0.08)');
    grad.addColorStop(1, 'rgba(0,0,0,0.28)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, W, H);

    // ambient leaf shadows
    ctx.save();
    ctx.globalAlpha = 0.08;
    ctx.fillStyle = '#0f1a0e';
    for (let i = 0; i < 18; i++) {
      const x = (i * 137) % W;
      const y = (i * 89) % H;
      ctx.beginPath();
      ctx.ellipse(x, y, 90, 28, (i * 0.7), 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  function drawWalls() {
    const wimg = images.wall;
    for (let y = 0; y < ROWS; y++) {
      for (let x = 0; x < COLS; x++) {
        if (maze[y][x] !== 1) continue;
        const px = x * TILE;
        const py = y * TILE;

        // shadow
        ctx.fillStyle = 'rgba(0,0,0,0.28)';
        ctx.fillRect(px + 3, py + 4, TILE, TILE);

        if (wimg && wimg.complete && wimg.naturalWidth) {
          ctx.drawImage(wimg, px, py, TILE, TILE);
        } else {
          ctx.fillStyle = '#7a756f';
          ctx.fillRect(px, py, TILE, TILE);
        }

        // edge highlights for depth
        ctx.fillStyle = 'rgba(255,255,255,0.08)';
        ctx.fillRect(px, py, TILE, 2);
        ctx.fillRect(px, py, 2, TILE);
        ctx.fillStyle = 'rgba(0,0,0,0.18)';
        ctx.fillRect(px, py + TILE - 2, TILE, 2);
        ctx.fillRect(px + TILE - 2, py, 2, TILE);
      }
    }
  }

  function drawFood() {
    if (!food) return;
    const p = { x: food.x * TILE, y: food.y * TILE };
    const bob = Math.sin(perfNow() / 220) * 2;
    // shadow
    ctx.save();
    ctx.fillStyle = 'rgba(0,0,0,0.25)';
    ctx.beginPath();
    ctx.ellipse(p.x + TILE / 2 + 2, p.y + TILE - 5, 10, 4, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    const img = images.apple;
    if (img && img.complete && img.naturalWidth) {
      ctx.drawImage(img, p.x, p.y + bob - 2, TILE, TILE);
    } else {
      ctx.fillStyle = '#d33';
      ctx.beginPath();
      ctx.arc(p.x + TILE / 2, p.y + TILE / 2 + bob, 10, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  function segDir(a, b) {
    // direction from a to b
    const dx = b.x - a.x;
    const dy = b.y - a.y;
    if (Math.abs(dx) > 1) return { x: Math.sign(dx) * -1, y: 0 }; // wrap guard (not used)
    if (Math.abs(dy) > 1) return { x: 0, y: Math.sign(dy) * -1 };
    if (dx === 0 && dy === 0) return { x: 1, y: 0 };
    return { x: Math.sign(dx), y: Math.sign(dy) };
  }

  function angleForDir(d) {
    if (d.x === 1) return 0;
    if (d.x === -1) return Math.PI;
    if (d.y === 1) return Math.PI / 2;
    return -Math.PI / 2;
  }

  function drawSnake() {
    if (!snake || snake.length === 0) return;

    // Build draw list from tail to head so head is on top
    const parts = [];
    for (let i = snake.length - 1; i >= 0; i--) {
      parts.push(i);
    }

    for (const i of parts) {
      const seg = snake[i];
      const pos = interpPos(seg);
      const cx = pos.x + TILE / 2;
      const cy = pos.y + TILE / 2;

      let img = images.snake_body;
      let angle = 0;
      let squeezeX = 1;
      let squeezeY = 1;

      if (i === 0) {
        img = images.snake_head;
        angle = angleForDir(dir);
      } else if (i === snake.length - 1) {
        img = images.snake_tail;
        const prev = snake[i - 1];
        const d = segDir(seg, prev); // points toward body/head
        // tail should point away from body (toward end)
        angle = angleForDir({ x: -d.x, y: -d.y });
      } else {
        const prev = snake[i - 1];
        const next = snake[i + 1];
        const dPrev = segDir(seg, prev); // toward head
        const dNext = segDir(seg, next); // toward tail
        // straight?
        if (dPrev.x === -dNext.x && dPrev.y === -dNext.y) {
          img = images.snake_body;
          angle = angleForDir(dPrev.x !== 0 ? dPrev : dNext);
          if (dPrev.y !== 0) { squeezeX = 0.95; squeezeY = 1.02; }
        } else {
          // turn: use turn sprite, rotate to match corner
          img = images.snake_turn || images.snake_body;
          // determine corner orientation based on which directions are connected
          const hasUp = (dPrev.y === -1 || dNext.y === -1);
          const hasDown = (dPrev.y === 1 || dNext.y === 1);
          const hasLeft = (dPrev.x === -1 || dNext.x === -1);
          const hasRight = (dPrev.x === 1 || dNext.x === 1);
          if (hasUp && hasRight) angle = -Math.PI / 2;
          else if (hasRight && hasDown) angle = 0;
          else if (hasDown && hasLeft) angle = Math.PI / 2;
          else if (hasLeft && hasUp) angle = Math.PI;
          else angle = angleForDir(dPrev);
        }
      }

      // shadow
      ctx.save();
      ctx.fillStyle = 'rgba(0,0,0,0.22)';
      ctx.beginPath();
      ctx.ellipse(cx + 2, cy + 6, TILE * 0.38, TILE * 0.24, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(angle);
      ctx.scale(squeezeX, squeezeY);
      if (img && img.complete && img.naturalWidth) {
        ctx.drawImage(img, -TILE / 2, -TILE / 2, TILE, TILE);
      } else {
        // fallback
        const r = TILE * 0.38;
        ctx.fillStyle = i === 0 ? '#6ea84a' : '#588f3d';
        ctx.beginPath();
        ctx.ellipse(0, 0, r + (i === 0 ? 2 : 0), r - 1, 0, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }
  }

  function drawParticles() {
    for (const p of particles) {
      const a = Math.max(0, p.life / p.max);
      ctx.globalAlpha = a;
      ctx.fillStyle = p.color;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.globalAlpha = 1;
  }

  function perfNow() { return performance.now(); }

  function render() {
    ctx.save();
    // screen shake
    if (shake > 0) {
      const s = shake * 6;
      ctx.translate((Math.random() - 0.5) * s, (Math.random() - 0.5) * s);
    }

    ctx.clearRect(-10, -10, W + 20, H + 20);
    drawBackground();
    drawWalls();
    drawFood();
    drawSnake();
    drawParticles();

    // subtle top sheen
    const sheen = ctx.createLinearGradient(0, 0, 0, 120);
    sheen.addColorStop(0, 'rgba(255,255,255,0.06)');
    sheen.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = sheen;
    ctx.fillRect(0, 0, W, 120);

    ctx.restore();
  }

  function frame(ts) {
    if (!lastTime) lastTime = ts;
    const dt = Math.min(0.05, (ts - lastTime) / 1000);
    lastTime = ts;

    if (!gameOver && !paused && started) {
      moveTimer += dt * 1000;
      const stepThreshold = turnQueued ? moveDelay * 0.88 : moveDelay;
      while (moveTimer >= stepThreshold) {
        moveTimer -= moveDelay;
        step();
        if (gameOver) { moveTimer = 0; break; }
      }
      tickAlpha = gameOver ? 1 : Math.min(1, moveTimer / moveDelay);
    } else {
      tickAlpha = started ? 1 : 0;
    }

    updateParticles(dt);
    render();
    requestAnimationFrame(frame);
  }

  async function init() {
    reset();
    showOverlay('Wild Serpent', 'Guide the serpent through the stone maze and eat the apples. Don\'t hit walls or yourself.', 'Play');
    setStatus('Loading textures...');
    await loadAssets();
    if (!gameOver && score === 0) setStatus('Ready. Press Play or an arrow key to start.');
    requestAnimationFrame(frame);
  }

  init();
})();
