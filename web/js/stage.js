// The tubes and the heatmap below them.

const INK = '#33060f', CAP = '#a895e0', PLASMA = [234, 180, 28], BUFFY = [255, 247, 227], CELLS = [121, 15, 36];
const ROWS = 30;

export function shade(z) {
  const t = Math.max(-1, Math.min(1, z / 1.9)), to = t < 0 ? PLASMA : CELLS, k = Math.abs(t) ** 0.9;
  return `rgb(${BUFFY.map((v, i) => Math.round(v + (to[i] - v) * k)).join()})`;
}

export class Stage {
  constructor(canvas, tip) {
    Object.assign(this, { canvas, tip, pen: canvas.getContext('2d'), people: [], t: 1, still: matchMedia('(prefers-reduced-motion: reduce)') });
    new ResizeObserver(() => { this.place(); this.draw(); }).observe(canvas);
    canvas.addEventListener('pointermove', (event) => this.point(event));
    canvas.addEventListener('pointerleave', () => { tip.hidden = true; });
  }

  /** blocks: lists of patients, each with { id, kind, wrong, z: 30 numbers }. gaps: the room before each block, in columns. */
  show({ blocks, gaps, heads }) {
    const before = new Map(this.people.map((p) => [p.id, p]));
    Object.assign(this, { gaps, heads, people: blocks.flatMap((block, b) => block.map((p) => ({ ...p, block: b }))) });
    this.place();
    for (const p of this.people) {
      const old = before.get(p.id);
      p.from = { x: old ? old.at.x : p.at.x, z: old ? old.z : p.z };
    }
    this.t = before.size && !this.still.matches ? 0 : 1;
    const started = performance.now();
    cancelAnimationFrame(this.frame);
    const step = (now) => {
      this.t = Math.min(1, this.still.matches ? 1 : Math.max(0, now - started) / 700);
      this.draw();
      if (this.t < 1) this.frame = requestAnimationFrame(step);
    };
    if (this.t < 1) this.frame = requestAnimationFrame(step); else this.draw();
  }

  place() {
    const { canvas, people } = this, ratio = Math.min(2, devicePixelRatio || 1);
    Object.assign(this, { w: canvas.clientWidth, h: canvas.clientHeight });
    canvas.width = Math.round(this.w * ratio);
    canvas.height = Math.round(this.h * ratio);
    this.pen.setTransform(ratio, 0, 0, ratio, 0, 0);
    if (!people.length) return;
    this.one = this.w / (people.length + this.gaps.reduce((a, b) => a + b, 0));
    let x = 0, block = -1;
    for (const p of people) {
      if (p.block !== block) { block = p.block; x += this.gaps[block] * this.one; }
      p.at = { x };
      p.from ??= { x, z: p.z };
      x += this.one;
    }
  }

  draw() {
    const { pen, w, h, one, people, heads } = this;
    if (!people.length || !w) return;
    const ease = 1 - (1 - this.t) ** 3, small = w < 700, head = 26, glass = small ? 64 : 112, top = head + glass + (small ? 10 : 16), row = (h - top) / ROWS;
    pen.clearRect(0, 0, w, h);
    for (const p of people) {
      const x = p.from.x + (p.at.x - p.from.x) * ease;
      for (let r = 0; r < ROWS; r++) {
        pen.fillStyle = shade(p.from.z[r] + (p.z[r] - p.from.z[r]) * ease);
        pen.fillRect(x, top + r * row, one + 0.6, row + 0.6);
      }
      this.tube(x + one / 2, head + (small ? 12 : 18), Math.min(26, one * 0.74), glass - (small ? 14 : 22), p);
    }
    // The word above each block, as wide as the block
    pen.fillStyle = INK;
    pen.textBaseline = 'alphabetic';
    heads.forEach((text, b) => {
      const mine = people.filter((p) => p.block === b);
      if (!text || !mine.length) return;
      const word = small ? text[1] : text[0];
      pen.font = `700 ${small ? 14 : 17}px Sofia, sans-serif`;
      pen.textAlign = 'left';
      pen.fillText(word, Math.min(mine[0].at.x, w - pen.measureText(word).width), 15);
    });
  }

  tube(x, y, wide, tall, { kind, wrong }) {
    const { pen } = this, left = x - wide / 2, round = wide / 2, big = wide > 15;
    pen.save();
    pen.beginPath();
    pen.moveTo(left, y);
    pen.lineTo(left, y + tall - round);
    pen.arc(x, y + tall - round, round, Math.PI, 0, true);
    pen.lineTo(left + wide, y);
    pen.closePath();
    pen.fillStyle = '#ffe9a3';
    pen.fill();
    pen.clip();
    pen.fillStyle = '#fffaf0';
    pen.fillRect(left, y + tall * 0.56, wide, tall);
    pen.fillStyle = `rgb(${CELLS.join()})`;
    pen.fillRect(left, y + tall * 0.6, wide, tall);
    pen.restore();
    pen.strokeStyle = INK;
    pen.lineWidth = big ? 2 : 1;
    pen.stroke();
    pen.fillStyle = CAP;
    pen.beginPath();
    pen.roundRect(left - wide * 0.1, y - (big ? 10 : 6), wide * 1.2, big ? 15 : 8, 2);
    pen.fill();
    pen.stroke();
    if (big) { // the sticker
      pen.fillStyle = '#fff';
      pen.fillRect(left + 2, y + tall * 0.2, wide - 4, 17);
      pen.fillStyle = INK;
      pen.font = '800 15px Sofia, sans-serif';
      pen.textAlign = 'center';
      pen.fillText(kind ? 'M' : 'L', x, y + tall * 0.2 + 13.5);
    }
    if (wrong && this.t === 1) { // a cross over the glass
      const a = big ? wide * 0.62 : wide * 0.6, cy = y + tall * (big ? 0.78 : 0.5);
      for (const [colour, line] of [[INK, big ? 8 : 4.5], ['#fff', big ? 4 : 2.2]]) {
        pen.strokeStyle = colour;
        pen.lineWidth = line;
        pen.lineCap = 'round';
        pen.beginPath();
        pen.moveTo(x - a, cy - a); pen.lineTo(x + a, cy + a);
        pen.moveTo(x + a, cy - a); pen.lineTo(x - a, cy + a);
        pen.stroke();
      }
    }
  }

  point(event) {
    const box = this.canvas.getBoundingClientRect(), x = event.clientX - box.left;
    const p = this.people.find((one) => x >= one.at.x && x < one.at.x + this.one);
    this.tip.hidden = !p;
    if (!p) return;
    this.tip.textContent = p.says;
    const wide = this.tip.offsetWidth;
    this.tip.style.transform = `translate(${Math.max(0, Math.min(box.width - wide, x - wide / 2))}px, ${event.clientY - box.top + 18}px)`;
  }
}
