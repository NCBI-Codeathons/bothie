# bothie /ˈbäTHē/

![Bothy](img/bothy.jpg)


## What is Metagenomic Search?
Metagenomic search is to query a gene or genome of interest against a metagenome in order to determine its presence or absence.

## What's the problem?
The Sequence Read Archive (SRA) is exponentially growing since Next Generation Sequencing has become more affordable. Microbial environments are being explored on a genomic level like never before. In order to discover genes or genomes of interest in this vast nucleotide database, high throughput methods need to be developed.

It is important to know if a microbe is present in a metagenome.
If we have a set of microbes and we want to know which metagenomes we should look at, we can screen the sequence read archive (SRA) for genes or genomes and there is need for a tool that can do the high throughput screening.

## Why should we solve it?
These unexplored metagenomes contain novel unculturable microbes whose function within microbial systems is unknown. Identifying metagenomes that contain specific microbes will be helpful in exloring their potential to produce interesting compounds (e.g. novel antibiotics, medicines, toxins) and and their role in geochemical cycling (e.g. nitrogen and carbon cycle).


## What is Bothie?
Bothie is a pipeline that can be used for the identification of metagenomic samples with user-provided long queries such as viral, bacterial, fungal genomes and or biosynthetic gene clusters.

## How to use Bothie

