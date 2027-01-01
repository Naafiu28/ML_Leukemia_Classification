// The same arithmetic as leukemia/chance.py, vote.py, patients.py and golub.py. tests/same.test.mjs compares them.

export const GENES = 7129, PATIENTS = 38;

// Random numbers --------------------------------------------------------------------

export function uniform(seed, n) {
  const out = new Float64Array(n);
  for (let i = 0, a = seed | 0; i < n; i++) {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), a | 1);
    t = (t + Math.imul(t ^ (t >>> 7), t | 61)) ^ t;
    out[i] = ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  return out;
}

export function normal(seed, n) {
  const pairs = (n + 1) >> 1, u = uniform(seed, 2 * pairs), out = new Float64Array(2 * pairs);
  for (let i = 0; i < 2 * pairs; i += 2) {
    const size = Math.sqrt(-2 * Math.log(1 - u[i])), turn = 2 * Math.PI * u[i + 1];
    out[i] = size * Math.cos(turn);
    out[i + 1] = size * Math.sin(turn);
  }
  return out.subarray(0, n);
}

/** Nothing to find: every gene is noise, and every diagnosis is a coin flip. 0 is ALL, 1 is AML. */
export function coinFlips(seed, n = PATIENTS, genes = GENES) {
  return { x: normal(seed, n * genes), y: Array.from(uniform(seed ^ 0xC01, n), (u) => Number(u < 0.5)), genes };
}

// Golub's weighted vote -------------------------------------------------------------

/** For every gene: how well it separates the two kinds among these patients, and the middle between them. */
function separation({ x, y, genes }, rows) {
  const sum = [new Float64Array(genes), new Float64Array(genes)], square = [new Float64Array(genes), new Float64Array(genes)], count = [0, 0];
  for (const i of rows) {
    const s = sum[y[i]], q = square[y[i]], from = i * genes;
    count[y[i]]++;
    for (let g = 0; g < genes; g++) s[g] += x[from + g];
    for (let g = 0; g < genes; g++) q[g] += x[from + g] ** 2;
  }
  const strength = new Float64Array(genes), middle = new Float64Array(genes);
  for (let g = 0; g < genes; g++) {
    const m0 = sum[0][g] / count[0], m1 = sum[1][g] / count[1];
    const s0 = Math.sqrt(Math.max(0, square[0][g] - count[0] * m0 * m0) / (count[0] - 1)), s1 = Math.sqrt(Math.max(0, square[1][g] - count[1] * m1 * m1) / (count[1] - 1));
    strength[g] = (m1 - m0) / (s0 + s1 + 1e-12);
    middle[g] = (m0 + m1) / 2;
  }
  return { strength, middle };
}

export function learn(people, rows, k = 30, chosen = null) {
  const { strength, middle } = separation(people, rows);
  let genes = chosen;
  if (!genes) {
    const order = Array.from(strength, (_, g) => g).sort((a, b) => strength[a] - strength[b] || a - b), half = Math.floor(k / 2);
    genes = [...order.slice(0, half), ...order.reverse().slice(0, k - half)];
  }
  return { genes, weight: genes.map((g) => strength[g]), middle: genes.map((g) => middle[g]) };
}

/** -1: all votes for ALL. 1: all votes for AML. */
export function margin({ genes, weight, middle }, people, row) {
  let all = 0, size = 0;
  genes.forEach((g, k) => {
    const vote = weight[k] * (people.x[row * people.genes + g] - middle[k]);
    all += vote;
    size += Math.abs(vote);
  });
  return all / Math.max(size, 1e-12);
}

export function folds(y, n = 5) {
  const group = new Array(y.length);
  let at = 0;
  for (const kind of [0, 1]) y.forEach((one, i) => { if (one === kind) group[i] = at++ % n; });
  return group;
}

/** Hides one group at a time and predicts it from the others. peek: the genes are picked once, from everybody. */
export function crossValidate(people, { k = 30, n = 5, peek = false } = {}) {
  const { y } = people, group = folds(y, n), all = y.map((_, i) => i), guess = new Array(y.length), models = [];
  const genes = peek ? learn(people, all, k).genes : null;
  for (let part = 0; part < n; part++) {
    const model = learn(people, all.filter((i) => group[i] !== part), k, genes);
    for (const i of all) if (group[i] === part) guess[i] = Number(margin(model, people, i) > 0);
    models.push(model);
  }
  return { guess, group, models, right: guess.filter((one, i) => one === y[i]).length };
}

