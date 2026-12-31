#!/usr/bin/env python3
"""Build the cross-tool comparison tables.

Every tool reports something different -- containment, local alignments, mash identity,
metagraph labels -- so this reduces each to two comparable things: the number
the tool itself produced, and the yes/no verdict its `do_query` rule wrote to
RESULT. Tools that were not run are reported as such rather than quietly left
out.

The top-level Snakefile runs this after every successful run. It reads the
same config files snakemake did, merged the same way (later files win, and
dictionaries merge key by key), and the output layout the tool Snakefiles
share:

    <outdir>/<tool>/results.<sample>.<query>/   results.csv or .tsv, RESULT
    <outdir>/<tool>/logs/sample.<sample>/       prepare_sample benchmark
    <outdir>/<tool>/logs/query.<query>/         prepare_query benchmark
    <outdir>/<tool>/logs/<sample>.<query>/      execute_query, do_query

To rebuild the tables by hand, from the repo root:

    hab-analysis/make-comparison-tables.py defaults.yml hab-analysis/hab-config.yml
"""
import argparse
import csv
import gzip
import os

import yaml

p = argparse.ArgumentParser()
p.add_argument('configs', nargs='+',
               help='config files, in the order snakemake loaded them')
p.add_argument('--tables', help='where to write the tables '
               "(default: the config's `tables`, else <outdir>/tables)")
args = p.parse_args()


def merge(base, new):
    """snakemake's rule: dictionaries merge key by key, anything else is
    replaced."""
    for k, v in new.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            merge(base[k], v)
        else:
            base[k] = v
    return base


config = {}
for path in args.configs:
    merge(config, yaml.safe_load(open(path)) or {})

OUTDIR = config.get('outdir', 'outputs')
T = args.tables or config.get('tables') or f'{OUTDIR}/tables'
SAMPLES = list(config['samples'])
QUERIES = config['queries']
TOOLS = list(config['tools'])
CONTROLS = config.get('controls', {})

# blast local alignments at or above this bitscore count as strong; the same threshold
# tblastx/Snakefile uses for its verdict
THRESHOLD = 50.0


def fasta_length(path):
    opener = gzip.open if path.endswith('.gz') else open
    with opener(path, 'rt') as fp:
        return sum(len(line.strip()) for line in fp if not line.startswith('>'))


QUERY_LENGTH = {q: fasta_length(f) for q, f in QUERIES.items()}


def md_table(rows, cols, headers):
    out = ['| ' + ' | '.join(headers) + ' |',
           '| ' + ' | '.join('---' for _ in headers) + ' |']
    for r in rows:
        out.append('| ' + ' | '.join(str(r.get(c, '')) for c in cols) + ' |')
    return '\n'.join(out)


def rows_of(path, delimiter=','):
    if not os.path.exists(path):
        return []
    with open(path) as fp:
        return [r for r in csv.reader(fp, delimiter=delimiter) if r]


# --- each tool's number, in its own terms ----------------------------------
def sourmash_value(d, q):
    hits = list(csv.DictReader(open(f'{d}/results.csv')))
    c = float(hits[0]['similarity']) if hits else 0.0
    return f'{c * 100:.2f}% of query k-mers'


def mash_value(d, q):
    lines = rows_of(f'{d}/results.csv', '\t')
    if not lines:
        return 'no hit'
    f = lines[0]
    return f'{float(f[0]) * 100:.2f}% identity, {f[1]} hashes, p={f[3]}'


def metagraph_value(d, q):
    lines = rows_of(f'{d}/results.csv', '\t')
    # a matched label is the sample's path; metagraph 0.5 adds the number of
    # query k-mers found in it ('<path/to/sample.fa>:35798') and 0.2 does not.
    # No match means no third field at all.
    label = lines[0][2].strip() if lines and len(lines[0]) > 2 else ''
    if not label:
        return 'none'
    path, sep, n = label.rpartition(':')
    if not (sep and n.isdigit()):
        path, n = label, ''
    name = os.path.basename(path.strip('<>'))
    return f'{name}, {int(n):,} k-mer matches' if n else f'{name} matched'


