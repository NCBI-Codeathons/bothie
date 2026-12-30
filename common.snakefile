# Config:
#   samples:  name -> the file, or list of files, making up that sample
#   queries:  name -> the query file
#   outdir:   where everything is written (default: outputs)
import os
import re
import sys

OUTDIR = config.get('outdir', 'outputs')
SAMPLES = config.get('samples', {})
QUERIES = config.get('queries', {})

# path patterns
SAMPLE_PREP = f'{OUTDIR}/prep.sample.{{sample}}'
QUERY_PREP = f'{OUTDIR}/prep.query.{{query}}'
RESULTS_DIR = f'{OUTDIR}/results.{{sample}}.{{query}}'

# one log directory per sample, per query, and per sample-query pair
SAMPLE_LOG = f'{OUTDIR}/logs/sample.{{sample}}'
QUERY_LOG = f'{OUTDIR}/logs/query.{{query}}'
LOG_DIR = f'{OUTDIR}/logs/{{sample}}.{{query}}'
INSTALL_LOG = f'{OUTDIR}/logs/install'


def sample_files(w):
    """The file or files that make up one sample."""
    files = SAMPLES[w.sample]
    return [files] if isinstance(files, str) else list(files)


def query_file(w):
    return QUERIES[w.query]


def all_results():
    """Every sample against every query -- the usual default target."""
    return expand(f'{RESULTS_DIR}/RESULT',
                  sample=list(SAMPLES), query=list(QUERIES))


###
### check configuration
###

print('Checking configuration...', file=sys.stderr)

do_fail = False

if not SAMPLES:
    print("No 'samples' in the config?", file=sys.stderr)
    do_fail = True
if not QUERIES:
    print("No 'queries' in the config?", file=sys.stderr)
    do_fail = True

for name in SAMPLES:
    for f in sample_files(type('w', (), {'sample': name})):
        if not os.path.exists(f):
            print(f"sample '{name}': file '{f}' does not exist.",
                  file=sys.stderr)
            do_fail = True

for name, f in QUERIES.items():
    if not os.path.exists(f):
        print(f"query '{name}': file '{f}' does not exist.", file=sys.stderr)
        do_fail = True

if do_fail:
    print('Snakefile config checks FAILED.', file=sys.stderr)
    sys.exit(-1)

print(f'Configuration PASSED: {len(SAMPLES)} sample(s), '
      f'{len(QUERIES)} quer(y/ies).', file=sys.stderr)


# names are used in paths, so keep them to something path-safe
wildcard_constraints:
    sample='|'.join(re.escape(s) for s in SAMPLES),
    query='|'.join(re.escape(q) for q in QUERIES),