// The real files of 1999 --------------------------------------------------------------

export function parseCsv(text) {
  const rows = [];
  let row = [], cell = '', quoted = false;
  text = text.replace(/^\ufeff/, '');
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') { cell += '"'; i++; } else if (c === '"') quoted = false; else cell += c;
    } else if (c === '"' && cell === '') quoted = true;
    else if (c === ',') { row.push(cell); cell = ''; } else if (c === '\n') { row.push(cell.replace(/\r$/, '')); rows.push(row); row = []; cell = ''; } else cell += c;
  }
  if (cell !== '' || row.length) { row.push(cell); rows.push(row); }
  return rows;
}

function readChip(text, file) {
  const [names, ...all] = parseCsv(text), columns = names.flatMap((name, i) => (/^\d+$/.test(name.trim()) ? [i] : []));
  const number = names.indexOf('Gene Accession Number'), name = names.includes('Gene Description') ? names.indexOf('Gene Description') : number;
  if (!columns.length || number < 0) throw new Error(`${file} doesn’t look like the file from 1999: it needs the column “Gene Accession Number” and one numbered column for each patient.`);
  const rows = all.filter((row) => row.length > Math.max(...columns));
  return { patients: columns.map((i) => names[i].trim()), numbers: rows.map((row) => row[number].trim()), names: rows.map((row) => row[name].trim()),
    values: columns.map((i) => Float64Array.from(rows, (row) => Number(row[i]))) };
}

const cap = (v) => Math.min(16000, Math.max(100, v));

export function golub({ train, test, labels }, { k = 50, sure = 0.3 } = {}) {
  const [head, ...lines] = parseCsv(labels), who = head.indexOf('patient'), what = head.indexOf('cancer');
  if (who < 0 || what < 0) throw new Error('The file with the diagnoses needs the columns “patient” and “cancer”.');
  const kind = new Map(lines.filter((row) => row.length > 1).map((row) => [row[who].trim(), Number(row[what].trim().toUpperCase() === 'AML')]));
  const known = readChip(train, 'The training file'), fresh = readChip(test, 'The independent file');
  if (known.numbers.join() !== fresh.numbers.join()) throw new Error('The two files don’t have the same genes in the same order.');
  const unknown = [...known.patients, ...fresh.patients].find((p) => !kind.has(p));
  if (unknown) throw new Error(`There is no diagnosis for patient ${unknown}.`);
  // Genes that hardly vary are left out. Only the first group decides which.
  const kept = known.numbers.flatMap((_, g) => {
    const row = known.values.map((v) => cap(v[g])), low = Math.min(...row), high = Math.max(...row);
    return high / low > 5 && high - low > 500 ? [g] : [];
  });
  const people = (chip) => ({ y: chip.patients.map((p) => kind.get(p)), genes: kept.length, x: Float64Array.from(chip.values.flatMap((v) => kept.map((g) => Math.log10(cap(v[g]))))) });
  const old = people(known), strangers = people(fresh), model = learn(old, old.y.map((_, i) => i), k);
  const list = fresh.patients.map((patient, i) => ({ patient, is: strangers.y[i], margin: margin(model, strangers, i) }));
  const right = list.filter((p) => Number(p.margin > 0) === p.is), certain = list.filter((p) => Math.abs(p.margin) >= sure);
  return {
    patients: old.y.length, genes: known.numbers.length, genes_kept: kept.length,
    cross_validation: { genes_picked_first: crossValidate(old, { k, peek: true }).right, genes_picked_inside: crossValidate(old, { k }).right },
    new_patients: { patients: list.length, right: right.length, sure: certain.length, sure_and_right: certain.filter((p) => right.includes(p)).length },
    people: list,
    chosen: model.genes.map((g, i) => ({ number: known.numbers[kept[g]], name: known.names[kept[g]], speaks_for: model.weight[i] > 0 ? 'AML' : 'ALL', weight: model.weight[i] }))
      .sort((a, b) => Math.abs(b.weight) - Math.abs(a.weight)),
  };
}
