#!/usr/bin/env python3
"""Build the cross-tool comparison tables.

Every tool reports something different -- containment, HSPs, mash identity,
metagraph labels -- so this reduces each to two comparable things: the number
the tool itself produced, and the yes/no verdict its `do_query` rule wrote to
RESULT. Tools that were not run, or that failed, are reported as such rather
than quietly left out.

Every tool is driven by run-many-csv against the same merged-reads FASTA, so
each leaves the same shape of output under <work>/results/outputs.<tool>/:

    results.1.N/        one per query: results.csv or results.tsv, and RESULT
    logs/sample.1/      the prepare_sample benchmark
    logs/1.N/           per-query prepare_query, execute_query, do_query

The folders come from whoever calls this -- the Snakefile passes its own --
and config.yml supplies only the queries, the controls and the tool list. Like
the Snakefile, it runs from the repo root:

    hab-analysis/make-comparison-tables.py --work hab-analysis \
        --tables hab-analysis/tables --config hab-analysis/config.yml
"""
import argparse
import csv
import os

import yaml

p = argparse.ArgumentParser()
p.add_argument('--work', required=True,
               help="where the tools' output directories are")
p.add_argument('--tables', required=True, help='where to write the tables')
p.add_argument('--config', default='hab-analysis/config.yml',
               help='the queries, the controls and the tool list')
args = p.parse_args()

config = yaml.safe_load(open(args.config))
W = args.work
T = args.tables
THRESHOLD = float(config['bitscore_threshold'])
QUERIES = config['queries']
TOOLS = config['tools']

# how to recognise each query in the path run-many-csv recorded: its file name
STEM = {name: os.path.basename(q['file']).rsplit('.', 1)[0]
        for name, q in QUERIES.items()}


def md_table(rows, cols, headers):
    out = ['| ' + ' | '.join(headers) + ' |',
           '| ' + ' | '.join('---' for _ in headers) + ' |']
    for r in rows:
        out.append('| ' + ' | '.join(str(r.get(c, '')) for c in cols) + ' |')
    return '\n'.join(out)


def status(tool):
    """ok / failed / not run, from what the workflow recorded."""
    path = f'{W}/tool-status.txt'
    if os.path.exists(path):
        for line in open(path):
            name, _, state = line.partition(' ')
            if name == tool:
                return state.strip()
    return 'not run'


def query_dirs(tool):
    """query name -> its results directory, from run-many-csv's output CSV."""
    csvpath = f'{W}/results/run-many-{tool}.csv'
    parent = f'{W}/results/outputs.{tool}'
    if not os.path.exists(csvpath) or not os.path.isdir(parent):
        return {}
    out = {}
    with open(csvpath) as fp:
        for row in csv.DictReader(fp):
            for name, stem in STEM.items():
                if stem in row['query']:
                    # the CSV recorded the path before run_many renamed the
                    # directory, so keep the leaf and rebuild the rest
                    out[name] = os.path.join(
                        parent, os.path.basename(row['results_dir']))
    return out


def verdict_of(d):
    path = f'{d}/RESULT'
    return open(path).read().strip() if os.path.exists(path) else None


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
    # a matched label looks like '<path/to/sample.fa>:35798', the number being
    # query k-mers found in that label; no match means no third field at all
    label = lines[0][2].strip() if lines and len(lines[0]) > 2 else ''
    if not label:
        return 'none'
    path, _, n = label.rpartition(':')
    name = os.path.basename(path.strip('<>'))
    return f'{name}, {int(n):,} k-mer matches' if n.isdigit() else name


def cmash_value(d, q):
    body = rows_of(f'{d}/results.csv')[1:]
    return ', '.join(body[0][1:3]) if body else 'no hit'


def blast_value(d, q):
    hsps = rows_of(f'{d}/results.tsv', '\t')
    if not hsps:
        return '0 of 0; 0.0% of query'
    strong = [r for r in hsps if float(r[11]) >= THRESHOLD]
    covered = set()
    for r in strong:
        lo, hi = sorted((int(r[6]), int(r[7])))
        covered.update(range(lo, hi + 1))
    pct = 100.0 * len(covered) / QUERIES[q]['length']
    return f'{len(strong):,} of {len(hsps):,}; {pct:.1f}% of query covered'


VALUE = {'sourmash-protein': sourmash_value,
         'sourmash-dna': sourmash_value,
         'mash': mash_value,
         'cmash': cmash_value,
         'metagraph': metagraph_value,
         'blastn': blast_value,
         'tblastx': blast_value}
RESULT_FILE = {'blastn': 'results.tsv', 'tblastx': 'results.tsv'}
SAID = {'1': 'found', '0': 'not found'}

rows = []
for tool, t in TOOLS.items():
    dirs = query_dirs(tool)
    for name, q in QUERIES.items():
        d = dirs.get(name)
        resfile = RESULT_FILE.get(tool, 'results.csv')
        if not d or not os.path.exists(f'{d}/{resfile}'):
            value, verdict = 'not run', status(tool)
        else:
            value = VALUE[tool](d, name)
            verdict = verdict_of(d) or 'not run'
        rows.append(dict(
            tool=tool, measure=t['measure'], query=name, role=q['role'],
            value=value, verdict=SAID.get(verdict, verdict),
            correct=('' if verdict not in SAID
                     else ('yes' if SAID[verdict] == q['expect'] else 'NO'))))

