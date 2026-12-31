# HAB analysis — microcystin BGC in St. Lucie Estuary metagenomes

Here, we use bothie to search for a microcystin (cyanotoxin) biosynthetic
gene cluster in shotgun metagenomes from a toxic harmful algal bloom.
The microcystin synthetase (`mcy`) gene cluster
([`AF183408.1`](https://www.ncbi.nlm.nih.gov/nuccore/AF183408.1)) serves
as a positive control expected in the metagenome reads;
a SARS-CoV-2 genome and randomly-generated sequence provide negative controls.
We search 560 Mbp of shotgun metagenome reads from the 2018 *Microcystis* bloom
in Florida's St. Lucie River and Estuary (BioProject [`PRJNA835523`](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA835523)).

This folder contains scripts and control data that produce the result from scratch, as well as
pre-computed results and benchmark tables for all included search tools. The cross-tool search results summary is
[`tables/comparison-results.md`](tables/comparison-results.md).

---

## Reproducing the analysis

This analysis works on linux machines with conda installed.
Run everything from the repo root, *not this folder*.

First, create the conda environment (only once)
```bash
conda env create -f environment.yml
```

Then, activate the environment and download the reads and gene cluster
```bash
conda activate bothie
hab-analysis/fetch-data.py # download the reads and the positive-control query
```
> This script will check if the data is already present on your machine to
> avoid re-downloading.

Finally, run the `bothie` workflow:
```bash
snakemake --configfile hab-analysis/hab-config.yml -n   # dry run: show the plan
snakemake --configfile hab-analysis/hab-config.yml      # run all seven tools
```
> [`hab-config.yml`](hab-config.yml) specifies the data for this analysis:
the one sample (the merged reads), the three queries, the control each query
stands for and what a correct tool should report, and where the tables go.
Tool parameters -- k-mer sizes, `scaled`, metagraph's label fraction -- are in
[`defaults.yml`](../defaults.yml) at the repo root, which the Snakefile always
loads first; set one in `hab-config.yml` to override it for this analysis
only. The repo's [`README`](../README.md#how-to-use-bothie) covers the rest:
picking tools, running a single step, and the output layout.

Results and benchmarks are written to `hab-analysis/outputs/<tool>/`, and the
comparison tables to `hab-analysis/tables/`. See [Reproducing](#reproducing)
for running individual tools and rebuilding the tables.

## Data

### Query — microcystin biosynthetic gene cluster

| | |
| --- | --- |
| Accession | GenBank [`AF183408.1`](https://www.ncbi.nlm.nih.gov/nuccore/AF183408.1) |
| Description | *Microcystis aeruginosa* PCC 7806 microcystin synthetase (`mcy`) gene cluster, complete sequence |
| Length | 63,626 bp |

### Metagenome Project — toxic bloom, St. Lucie River and Estuary, Florida

BioProject [`PRJNA835523`](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA835523),
shotgun metagenomes of Florida's Indian River Lagoon. The four sites below were
all collected 2018-08-23, during the 2018 *Microcystis* bloom driven by Lake
Okeechobee discharges — so the toxin cluster is expected to be present.

| Site | BioSample | Runs | Mbp | Salinity | Chlorophyll | Location |
| --- | --- | --- | --- | --- | --- | --- |
| CCHH-01 | `SAMN28104730` | 3 | 117 | 0.17 | 17.2 | Upper South Fork St Lucie River |
| CCHH-02 | `SAMN28104731` | 4 | 143 | 0.20 | n/a | Lower South Fork St Lucie River |
| CCHH-03 | `SAMN28104732` | 3 | 135 | 1.6 | 19.8 | North Fork St Lucie River |
| CCHH-04 | `SAMN28104729` | 5 | 165 | 7.5 | 5.43 | St. Lucie Middle Estuary |

15 runs, 30 FASTQ files (paired), **560 Mbp** total.

Run accessions: `SRR19109188`–`SRR19109191`, `SRR19109203`–`SRR19109205`,
`SRR19109274`–`SRR19109276`, `SRR19109296`–`SRR19109298`, `SRR19109304`,
`SRR19109305`.

For initial testing, all samples were used as a single dataset; future work
can use the individual files to evaluate tool detection limits in smaller metagenome datasets.

---

## Controls

The test workflow uses two negative controls (technical and biological).
The microcystin gene cluster serves as a positive control.

| Control | Query | Why this query |
| --- | --- | --- |
| **Positive** | `AF183408.1` — microcystin `mcy` cluster, 63,626 bp | A gene cluster that genuinely should be in a *Microcystis* bloom. Confirms the workflow recovers a long query from unassembled reads. |
| **Negative, biological** | [`NC_045512.2`](https://www.ncbi.nlm.nih.gov/nuccore/NC_045512.2) — SARS-CoV-2, 29,903 bp (`data/sc2-data/NC_045512.fasta`) | A *real* genome with real protein-coding content and realistic composition, which is not expected to be found in estuarine water. This tests whether chance similarity to a genuine genome is mistaken for presence. |
| **Negative, technical** | `data/random-query.fa` — 10 kb of random sequence | Random sequence has no coding structure; matches would indicate a bug rather than a biological false positive. |

The negative controls can be found at:
- [NC_045512.fasta](../data/sc2-data/NC_045512.fasta)
-	[random-query.fa](../data/random-query.fa)

---

## Results

Full tables are in [`tables/`](tables/). Headline numbers below: containment of
the query in the merged four-sample sketch, and for tblastx the local alignments against the
same reads.

### sourmash-protein — k=10, scaled=200

| Query | Role | Containment | Hashes found | ANI |
| --- | --- | --- | --- | --- |
| `AF183408.1` microcystin BGC | positive | **67.57%** | 425/629 | 96.2% |
| `NC_045512.2` SARS-CoV-2 | negative (biological) | 0.35% | 1/286 | n/a |
| `random-query.fa` | negative (technical) | 0.00% | 0/100 | n/a |

### sourmash DNA — k=31, scaled=1000

| Query | Role | Containment | Hashes found | ANI |
| --- | --- | --- | --- | --- |
| `AF183408.1` microcystin BGC | positive | **55.74%** | 34/61 | not reported |
| `NC_045512.2` SARS-CoV-2 | negative (biological) | 0.00% | 0/35 | n/a |
| `random-query.fa` | negative (technical) | 0.00% | 0/10 | n/a |

### mash, cmash, blastn, tblastx and metagraph

| Tool | Positive (microcystin) | Negative, biological (SARS-CoV-2) | Negative, technical (random 10 kb) |
| --- | --- | --- | --- |
| `mash` | 98.32% identity, 592/1000 shared hashes, p=0 | 80.03% identity, **1/1000** shared hashes, p=6.1e-08 | no hit |
| `cmash` | 70.00% of query hashes, 350 shared | no hit | no hit |
| `metagraph` | label matched, 35,798 k-mer matches | no label matched | no label matched |
| `blastn` | 500 alignments over 402 reads, 27.3% of query | 0 alignments | 0 alignments |
| `tblastx` | 3,135 alignments ≥ 50 of 3,978, 37.4% of query | 2 alignments ≥ 50 of 620, 0.4% of query | 0 alignments ≥ 50 of 428 |

Both BLAST runs use the default `-max_target_seqs 500`, so their alignment counts are
lower bounds: `blastn` returned exactly 500 alignments over 402 subject reads, and
`tblastx` 439 and 425 distinct subject reads for the positive and SARS-CoV-2.

Every tool and control in one table, with each tool's verdict and whether that
verdict is right: [`tables/comparison-results.md`](tables/comparison-results.md).

### Limitations of the simplified interpretation

Each tool's `do_query` rule currently reduces the search to a yes/no `RESULT` file.
In the initial implementation, this rule simply determines whether each tool
produced any hits with default parameters. This should ultimately be replaced by
empirically-derived rules combining a similarity threshold with a minimum
fraction of the query covered.

| Tool | Control | `RESULT` | Should be | What it actually measured | Rule |
| --- | --- | --- | --- | --- | --- |
| `sourmash-protein` | SARS-CoV-2 | found | not found | 0.35% containment | [`Snakefile:85`](../sourmash-protein/Snakefile#L85) |
| `mash` | SARS-CoV-2 | found | not found | 1 shared hash in 1000 | [`Snakefile:82`](../mash/Snakefile#L82) |
| `tblastx` | SARS-CoV-2 | found | not found | 2 strong local alignments of 620, 0.4% covered | [`Snakefile:79`](../tblastx/Snakefile#L79) |


## Benchmarks

Single thread (`snakemake -j 1`) on Linux, over the same 560 Mbp of reads
as one merged FASTA. Peak RSS is resident memory.
Full per-step detail is in
[`tables/comparison-benchmarks.md`](tables/comparison-benchmarks.md).

| Tool | Version | Database prep | Prep peak RSS | Search (per query) | Search peak RSS | Note |
| --- | --- | --- | --- | --- | --- | --- |
| sourmash DNA | 4.9.4 | 64.7 s (sketch) | 126 MB | 1.9 s | 122 MB | flat, independent of query |
| sourmash-protein | 4.9.4 | 213.3 s (sketch, six frames) | 161 MB | 3.4–3.5 s | 200–202 MB | flat, independent of query |
| mash | 2.3 | 0.5 s (builds no index) | 4 MB | 21.7–21.9 s | 22 MB | `mash screen` re-reads the reads for every query |
| cmash | 0.5.2 | 490.8 s (`MakeNodeGraph.py`) | 666 MB | 1.9 s | 734 MB | bloom filter of the reads, built once |
| metagraph | 0.2.0 | 591.4 s (build + annotate) | 2,940 MB | 1.0–1.1 s | 17–360 MB | only tool needing gigabytes of memory |
| blastn | 2.17.0 | 102.1 s (`makeblastdb`) | 118 MB | 2.1–2.6 s | 223–254 MB |  |
| tblastx | 2.17.0 | 99.8 s (`makeblastdb`) | 119 MB | 154–660 s | 230–257 MB | scales with query complexity |

Every number here comes from snakemake's own `benchmark:` files, and is given
as a range over the three queries where they differ. Each sample, query and
sample-query pair has its own log directory, so no step's benchmark overwrites
another's. The cmash and metagraph `do_query` rules have no `benchmark:`
directive; the verdict step takes about 0.01 s for every tool that records it.


### Folder layout

```
hab-analysis/
├── README.md                      this file
├── hab-config.yml                 the sample, queries, controls, tables dir
├── fetch-data.py                  one-time setup: metadata, reads, query,
│                                  and the merged reads FASTA
├── make-comparison-tables.py      one table across every tool; run by the
│                                  top-level Snakefile after each run
├── tables/
│   ├── comparison-results.{md,csv}          every tool x every control
│   └── comparison-benchmarks.{md,csv}       every tool, per step
├── raw-data/                      fetched by fetch-data.py, not in git
│   ├── data/                      30 FASTQ files + the query FASTA
│   ├── reads-fasta/all4.fa        the reads as one FASTA -- the sample
│   └── runs.tsv                   ENA run metadata
└── outputs/                       written by the Snakefile, not in git
    └── <tool>/                    prep.sample.*, prep.query.*,
                                   results.<sample>.<query>/, logs/
```