def cmash_value(d, q):
    # one row per database entry: name, intersection (shared hashes),
    # containment index, jaccard index; no row means below cmash's threshold
    body = rows_of(f'{d}/results.csv')[1:]
    if not body:
        return 'no hit'
    shared, containment = float(body[0][1]), float(body[0][2])
    return f'{containment:.2%} of query hashes, {shared:.0f} shared'


def blast_value(d, q):
    hsps = rows_of(f'{d}/results.tsv', '\t')
    if not hsps:
        return '0 of 0; 0.0% of query'
    strong = [r for r in hsps if float(r[11]) >= THRESHOLD]
    covered = set()
    for r in strong:
        lo, hi = sorted((int(r[6]), int(r[7])))
        covered.update(range(lo, hi + 1))
    pct = 100.0 * len(covered) / QUERY_LENGTH[q]
    return f'{len(strong):,} of {len(hsps):,}; {pct:.1f}% of query covered'


# tool directory -> (how its number is labelled, how to read it, its output)
READ = {
    'sourmash-protein': ('containment', sourmash_value, 'results.csv'),
    'sourmash': ('containment', sourmash_value, 'results.csv'),
    'mash': ('screen identity', mash_value, 'results.csv'),
    'cmash': ('containment index', cmash_value, 'results.csv'),
    'metagraph': ('labels matched', metagraph_value, 'results.csv'),
    'blastn': (f'local alignments (bitscore >= {THRESHOLD:g})', blast_value, 'results.tsv'),
    'tblastx': (f'local alignments (bitscore >= {THRESHOLD:g})', blast_value,
                'results.tsv'),
}
SAID = {'1': 'found', '0': 'not found'}

rows = []
for tool in TOOLS:
    measure, value_of, resfile = READ[tool]
    for sample in SAMPLES:
        for q in QUERIES:
            d = f'{OUTDIR}/{tool}/results.{sample}.{q}'
            ctl = CONTROLS.get(q, {})
            if os.path.exists(f'{d}/RESULT'):
                value = value_of(d, q)
                verdict = SAID.get(open(f'{d}/RESULT').read().strip(), '?')
            else:
                value, verdict = 'not run', 'not run'
            correct = ''
            if 'expect' in ctl and verdict in SAID.values():
                correct = 'yes' if verdict == ctl['expect'] else 'NO'
            rows.append(dict(tool=tool, measure=measure, sample=sample,
                             query=q, role=ctl.get('role', ''), value=value,
                             verdict=verdict, correct=correct))

# ---------------------------------------------------------------------------
# results table
# ---------------------------------------------------------------------------
os.makedirs(T, exist_ok=True)
with open(f'{T}/comparison-results.csv', 'w', newline='') as fp:
    w = csv.DictWriter(fp, fieldnames=['tool', 'measure', 'sample', 'query',
                                       'role', 'value', 'verdict', 'correct'])
    w.writeheader()
    w.writerows(rows)

lines = ['# bothie -- every tool, one table', '',
         f"Every tool against every query, for sample(s) {', '.join(SAMPLES)}. "
         "`What the tool reported` is each tool's own measure; `RESULT` is the "
         'verdict its `do_query` rule wrote, and `right?` compares that '
         'verdict to what the control should produce.', '']

for q in QUERIES:
    ctl = CONTROLS.get(q, {})
    head = f"## {q}" + (f" — {ctl['role']}" if 'role' in ctl else '')
    lines += [head, '']
    if 'about' in ctl:
        lines += [ctl['about'].strip(), '']
    disp = [dict(tool=f"`{r['tool']}`", sample=r['sample'],
                 measure=r['measure'], value=r['value'], verdict=r['verdict'],
                 correct=r['correct'] or '—')
            for r in rows if r['query'] == q]
    lines += [md_table(disp, ['tool', 'sample', 'measure', 'value', 'verdict',
                              'correct'],
                       ['Tool', 'Sample', 'Measure', 'What the tool reported',
                        'RESULT', 'right?']), '']

