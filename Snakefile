# ---------------------------------------------------------------------------
# bothie: run every search tool, on every sample, against every query, in one
# snakemake invocation.
#
#   snakemake --configfile hab-analysis/hab-config.yml                # every tool
#   snakemake sourmash mash --configfile hab-analysis/hab-config.yml # just these
#
# Tools are named on the command line by directory name, with - written as _
# (sourmash_protein). Put them BEFORE --configfile, which would otherwise read
# them as more config files.
#
# defaults.yml is always loaded: the output directory and every tool's
# parameters. The --configfile is merged on top and supplies the samples and
# queries; anything it repeats from defaults.yml overrides the default.
#
# Each tool directory keeps its own Snakefile, which still runs on its own;
# here each one is loaded as a module, with its rules renamed <tool>_*, so
# that all seven share one DAG.
#
# profiles/default/config.yaml supplies --use-conda, one core (so benchmark
# numbers stay comparable), the greedy scheduler, and --keep-going.
# ---------------------------------------------------------------------------

configfile: 'defaults.yml'

OUTDIR = config.get('outdir', 'outputs')
TOOLS = config.get('tools', {})

if not TOOLS:
    raise ValueError("no tools in the config")
if not config.get('samples') or not config.get('queries'):
    raise ValueError("no samples or queries -- defaults.yml has none, so "
                     "pass a config that does with --configfile")


def tool_config(tool):
    """What one tool's Snakefile sees as its config: the shared samples and
    queries, its own output directory, and its own parameters."""
    return dict(TOOLS[tool] or {},
                samples=config['samples'],
                queries=config['queries'],
                outdir=f'{OUTDIR}/{tool}')


def tool_results(tool):
    return expand(f'{OUTDIR}/{tool}/results.{{sample}}.{{query}}/RESULT',
                  sample=list(config['samples']),
                  query=list(config['queries']))


rule all:
    input: [tool_results(t) for t in TOOLS]
    default_target: True


# one target per tool, so tools can be picked on the command line
for tool in TOOLS:
    rule:
        name: tool.replace('-', '_')
        input: tool_results(tool)


# Every tool is loaded -- defaults.yml gives each one its parameters -- and
# its rules renamed <tool>_*. Its own `rule all` is left out; the targets
# above replace it.

module sourmash:
    snakefile: 'sourmash/Snakefile'
    config: tool_config('sourmash')
use rule * from sourmash exclude all as sourmash_*

module sourmash_protein:
    snakefile: 'sourmash-protein/Snakefile'
    config: tool_config('sourmash-protein')
use rule * from sourmash_protein exclude all as sourmash_protein_*

module mash:
    snakefile: 'mash/Snakefile'
    config: tool_config('mash')
use rule * from mash exclude all as mash_*

module cmash:
    snakefile: 'cmash/Snakefile'
    config: tool_config('cmash')
use rule * from cmash exclude all as cmash_*

module metagraph:
    snakefile: 'metagraph/Snakefile'
    config: tool_config('metagraph')
use rule * from metagraph exclude all as metagraph_*

module blastn:
    snakefile: 'blastn/Snakefile'
    config: tool_config('blastn')
use rule * from blastn exclude all as blastn_*

module tblastx:
    snakefile: 'tblastx/Snakefile'
    config: tool_config('tblastx')
use rule * from tblastx exclude all as tblastx_*


# After every successful run, rebuild the comparison tables from whatever
# results are on disk -- tools not run show as 'not run'. A handler rather
# than a rule, so it works whichever tools were named on the command line.
# (Snakemake skips it on a dry run, and when there was nothing to do; to
# rebuild by hand, run the command it prints.)
onsuccess:
    cmd = ('hab-analysis/make-comparison-tables.py defaults.yml '
           + ' '.join(map(str, workflow.overwrite_configfiles)))
    print(cmd)
    shell(cmd)

