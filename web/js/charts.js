// The two charts and the table, all from results.json (python -m leukemia studies).

const $ = (selector, root = document) => root.querySelector(selector);
const NS = 'http://www.w3.org/2000/svg';
const percent = (share) => `${share > 0.99 && share < 0.9995 ? (share * 100).toFixed(1) : Math.round(share * 100)}%`;

function draw(parent, tag, attributes, text) {
  const node = document.createElementNS(NS, tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  if (text !== undefined) node.textContent = text;
  parent.append(node);
  return node;
}

/** One coin for each round. Gives back a function that adds the rounds of the visitor. */
export function strips(coins) {
  const box = $('.strips'), W = 620, L = 12, x = (share) => L + share * (W - 2 * L), boards = {};
  for (const [way, title] of [['peek', 'Genes picked first'], ['honest', 'Genes picked inside the test']]) {
    const values = coins[way], mean = values.reduce((a, b) => a + b) / values.length, H = 104;
    const strip = document.createElement('div');
    strip.className = 'strip';
    strip.innerHTML = `<p><span>${title}</span> <strong>${percent(mean)} on average</strong></p>`;
    const svg = draw(strip, 'svg', { viewBox: `0 -22 ${W} ${H + 48}`, role: 'img', 'aria-label': `${title}: ${percent(mean)} right on average, from ${percent(Math.min(...values))} to ${percent(Math.max(...values))}` });
    for (const share of [0, 0.25, 0.5, 0.75, 1]) {
      draw(svg, 'line', { x1: x(share), x2: x(share), y1: 0, y2: H, stroke: '#33060f', 'stroke-opacity': share === 0.5 ? 0.6 : 0.15 });
      draw(svg, 'text', { x: x(share), y: H + 20, 'text-anchor': share === 0 ? 'start' : share === 1 ? 'end' : 'middle' }, share === 0.5 ? '50%, a coin' : percent(share));
    }
    // Rounds with the same result are a stack of coins
    const same = new Map();
    for (const value of values) same.set(value, (same.get(value) ?? 0) + 1);
    const thick = Math.min(7, (H - 4) / Math.max(...same.values()));
    for (const [value, n] of same) {
      draw(svg, 'rect', { x: x(value) - 6.5, y: H - n * thick, width: 13, height: n * thick, rx: Math.min(2, thick / 2), fill: way === 'peek' ? '#eab41c' : '#a895e0', stroke: '#33060f', 'stroke-width': 1.3 });
      if (thick > 3) for (let i = 1; i < n; i++) draw(svg, 'line', { x1: x(value) - 6.5, x2: x(value) + 6.5, y1: H - i * thick, y2: H - i * thick, stroke: '#33060f', 'stroke-width': 1 });
    }
    boards[way] = { svg, mark: draw(svg, 'g', {}) };
    box.append(strip);
  }
  return (peek, honest) => {
    for (const [way, right] of [['peek', peek], ['honest', honest]]) {
      const { mark } = boards[way], at = x(right / 38);
      mark.textContent = '';
      draw(mark, 'path', { d: `M${at} 0l-6 -9h12z`, fill: '#790f24' });
      draw(mark, 'text', { x: at + (right > 30 ? -10 : 10), y: -1, 'text-anchor': right > 30 ? 'end' : 'start', style: 'font-weight:700' }, 'your coins');
    }
  };
}

export function lines(curves) {
  const plot = $('.plot'), reading = $('.reading'), sizes = $('.sizes'), W = 640, H = 400, L = 46, R = 8, T = 12, B = 42;
  const x = (s) => L + s / 1.5 * (W - L - R), y = (share) => T + (1 - share) / 0.6 * (H - T - B);
  const svg = draw(plot, 'svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', tabindex: 0 });
  for (const share of [0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1]) {
    draw(svg, 'line', { class: 'grid', x1: L, x2: W - R, y1: y(share), y2: y(share) });
    draw(svg, 'text', { x: L - 8, y: y(share) + 5, 'text-anchor': 'end' }, percent(share));
  }
  for (const s of [0, 0.5, 1, 1.5]) draw(svg, 'text', { x: x(s), y: H - 20, 'text-anchor': s === 0 ? 'start' : s === 1.5 ? 'end' : 'middle' }, s ? String(s) : 'not at all');
  draw(svg, 'text', { x: W - R, y: H - 1, 'text-anchor': 'end' }, 'standard deviations');
  const at = draw(svg, 'line', { class: 'at', y1: T, y2: H - B }), dots = draw(svg, 'g', {});
  const paths = { peek: draw(svg, 'path', { class: 'peek' }), honest: draw(svg, 'path', { class: 'honest' }) };
  svg.append(dots);
  let size = '38', chosen = 3;

  function tell() {
    const row = curves[size][chosen];
    at.setAttribute('x1', x(row.strength));
    at.setAttribute('x2', x(row.strength));
    const differ = row.strength ? `If the 40 genes differ by ${row.strength} standard deviation${row.strength === 1 ? '' : 's'}` : 'If no gene differs at all';
    reading.textContent = `${differ}, the early way claims ${percent(row.peek)} and the honest way ${percent(row.honest)}. New patients get the right answer ${percent(row.truth)} of the time${row.strength ? `, and ${row.found.toFixed(0)} of the 30 chosen genes are real` : ''}.`;
  }
  function show() {
    const rows = curves[size];
    for (const key of ['peek', 'honest']) paths[key].setAttribute('d', `M${rows.map((row) => `${x(row.strength).toFixed(1)} ${y(row[key]).toFixed(1)}`).join('L')}`);
    dots.textContent = '';
    for (const row of rows) draw(dots, 'circle', { class: 'real', cx: x(row.strength), cy: y(row.truth), r: 7 });
    svg.setAttribute('aria-label', `${size} patients. ${rows.map((row) => `${row.strength} standard deviations: claims ${percent(row.peek)} and ${percent(row.honest)}, true ${percent(row.truth)}`).join('. ')}`);
    tell();
  }
  const choose = (i) => { chosen = Math.max(0, Math.min(curves[size].length - 1, i)); tell(); };
  const point = (event) => { const box = svg.getBoundingClientRect(); choose(Math.round((((event.clientX - box.left) / box.width * W) - L) / (W - L - R) * 6)); };
  svg.addEventListener('pointermove', point);
  svg.addEventListener('pointerdown', point);
  svg.addEventListener('keydown', (event) => {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (step) { event.preventDefault(); choose(chosen + step); }
  });
  for (const n of Object.keys(curves)) {
    const label = document.createElement('label');
    label.innerHTML = `<input type="radio" name="size" value="${n}"${n === size ? ' checked' : ''}> <span>${n}</span>`;
    label.firstChild.onchange = () => { size = n; show(); };
    sizes.append(label);
  }
  show();
}

export function table(models) {
  for (const [name, row] of Object.entries(models)) {
    const line = document.createElement('tr'), head = document.createElement('th');
    head.scope = 'row';
    head.textContent = name;
    line.append(head);
    for (const key of ['peek', 'honest', 'truth']) {
      const cell = document.createElement('td');
      cell.textContent = percent(row[key]);
      line.append(cell);
    }
    $('tbody').append(line);
  }
}
