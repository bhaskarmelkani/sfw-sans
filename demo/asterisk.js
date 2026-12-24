(() => {
  const canvas = document.getElementById('asterisk');
  const ctx = canvas?.getContext('2d');
  if (!ctx) return;

  // One arm, repeated every 45 degrees. The last point is the inside corner.
  const radius = 250, half = 48, depth = 110;
  const arm = [
    [radius - 4, -half], [radius, 4 - half], [radius, half - 4],
    [radius - 4, half], [half / Math.tan(Math.PI / 8), half]
  ];
  const outline = [];
  for (let i = 0; i < 8; i++) {
    const a = i * Math.PI / 4, c = Math.cos(a), s = Math.sin(a);
    for (const [x, y] of arm) outline.push([x * c - y * s, x * s + y * c]);
  }

  // Rasterize the glyphs just once, at double resolution for high-DPI screens.
  function texture(width, height, cols, rows, paper, ink, face = false) {
    const tile = document.createElement('canvas');
    tile.width = width * 2;
    tile.height = height * 2;
    const g = tile.getContext('2d');
    g.scale(2, 2);
    if (face) {
      for (const [x, y] of outline) g.lineTo(x + radius, y + radius);
      g.clip();
    }
    g.fillStyle = paper;
    g.fillRect(0, 0, width, height);
    g.fillStyle = ink;
    g.font = 'bold ' + (face ? 17 : 11) + 'px Menlo, Consolas, monospace';
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    let seed = 41;
    for (let row = 0; row < rows; row++) {
      for (let col = 0; col < cols; col++) {
        seed = (seed * 16807) % 2147483647;
        const glyph = '@##$%!*'[seed % 7];
        g.fillText(glyph, (col + 0.5) * width / cols, (row + 0.5) * height / rows + (glyph === '*' ? 2 : 0));
      }
    }
    return tile;
  }

  const face = texture(500, 500, 37, 30, '#ff4516', '#fff', true);
  const side = texture(134, depth, 17, 11, '#e33109', '#a81b00');
  const bottom = texture(134, depth, 17, 11, '#cb2808', '#8e1400');
  let time = 0, tiltX = 0, tiltY = 0, targetX = 0, targetY = 0;

  function draw() {
    const { width, height } = canvas;
    const scale = Math.min(width / 560, height / 526);
    ctx.setTransform(scale, 0, 0, scale, width / 2, height / 2);
    ctx.clearRect(-270, -270, 540, 540);
    const yaw = 0.17 + 0.12 * Math.sin(time * 0.76) + tiltX * 0.22;
    const pitch = 0.41 + 0.11 * Math.sin(time * 0.54) + tiltY * 0.18;
    const spin = 0.21 * Math.sin(time * 0.48);
    const c = Math.cos(yaw), s = Math.sin(yaw);
    const u = Math.cos(pitch), v = Math.sin(pitch);

    // Project the depth axis, then the front plane. Each side is a rectangle
    // spanned by a projected edge and the depth axis, so no mesh is needed.
    const dx = s * u, dy = v;
    ctx.translate(-dx * depth / 2, -dy * depth / 2);
    ctx.transform(c, 0, -s * v, u, 0, 0);
    ctx.rotate(spin);
    const plane = ctx.getTransform();
    const points = outline.map(([x, y]) => [
      (plane.a * x + plane.c * y) / scale, (plane.b * x + plane.d * y) / scale
    ]);
    points.forEach(([x, y], i) => {
      const [x2, y2] = points[(i + 1) % points.length];
      const ex = x2 - x, ey = y2 - y;
      if (ex * dy >= ey * dx) return;
      ctx.setTransform(scale, 0, 0, scale, plane.e, plane.f);
      ctx.transform(ex, ey, dx * depth, dy * depth, x, y);
      const tile = -ex > Math.abs(ey) ? bottom : side;
      // Slight overdraw closes antialiasing seams at the corners.
      const bleed = 0.5 / Math.hypot(ex, ey);
      ctx.drawImage(tile, -bleed, -0.01, 1 + 2 * bleed, 1.01);
    });
    ctx.setTransform(plane);
    ctx.drawImage(face, -radius, -radius, 2 * radius, 2 * radius);
  }

  const button = document.getElementById('motion');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let paused = reduced.matches, visible = false, frame, last;
  function animate(now) {
    // Cap the continuous motion at 30 fps, even on high-refresh displays.
    if (now - last < 32) {
      frame = requestAnimationFrame(animate);
      return;
    }
    const dt = Math.min((now - last) / 1000, 0.05);
    last = now;
    time += dt;
    const ease = 1 - Math.exp(-5 * dt);
    tiltX += (targetX - tiltX) * ease;
    tiltY += (targetY - tiltY) * ease;
    draw();
    frame = requestAnimationFrame(animate);
  }
  function sync() {
    button.setAttribute('aria-label', paused ? 'Play animation' : 'Pause animation');
    cancelAnimationFrame(frame);
    if (paused || !visible || document.hidden) return;
    last = performance.now();
    frame = requestAnimationFrame(animate);
  }
  canvas.addEventListener('pointermove', event => {
    if (event.pointerType === 'touch') return;
    targetX = 2 * event.offsetX / canvas.clientWidth - 1;
    targetY = 2 * event.offsetY / canvas.clientHeight - 1;
  });
  canvas.addEventListener('pointerleave', () => { targetX = targetY = 0; });
  new ResizeObserver(() => {
    const ratio = 2; // Supersample the angled edges even on standard-density screens.
    canvas.width = Math.round(canvas.clientWidth * ratio);
    canvas.height = Math.round(canvas.clientHeight * ratio);
    if (canvas.width && canvas.height) draw();
  }).observe(canvas);
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; sync(); }).observe(canvas);
  document.addEventListener('visibilitychange', sync);
  reduced.addEventListener('change', () => { paused = reduced.matches; sync(); });
  button.addEventListener('click', () => { paused = !paused; sync(); });
  button.hidden = false;
  sync();
})();
