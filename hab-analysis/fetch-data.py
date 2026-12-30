#!/usr/bin/env python3
"""Fetch everything the HAB analysis reads: run metadata, reads, and the query.

One-time setup, shared by run-hab-analysis.sh and Snakefile so there is a single
implementation. Safe to re-run, and cheap: the ENA lookup, the query fetch and
the merge are skipped when their files are already there, and a read file is
downloaded only if it is missing or its size does not match what ENA reports.

Nothing else the analysis needs is written here: hab-queries.csv and the
per-tool configs under conf/ do not depend on anything fetched, so they are
checked in.

Writes, under the raw-data directory:
    runs.tsv              ENA run metadata for the four BioSamples
    data/*.fastq.gz       the reads (~5 GB)
    data/<acc>.fasta      the positive-control query
    reads-fasta/all4.fa   every read file merged into one FASTA (~660 MB)
    data/.reads-complete  marker, written last, once all of the above is done

The merged FASTA is what every tool reads: makeblastdb cannot read FASTQ, and
handing every tool the same file keeps the input byte-identical across tools.

What to fetch, and where to put it, comes from config.yml -- the same file the
workflow reads.

Usage: fetch-data.py [--config config.yml] [--raw DIR]
"""
import argparse
import csv
import glob
import os
import subprocess
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))

# This script lives in bothie/hab-analysis. Run from the repo root, as the
# workflow is, so that the relative paths in config.yml mean the same thing
# here as they do there.
os.chdir(os.path.dirname(HERE))

# Four St. Lucie sites, all collected 2018-08-23 during the 2018 Microcystis
# bloom. BioProject PRJNA835523.
BIOSAMPLES = ['SAMN28104730', 'SAMN28104731', 'SAMN28104732', 'SAMN28104729']

FIELDS = ('run_accession,sample_alias,library_layout,base_count,'
          'fastq_bytes,fastq_ftp')
ENA = 'https://www.ebi.ac.uk/ena/portal/api/filereport'
EFETCH = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi'

p = argparse.ArgumentParser()
p.add_argument('--config', default=os.path.join(HERE, 'config.yml'),
               help='the analysis config (default: %(default)s)')
p.add_argument('--raw', help='raw-data directory, overriding the config')
args = p.parse_args()

config = yaml.safe_load(open(args.config))
# everything fetched lives under `raw`, so that the one directory holding
# gigabytes is the one directory that is nothing but downloaded data
RAW = args.raw or config['raw']
RUNS = f'{RAW}/runs.tsv'
READS_FA = config['sample'].format(raw=RAW)
MARKER = f'{RAW}/data/.reads-complete'

# the one query that has to be downloaded; the two negative controls ship with
# the repo, so they have no accession and nothing to fetch
FETCH = [(q['accession'], q['file'].format(raw=RAW))
         for q in config['queries'].values() if q.get('accession')]

os.makedirs(f'{RAW}/data', exist_ok=True)
os.makedirs(os.path.dirname(READS_FA), exist_ok=True)


def say(*a):
    print('\n===', *a, flush=True)


def curl(url, out=None):
    cmd = ['curl', '-sS', '--fail', '--retry', '3', url]
    if out:
        cmd += ['-o', out]
        subprocess.check_call(cmd)
        return None
    return subprocess.check_output(cmd, text=True)


# ---------------------------------------------------------------------------
# 1. Run metadata from ENA
# ---------------------------------------------------------------------------
if not (os.path.exists(RUNS) and os.path.getsize(RUNS)):
    say(f'fetching run metadata for {" ".join(BIOSAMPLES)}')
    with open(RUNS, 'w') as fp:
        for s in BIOSAMPLES:
            rows = curl(f'{ENA}?accession={s}&result=read_run'
                        f'&fields={FIELDS}&format=tsv').splitlines()
            print('\n'.join(rows[1:]), file=fp)   # drop the header
with open(RUNS) as fp:
    print(f'runs.tsv: {len(fp.readlines())} runs')


# ---------------------------------------------------------------------------
# 2. Reads, verified against the byte sizes ENA reports, re-fetched if short
# ---------------------------------------------------------------------------
def missing():
    todo = []
    with open(RUNS) as fp:
        for r in csv.reader(fp, delimiter='\t'):
            if len(r) < 6:
                continue
            for url, size in zip(r[5].split(';'), r[4].split(';')):
                f = f'{RAW}/data/{os.path.basename(url)}'
                if not os.path.exists(f) or os.path.getsize(f) != int(size):
                    todo.append(url)
    return todo


for attempt in (1, 2, 3):
    todo = missing()
    if not todo:
        break
    say(f'downloading reads (attempt {attempt}): {len(todo)} file(s)')
    for url in todo:
        name = os.path.basename(url)
        try:
            subprocess.check_call(
                ['curl', '-sS', '--fail', '--retry', '5', '--retry-delay', '3',
                 '--retry-all-errors', '--connect-timeout', '30',
                 f'https://{url}', '-o', f'{RAW}/data/{name}'])
            print(f'  ok   {name}')
        except subprocess.CalledProcessError:
            print(f'  FAIL {name}')

still = missing()
if still:
    print('ERROR: reads still incomplete after 3 attempts:', file=sys.stderr)
    for url in still:
        print(' ', url, file=sys.stderr)
    sys.exit(1)
print('all reads present and size-verified')


# ---------------------------------------------------------------------------
# 3. The positive-control query. Both negative controls ship with the repo.
# ---------------------------------------------------------------------------
for acc, path in FETCH:
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        say(f'fetching query {acc}')
        curl(f'{EFETCH}?db=nuccore&id={acc}&rettype=fasta&retmode=text',
             out=path)


# ---------------------------------------------------------------------------
# 4. Every read file merged into one FASTA, for the alignment and graph tools
# ---------------------------------------------------------------------------
if not os.path.exists(READS_FA) or os.path.getsize(READS_FA) == 0:
    say('merging all read files into one FASTA')
    reads = sorted(glob.glob(f'{RAW}/data/*.fastq.gz'))
    if not reads:
        print(f'ERROR: no read files in {RAW}/data/', file=sys.stderr)
        sys.exit(1)
    # written to a temp name and renamed, so an interrupted run cannot leave a
    # truncated FASTA that later looks finished
    tmp = READS_FA + '.partial'
    awk = r'NR%4==1{printf(">%s\n",substr($0,2))} NR%4==2{print}'
    with open(tmp, 'wb') as out:
        for f in reads:
            unzip = subprocess.Popen(['gzip', '-dc', f],
                                     stdout=subprocess.PIPE)
            conv = subprocess.Popen(['awk', awk], stdin=unzip.stdout,
                                    stdout=out)
            unzip.stdout.close()
            if conv.wait() or unzip.wait():
                print(f'ERROR: converting {f} failed', file=sys.stderr)
                sys.exit(1)
    os.replace(tmp, READS_FA)

nreads = subprocess.check_output(['grep', '-c', '^>', READS_FA], text=True)
print(f'merged reads FASTA: {int(nreads.strip()):,} reads, '
      f'{os.path.getsize(READS_FA) / 1e6:.0f} MB')

# written last, so its presence means everything above is done
open(MARKER, 'a').close()


print(f'\ndata complete in {RAW}/')