# ---------------------------------------------------------------------------
# results table
# ---------------------------------------------------------------------------
os.makedirs(T, exist_ok=True)
with open(f'{T}/comparison-results.csv', 'w', newline='') as fp:
    w = csv.DictWriter(fp, fieldnames=['tool', 'measure', 'query', 'role',
                                       'value', 'verdict', 'correct'])
    w.writeheader()
    w.writerows(rows)

lines = ['# bothie HAB analysis -- every tool, one table', '',
         'Every tool, every control, over the same St. Lucie reads',
         '(559,327,838 bp) as a single merged FASTA. `What the tool reported` '
         "is each tool's",
         'own measure; `RESULT` is the verdict its `do_query` rule wrote, and '
         '`right?`',
         'compares that verdict to what the control should produce -- found '
         'for the',
         'positive, not found for both negatives.', '']

for name, q in QUERIES.items():
    lines += [f"## {name} — {q['role']}", '', q['about'].strip(), '']
    disp = [dict(tool=f"`{r['tool']}`", measure=r['measure'], value=r['value'],
                 verdict=r['verdict'], correct=r['correct'] or '—')
            for r in rows if r['query'] == name]
    lines += [md_table(disp, ['tool', 'measure', 'value', 'verdict',
                              'correct'],
                       ['Tool', 'Measure', 'What the tool reported', 'RESULT',
                        'right?']), '']

bad = [r for r in rows if r['correct'] == 'NO']
lines += ['## Verdicts that are wrong', '']
if bad:
    disp = [dict(tool=f"`{r['tool']}`", query=r['query'], role=r['role'],
                 value=r['value'], verdict=r['verdict'],
                 expected=QUERIES[r['query']]['expect']) for r in bad]
    lines += [md_table(disp, ['tool', 'query', 'role', 'value', 'verdict',
                              'expected'],
                       ['Tool', 'Query', 'Role', 'What the tool reported',
                        'RESULT said', 'should be']), '',
              'In each case the measurement itself is fine and the decision '
              'rule is what',
              'fails. Read the measurement column, not `RESULT`.', '']
else:
    lines += ['None.', '']

open(f'{T}/comparison-results.md', 'w').write('\n'.join(lines))


# ---------------------------------------------------------------------------
# benchmarks, from snakemake's own benchmark files. run-many-csv gives every
# sample and every query its own log directory, so each stage is recorded
# separately instead of the last query overwriting the rest.
# ---------------------------------------------------------------------------
def seconds(path):
    if not os.path.exists(path):
        return None
    with open(path) as fp:
        fp.readline()
        first = fp.readline().strip().split('\t')
    return float(first[0]) if first and first[0] else None


def span(values):
    vals = [v for v in values if v is not None]
    if not vals:
        return None
    if len(set(round(v, 1) for v in vals)) == 1:
        return f'{min(vals):.2f}'
    return f'{min(vals):.2f}–{max(vals):.2f}'


bench = []
for tool in TOOLS:
    logs = f'{W}/results/outputs.{tool}/logs'
    if not os.path.isdir(logs):
        bench.append(dict(tool=tool, step='—', seconds='—',
                          source=status(tool)))
        continue
    qdirs = sorted(d for d in os.listdir(logs) if d.startswith('1.'))
    stages = [('install software',
               [f'{logs}/install/install_software.benchmark']),
              ('database prep', [f'{logs}/sample.1/prepare_sample.benchmark']),
              ('query prep', [f'{logs}/{d}/prepare_query.benchmark'
                              for d in qdirs]),
              ('search', [f'{logs}/{d}/execute_query.benchmark'
                          for d in qdirs]),
              ('verdict', [f'{logs}/{d}/do_query.benchmark' for d in qdirs])]
    found = False
    for label, paths in stages:
        s = span(seconds(path) for path in paths)
        if s is not None:
            found = True
            bench.append(dict(tool=tool, step=label, seconds=s,
                              source='snakemake benchmark'))
    if not found:
        # output from before run-many-csv gave each query its own log
        # directory: the benchmarks are all in logs/, each overwritten by the
        # query after it, so there is nothing comparable to report
        bench.append(dict(tool=tool, step='—', seconds='—',
                          source='no per-query logs; re-run this tool'))

with open(f'{T}/comparison-benchmarks.csv', 'w', newline='') as fp:
    w = csv.DictWriter(fp, fieldnames=['tool', 'step', 'seconds', 'source'])
    w.writeheader()
    w.writerows(bench)

blines = ['# bothie HAB analysis -- every tool, timings', '',
          'The same 559,327,838 bp of reads, as one merged FASTA, for every '
          'tool, one job at',
          'a time (`snakemake -j 1`). `database prep` is the one-time cost of '
          'indexing or',
          'sketching the reads, amortised over every later query; `search` is '
          'one query',
          'against it, given as a range over the three controls where they '
          'differ.', '',
          'These all come from snakemake `benchmark:` files. run-many-csv '
          'gives each sample',
          'and each query its own log directory, so no stage is overwritten by '
          'the query',
          'that follows it.', '',
          md_table(bench, ['tool', 'step', 'seconds', 'source'],
                   ['Tool', 'Step', 'Seconds', 'Source']), '',
          'Peak memory is not reported: snakemake measures it through psutil, '
          'which does',
          'not return resident set size for a child process on macOS, so every '
          'run',
          'records 0.', '']
open(f'{T}/comparison-benchmarks.md', 'w').write('\n'.join(blines))

print(f'wrote {T}/comparison-results.csv  ({len(rows)} rows)')
print(f'wrote {T}/comparison-results.md')
print(f'wrote {T}/comparison-benchmarks.csv ({len(bench)} rows)')
print(f'wrote {T}/comparison-benchmarks.md')
