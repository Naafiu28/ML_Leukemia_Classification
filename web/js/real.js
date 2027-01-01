// The three files of 1999, read on this device.
import { golub } from './engine.js';

const $ = (selector) => document.querySelector(selector);
const NS = 'http://www.w3.org/2000/svg';
const make = (tag, text, root = document) => Object.assign(root.createElement(tag), { textContent: text });

function picture(people) {
  // One dot for each new patient: to the left all votes are for ALL, to the right all are for AML
  const W = 620, H = 190, svg = document.createElementNS(NS, 'svg'), x = (m) => 20 + (m + 1) / 2 * (W - 40), stacks = new Map();
  const draw = (tag, attributes, text) => {
    const node = document.createElementNS(NS, tag);
    for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
    if (text) node.textContent = text;
    svg.append(node);
    return node;
  };
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', 'Every new patient by how the votes fell');
  draw('rect', { x: x(-0.3), y: 0, width: x(0.3) - x(-0.3), height: H - 40, fill: '#33060f', 'fill-opacity': 0.08 });
  draw('line', { x1: x(0), x2: x(0), y1: 0, y2: H - 40, stroke: '#33060f' });
  draw('text', { x: 20, y: H - 20 }, 'all votes for ALL');
  draw('text', { x: x(0), y: H - 20, 'text-anchor': 'middle' }, 'not sure');
  draw('text', { x: W - 20, y: H - 20, 'text-anchor': 'end' }, 'all votes for AML');
  for (const p of [...people].sort((a, b) => a.margin - b.margin)) {
    const at = Math.round(x(p.margin) / 15), up = stacks.get(at) ?? 0, wrong = Number(p.margin > 0) !== p.is;
    stacks.set(at, up + 1);
    const dot = draw('circle', { cx: at * 15, cy: H - 50 - up * 16, r: 7, fill: p.is ? '#790f24' : '#eab41c', stroke: '#33060f', 'stroke-width': wrong ? 4 : 1.5 });
    dot.append(Object.assign(document.createElementNS(NS, 'title'), { textContent: `Patient ${p.patient} has ${p.is ? 'AML' : 'ALL'}${wrong ? ', and the model was wrong' : ''}` }));
  }
  return svg;
}

const FILES = { train: 'data_set_ALL_AML_train.csv', test: 'data_set_ALL_AML_independent.csv', labels: 'actual.csv' };

/** Which of the three is this? The names don't matter, only what is in them. */
function sort(texts) {
  const found = {};
  for (const [name, text] of texts) {
    const head = text.slice(0, text.indexOf('\n')), people = (head.match(/(^|,)"?\d+"?(?=,|\r|$)/g) ?? []).map((one) => Number(one.replace(/\D/g, '')));
    if (people.includes(1)) found.train = text;
    else if (people.length) found.test = text;
    else if (/patient/i.test(head) && /cancer/i.test(head)) found.labels = text;
    else throw new Error(`${name} isn’t one of the three files.`);
  }
  const missing = Object.keys(FILES).filter((key) => !found[key]).map((key) => FILES[key]);
  if (missing.length) throw new Error(`Still missing: ${missing.join(' and ')}. Pick all three at once.`);
  return found;
}

function show(found, whose) {
  const met = $('.met'), fresh = found.new_patients, cv = found.cross_validation, list = document.createElement('ol');
  for (const gene of found.chosen.slice(0, 5)) list.append(make('li', `${gene.name} (${gene.number}), higher in ${gene.speaks_for}`));
  const head = make('p', whose);
  head.className = 'whose';
  met.textContent = '';
  met.append(head, make('strong', `${fresh.right} of ${fresh.patients} new patients right`),
    make('p', `It was sure about ${fresh.sure} of them, and right about ${fresh.sure_and_right} of those. Among the first ${found.patients}, hidden a fifth at a time, it got ${cv.genes_picked_inside} right with the genes picked inside the test, and ${cv.genes_picked_first} with the genes picked first.`),
    picture(found.people), make('p', 'Yellow patients have ALL, red ones AML. A thick edge means the model was wrong.'), make('h3', 'The genes with the most weight'), list);
  met.hidden = false;
}

export function realPatients() {
  const note = $('.note');
  let own = false;
  // An example, until there are real files
  new IntersectionObserver(async ([entry], watcher) => {
    if (!entry.isIntersecting) return;
    watcher.disconnect();
    const texts = Object.fromEntries(await Promise.all(Object.entries(FILES).map(async ([key, name]) => [key, await (await fetch(`example/${name}`)).text()])));
    if (!own) show(golub(texts), 'An example with made-up patients and 150 made-up genes');
  }, { rootMargin: '600px' }).observe($('#real'));

  $('.pick input').onchange = async (event) => {
    const files = [...event.target.files];
    event.target.value = '';
    if (!files.length) return;
    own = true;
    note.textContent = 'Reading…';
    try {
      const texts = sort(await Promise.all(files.map(async (file) => [file.name, await file.text()])));
      await new Promise((done) => { setTimeout(done, 30); });
      const found = golub(texts);
      show(found, 'Your files');
      note.textContent = `Read ${found.genes.toLocaleString('en')} genes. ${found.genes_kept.toLocaleString('en')} of them vary enough to be useful.`;
    } catch (problem) {
      $('.met').hidden = true;
      note.textContent = problem.message;
    }
  };
}