1. [Install `conda`](https://bioconda.github.io/user/install.html#install-conda)

```
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3-latest-Linux-x86_64.sh
```
Answer ‘yes’ to all questions
Use default install location
```
source ~/.bashrc
```

3. Clone this repository (`git clone https://github.com/NCBI-Codeathons/bothie`)
4. Create the `conda` environment:

```
cd bothie
conda env create -n bothie -f environment.yml
```

4. Activate the `conda` environment:
```
# To activate this environment, use
#
#     $ conda activate bothie
#
# To deactivate an active environment, use
#
#     $ conda deactivate
```

5. In the activated `conda` environment, run from the repo root:

```
snakemake --configfile my-config.yml                      # every tool
snakemake sourmash mash --configfile my-config.yml        # just these tools
```

One `snakemake` run searches every sample against every query with every
tool you name. Name tools by their directory, with `-` written as `_`
(`sourmash_protein`). The supported tools are `sourmash`, `sourmash_protein`,
`mash`, `cmash`, `metagraph`, `blastn` and `tblastx`. Put tool names *before*
`--configfile`, which otherwise reads them as more config files.

Your config lists the samples and queries; paths are relative to the repo root:

```
outdir: my-outputs

samples:                # name -> file, or list of files combined into one sample
  s10s11: data/genome-s10+s11.fa.gz
queries:                # name -> query file
  s10_4000: data/genome-s10.fa.gz.4000
```

[`defaults.yml`](defaults.yml) is always loaded first and holds every tool's
parameters (`ksize`, `scaled`, ...). Your config is merged on top, so a
parameter you set there wins and the others keep their defaults. To change only
mash's k-mer size:

```
tools:
  mash:
    ksize: 21
```

`profiles/default/config.yaml` is picked up automatically. It sets
`--use-conda` (each tool runs in its own conda environment), one core at a
time so the benchmark timings stay comparable, and `--keep-going`. Pass
`--cores N` when you only want the answers.

**Outputs.** Each tool writes under `<outdir>/<tool>/`:

```
prep.sample.<sample>/            the sample's sketch, index or database
prep.query.<query>/              the prepared query
results.<sample>.<query>/        the tool's raw output, and RESULT (1 found, 0 not)
logs/                            a benchmark file for every step
```

After every successful run, the comparison tables are rebuilt in
`<outdir>/tables/` (or the config's `tables:`). They give every tool's own
measurement, its `RESULT` verdict and the step timings, side by side. The
command is printed, so you can rerun it by hand:

```
hab-analysis/make-comparison-tables.py defaults.yml my-config.yml
```

**Running one step.** Rules are named `<tool>_<step>`, for example
`sourmash_prepare_sample`. A step is per sample or per query, so it can't be
named alone. Ask for its output file, or stop the run after it:

```
snakemake my-outputs/sourmash/prep.sample.s10s11/sample.sig --configfile my-config.yml
snakemake sourmash --until sourmash_prepare_sample --configfile my-config.yml
```

Add `--forcerun <rule>` to redo a step whose output already exists.

**One tool on its own.** Every tool directory still has a self-contained
`Snakefile` that takes the same config. Run it from inside that directory,
with paths relative to it:

```
cd sourmash && snakemake --use-conda --cores 1 --configfile my-config.yml
```

## Current Tools

The bothie repo wraps each tool as a snakemake workflow with the same five
rules (`install_software`, `prepare_sample`, `prepare_query`, `execute_query`,
`do_query`).

| Tool | Search space | Parameters | How it works here |
| --- | --- | --- | --- |
| `sourmash` v4.9.4 | nucleotide k-mers | k=31, scaled=1000 (sourmash's defaults) | Same containment search over DNA k-mers, with no translation step. |
| `sourmash-protein` (sourmash v4.9.4) | protein k-mers | k=10, scaled=200 | `sourmash sketch translate` six-frame translates reads and query into protein k-mers, then `sourmash search --threshold=0.0 --containment` reports the fraction of query hashes present in the sample. |
| `mash` v2.3 | nucleotide k-mers | k=31, sketch size 1000 | `mash sketch` of the query, then `mash screen` streams the reads against it, reporting estimated identity and shared hashes. No reusable index of the sample is built. |
| `cmash` v0.5.2 (khmer v2.1.2) | nucleotide k-mers | k=21 | `MakeNodeGraph.py` builds a bloom filter of the reads once; `MakeDNADatabase.py` sketches each query into a CMash database, and `QueryDNADatabase.py` reports the containment index of the query in the reads. |
| `metagraph` v0.2.0 | nucleotide de Bruijn graph | k=31, `--discovery-fraction 0.5` | `metagraph build` + `annotate` construct an annotated graph over the reads; `query` reports each label in which at least the given fraction of the query's k-mers is present. No sketching. |
| `blastn` (BLAST+ v2.17.0) | nucleotide alignment | defaults | `makeblastdb` over the reads, then `blastn` reports local alignments with bitscores and E-values. |
| `tblastx` (BLAST+ v2.17.0) | translated alignment | defaults, bitscore ≥ 50 | Same, but aligning the six-frame translated query against the six-frame translated database. |


## Developer information

You can run all the tools on a small test data set with:
```
./extra/run-test.sh
```

## Real world application: microcystin genes in a toxic algal bloom

Can bothie tell whether a toxin's biosynthetic gene cluster is present in
environmental water samples? This example searches 560 Mbp of shotgun
metagenome reads from the 2018 *Microcystis* bloom in Florida's St. Lucie River
and Estuary (BioProject [`PRJNA835523`](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA835523))
for the microcystin synthetase (`mcy`) gene cluster
([`AF183408.1`](https://www.ncbi.nlm.nih.gov/nuccore/AF183408.1)). Every tool
runs the same search on the same reads, alongside two negative controls: the
SARS-CoV-2 genome and 10 kb of random sequence.

Every tool finds the microcystin cluster and rejects the random sequence.
`sourmash-protein`, `mash` and `tblastx` also call SARS-CoV-2 *found*, because
the initial interpretation rules accept any hit rather than applying a similarity
threshold. Once the sample is indexed, most tools answer a query in one to four
seconds; `mash` re-reads the reads for each query, and `tblastx` takes minutes
per query.

See the [HAB analysis README](hab-analysis/README.md) for the data, controls,
full results, benchmarks and instructions to reproduce the analysis.

## Team

+ Tessa Pierce Ward: ntpierce@gmail.com
+ Olaitan Awe: laitanawe@gmail.com
+ Arianna krinos: akrinos@whoi.edu
+ Minghang Lee: matchy@snu.ac.kr
+ René KM Xavier: rmillerxavie2017@fau.edu
+ Rodrigo Polo: ropolo@gmail.com
+ Adelaide Rhodes: adelaide.rhodes@nih.gov
+ Jack Roddy: jack.w.roddy@gmail.com
+ Alex Sweeten: alex.sweeten@gmail.com
+ Adrian Viehweger: adrian.viehweger@googlemail.com
+ Rayan Chikhi: rchikhi@gmail.com
+ Titus Brown: ctbrown@ucdavis.edu
