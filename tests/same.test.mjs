// The page and the Python code do the same arithmetic: node --test tests/*.test.mjs
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';
import { coinFlips, crossValidate, golub, learn, normal, uniform } from '../web/js/engine.js';

const root = fileURLToPath(new URL('..', import.meta.url)), python = process.env.PYTHON ?? 'python3';
const ask = (code) => JSON.parse(execFileSync(python, ['-c', `import json, sys\nsys.path.insert(0, ".")\n${code}`], { cwd: root, encoding: 'utf8', maxBuffer: 1e8 }));
const close = (a, b, what) => { assert.equal(a.length, b.length); a.forEach((v, i) => assert.ok(Math.abs(v - b[i]) < 1e-9, `${what} ${i}: ${v} and ${b[i]}`)); };

test('random numbers', () => {
  const other = ask('from leukemia.chance import *\nprint(json.dumps([uniform(7, 500).tolist(), normal(4000000001, 501).tolist()]))');
  close(Array.from(uniform(7, 500)), other[0], 'uniform');
  close(Array.from(normal(4000000001, 501)), other[1], 'normal');
});

test('thirty rounds of coin flips', () => {
  const other = ask(`from leukemia.patients import coin_flips
from leukemia.vote import cross_validate, learn
out = []
for seed in range(1, 31):
    p = coin_flips(seed)
    model = learn(p.x, p.y)
    out.append([p.y.tolist(), cross_validate(p.x, p.y, peek=True).tolist(), cross_validate(p.x, p.y).tolist(), model.genes.tolist(), model.weight.tolist()])
print(json.dumps(out))`);
  other.forEach(([y, peek, honest, genes, weight], i) => {
    const people = coinFlips(i + 1), model = learn(people, people.y.map((_, p) => p));
    assert.deepEqual(people.y, y);
    assert.deepEqual(model.genes, genes);
    close(model.weight, weight, 'weight');
    assert.deepEqual(crossValidate(people, { peek: true }).guess, peek);
    assert.deepEqual(crossValidate(people).guess, honest);
  });
});

test('files in the form of 1999', () => {
  const folder = mkdtempSync(join(tmpdir(), 'golub-'));
  try {
    const other = ask(`from pathlib import Path
from tests.made_up_files import write
from leukemia.golub import study
folder = Path(${JSON.stringify(folder)})
write(folder)
print(json.dumps(study(folder)))`);
    const read = (name) => readFileSync(join(folder, name), 'utf8');
    const here = golub({ train: read('data_set_ALL_AML_train.csv'), test: read('data_set_ALL_AML_independent.csv'), labels: read('actual.csv') });
    for (const key of ['patients', 'genes', 'genes_kept', 'cross_validation', 'new_patients']) assert.deepEqual(here[key], other[key], key);
    assert.deepEqual(here.people.map(({ patient, is }) => [patient, is]), other.people.map(({ patient, is }) => [patient, is]));
    here.people.forEach(({ margin }, i) => assert.ok(Math.abs(margin - other.people[i].margin) < 1e-4));
    assert.deepEqual(here.chosen.map(({ number, name, speaks_for: kind }) => [number, name, kind]), other.chosen.map(({ number, name, speaks_for: kind }) => [number, name, kind]));
  } finally {
    rmSync(folder, { recursive: true });
  }
});
