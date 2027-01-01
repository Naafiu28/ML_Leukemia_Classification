import { coinFlips, crossValidate, folds, learn, margin } from './engine.js';
import { Stage } from './stage.js';
import { lines, strips, table } from './charts.js';
import { realPatients } from './real.js';

const $ = (selector) => document.querySelector(selector);
const stage = new Stage($('canvas'), $('.tip')), story = $('.story'), rate = $('.rate'), turns = $('.turns'), heard = $('.unseen');
const KIND = ['ALL', 'AML'], ALL = Array.from({ length: 38 }, (_, i) => i);
const state = { seed: 1, way: 'peek', group: 0 };
let study, shown = 100, mine = () => {};

function flip(seed) {
  const people = coinFlips(seed);
  study = { people, peek: crossValidate(people, { peek: true }), honest: crossValidate(people), group: folds(people.y), first: learn(people, ALL) };
  state.seed = seed;
}

// How far a value is from the middle of its gene, among the patients that the genes were picked from
function rows(genes, from) {
  const { x, genes: n } = study.people;
  const order = genes.slice(0, 15).concat(genes.slice(15).reverse());
  return order.map((g) => {
    const values = from.map((i) => x[i * n + g]), mean = values.reduce((a, b) => a + b) / values.length;
    const size = Math.sqrt(values.reduce((a, v) => a + (v - mean) ** 2, 0) / (values.length - 1));
    return (i) => (x[i * n + g] - mean) / size;
  });
}

function show() {
  const { people: { y }, group, peek, honest, first } = study, way = state.way, result = way === 'peek' ? peek : honest;
  const hidden = way === 'honest' ? ALL.filter((i) => group[i] === state.group) : [], known = ALL.filter((i) => !hidden.includes(i));
  const model = way === 'peek' ? first : honest.models[state.group], z = rows(model.genes, known);
  const lean = ALL.map((i) => margin(model, study.people, i)); // the clearest cases stand at the outer ends
  const person = (i) => {
    const wrong = result.guess[i] !== y[i];
    return { id: i, kind: y[i], wrong, z: z.map((gene) => gene(i)), says: `Patient ${i + 1}. The coin says ${KIND[y[i]]}, the model says ${KIND[result.guess[i]]}${hidden.includes(i) ? ' without having seen this patient' : ''}.` };
  };
  const block = (list, kind) => list.filter((i) => y[i] === kind).sort((a, b) => lean[a] - lean[b]).map(person);
  if (way === 'peek') stage.show({ blocks: [block(known, 0), block(known, 1)], gaps: [0, 0.7], heads: [['ALL, for heads', 'ALL, heads'], ['AML, for tails', 'AML, tails']] });
  else stage.show({ blocks: [block(known, 0), block(known, 1), block(hidden, 0).concat(block(hidden, 1))], gaps: [0, 0.7, 2], heads: [['ALL', 'ALL'], ['AML', 'AML'], [`Hidden group ${state.group + 1}`, 'Hidden']] });

  const right = result.right, share = Math.round(right / 38 * 100);
  story.textContent = way === 'peek'
    ? `These patients don’t exist. Their 7,129 genes are random numbers, and a coin decided who has which leukemia. The model still gets ${right} of 38 right when a fifth of them is hidden at a time.`
    : `Same patients, same coins, same model. But now the genes are picked without the ${hidden.length} patients on the right, and the pattern is gone in them. Each group takes its turn, and the model gets ${right} of 38 right. Coins should give about 19.`;
  turns.hidden = way === 'peek';
  for (const [i, button] of turns.querySelectorAll('button').entries()) button.setAttribute('aria-pressed', i === state.group);
  $('canvas').setAttribute('aria-label', `${way === 'peek' ? 'The 30 chosen genes split the 38 patients into two clear blocks' : 'The 30 chosen genes split the patients they were picked from into two clear blocks, and show no pattern in the hidden ones'}. ${38 - right} of 38 predictions are wrong.`);
  heard.textContent = `${right} of 38 right, ${share}%`;
  count(share);
  mine(peek.right, honest.right, way);
}

function count(to) {
  const from = shown, started = performance.now(), quick = matchMedia('(prefers-reduced-motion: reduce)').matches;
  shown = to;
  (function step(now) {
    const t = quick ? 1 : Math.min(1, Math.max(0, now - started) / 600);
    rate.textContent = `${Math.round(from + (to - from) * (1 - (1 - t) ** 3))}%`;
    if (t < 1 && shown === to) requestAnimationFrame(step);
  })(started);
}

const label = document.createElement('span');
label.textContent = 'Hidden group';
turns.append(label);
for (let i = 0; i < 5; i++) {
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = i + 1;
  button.onclick = () => { state.group = i; show(); };
  turns.append(button);
}
for (const input of document.querySelectorAll('[name="way"]')) input.onchange = () => { state.way = input.value; show(); };
$('#flip').onclick = () => { flip(1 + Math.floor(Math.random() * 1e9)); show(); };
$('[name="way"]').checked = true;

flip(40); // an ordinary round: see the 200 others further down
show();
document.fonts?.ready.then(() => stage.draw());

fetch('results.json').then((answer) => answer.json()).then((results) => {
  mine = strips(results.coins);
  mine(study.peek.right, study.honest.right, state.way);
  lines(results.curves);
  table(results.classifiers.planted);
  document.documentElement.dataset.ready = '';
});
realPatients();