bad = [r for r in rows if r['correct'] == 'NO']
lines += ['## Verdicts that are wrong', '']
if bad:
    disp = [dict(tool=f"`{r['tool']}`", sample=r['sample'], query=r['query'],
                 role=r['role'], value=r['value'], verdict=r['verdict'],
                 expected=CONTROLS[r['query']]['expect']) for r in bad]
    lines += [md_table(disp, ['tool', 'sample', 'query', 'role', 'value',
                              'verdict', 'expected'],
                       ['Tool', 'Sample', 'Query', 'Role',
                        'What the tool reported', 'RESULT said',
                        'should be']), '',
              'In each case the measurement itself is fine and the decision '
              'rule is what fails. Read the measurement column, not `RESULT`.',
              '']
else:
    lines += ['None.', '']

open(f'{T}/comparison-results.md', 'w').write('\n'.join(lines))


# ---------------------------------------------------------------------------
# benchmarks, from snakemake's own benchmark files: one per sample, one per
# query and one per sample-query pair, so no stage overwrites another.
# ---------------------------------------------------------------------------
def measure(path, column):
    """One column of a benchmark file: `s` for wall-clock seconds, `max_rss`
    for peak resident memory in MB. None if the file or value is missing, or
    if memory reads 0 (psutil cannot measure it on macOS)."""
    if not os.path.exists(path):
        return None
    with open(path) as fp:
        rows = list(csv.DictReader(fp, delimiter='\t'))
    try:
        v = float(rows[0][column])
    except (IndexError, KeyError, TypeError, ValueError):
        return None
    return None if column == 'max_rss' and v == 0 else v


def span(values, fmt='.2f'):
    vals = [v for v in values if v is not None]
    if not vals:
        return None
    lo, hi = format(min(vals), fmt), format(max(vals), fmt)
    return lo if lo == hi else f'{lo}–{hi}'


bench = []
for tool in TOOLS:
    logs = f'{OUTDIR}/{tool}/logs'
    for sample in SAMPLES:
        pairs = [f'{logs}/{sample}.{q}' for q in QUERIES]
        stages = [
            ('database prep', [f'{logs}/sample.{sample}/prepare_sample.benchmark']),
            ('query prep', [f'{logs}/query.{q}/prepare_query.benchmark'
                            for q in QUERIES]),
            ('search', [f'{d}/execute_query.benchmark' for d in pairs]),
            ('verdict', [f'{d}/do_query.benchmark' for d in pairs]),
        ]
        found = False
        for label, paths in stages:
            s = span(measure(path, 's') for path in paths)
            if s is not None:
                found = True
                mb = span((measure(path, 'max_rss') for path in paths), '.0f')
                bench.append(dict(tool=tool, sample=sample, step=label,
                                  seconds=s, max_rss_mb=mb or '—'))
        if not found:
            bench.append(dict(tool=tool, sample=sample, step='not run',
                              seconds='—', max_rss_mb='—'))

with open(f'{T}/comparison-benchmarks.csv', 'w', newline='') as fp:
    w = csv.DictWriter(fp, fieldnames=['tool', 'sample', 'step', 'seconds', 'max_rss_mb'])
    w.writeheader()
    w.writerows(bench)

blines = ['# bothie -- every tool, timings and peak memory', '',
          '`database prep` is the one-time cost of indexing or sketching a '
          'sample, amortised over every later query; `search` is one query '
          'against it, given as a range over the queries where they differ. '
          'All come from snakemake `benchmark:` files; they are comparable '
          'only when the run used one core (the default profile does).', '',
          md_table(bench, ['tool', 'sample', 'step', 'seconds', 'max_rss_mb'],
                   ['Tool', 'Sample', 'Step', 'Seconds', 'Peak RSS (MB)']), '',
          'Peak RSS is the `max_rss` column of the same files. It shows — '
          'where snakemake recorded 0, as it does on macOS, where psutil '
          'cannot read the resident set size of a child process.', '']
open(f'{T}/comparison-benchmarks.md', 'w').write('\n'.join(blines))

print(f'wrote {T}/comparison-results.csv  ({len(rows)} rows)')
print(f'wrote {T}/comparison-results.md')
print(f'wrote {T}/comparison-benchmarks.csv ({len(bench)} rows)')
print(f'wrote {T}/comparison-benchmarks.md')
