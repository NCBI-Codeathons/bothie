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

## Developer information

You can run all the tools on a small test data set with:
```
./extra/run-test.sh
```

## Real world application: microcystin genes in a toxic algal bloom

Can bothie tell whether a toxin's biosynthetic gene cluster is present in
environmental water samples? This example searches shotgun metagenomes from
the 2018 *Microcystis* bloom in Florida's St. Lucie River and Estuary for the
microcystin synthetase (`mcy`) cluster, the genes that make the liver toxin
microcystin. Every tool in the repo runs the same search on the same reads,
alongside two negative controls, so the tools can be compared and each one's
own found/not-found verdict can be checked against a known answer.

**Query — microcystin biosynthetic gene cluster**

+ GenBank [`AF183408.1`](https://www.ncbi.nlm.nih.gov/nuccore/AF183408.1) : 63,626 bp
+ *Microcystis aeruginosa* PCC 7806, microcystin synthetase (`mcy`) gene cluster, complete sequence

**Metagenome — St. Lucie River and Estuary, Florida, during the 2018 bloom**

+ BioProject [`PRJNA835523`](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA835523) — shotgun metagenomes of Florida's Indian River Lagoon
+ Four St. Lucie sites, all collected on 2018-08-23, while Lake Okeechobee discharges were carrying the *Microcystis* bloom down the river into the estuary
+ The sites run from freshwater river (salinity 0.17) to the brackish middle estuary (7.5)
+ 15 sequencing runs, 560 Mbp in total

| Site | BioSample | Runs | Mbp | Salinity | Chlorophyll | Location |
| --- | --- | --- | --- | --- | --- | --- |
| CCHH-01 | `SAMN28104730` | 3 | 117 | 0.17 | 17.2 | Upper South Fork St Lucie River |
| CCHH-02 | `SAMN28104731` | 4 | 143 | 0.20 | n/a | Lower South Fork St Lucie River |
| CCHH-03 | `SAMN28104732` | 3 | 135 | 1.6 | 19.8 | North Fork St Lucie River |
| CCHH-04 | `SAMN28104729` | 5 | 165 | 7.5 | 5.43 | St. Lucie Middle Estuary |

Run accessions: `SRR19109188`-`SRR19109191`, `SRR19109203`-`SRR19109205`,
`SRR19109274`-`SRR19109276`, `SRR19109296`-`SRR19109298`, `SRR19109304`, `SRR19109305`

**Controls** — the microcystin cluster is the positive control. SARS-CoV-2
([`NC_045512.2`](https://www.ncbi.nlm.nih.gov/nuccore/NC_045512.2), 29,903 bp) is a
biological negative: a real genome, with real sequence complexity, that has no reason to
be in estuarine water. 10 kb of random sequence (`data/random-query.fa`) is a technical
negative that nothing should match.

**Methods** — all 15 runs are merged into one FASTA of 4,650,678 reads, so every tool
reads byte-identical input. Every tool in the repo searches it for all three queries
(versions are listed with the benchmarks below):

+ `sourmash` — `sourmash sketch dna`, k=31, scaled=1000 (defaults)
+ `sourmash-protein` — `sourmash sketch translate`, k=10, scaled=200
+ `mash` — `mash sketch` + `mash screen`, k=31
+ `cmash` — `MakeNodeGraph.py` (once per sample) + `MakeDNADatabase.py` (per query) + `QueryDNADatabase.py`, k=21
+ `metagraph` — `build` + `annotate` + `query`, k=31, `--discovery-fraction 0.5`
+ `blastn` — `makeblastdb` + `blastn`, defaults
+ `tblastx` — `makeblastdb` + `tblastx`, defaults

**Results** — containment of the query in the merged four-sample sketch, and the
alignment and graph tools against the same reads

| Query | Role | sourmash DNA | sourmash-protein | mash | cmash | metagraph | blastn | tblastx |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `AF183408.1` microcystin BGC | positive control | **55.74%** | **67.57%** (96.2% ANI) | 98.3% id, 592/1000 hashes | 70.0% of query hashes, 350 shared | 35,798 k-mer matches | 500 alignments, 27.3% of query | 3,135 alignments ≥ 50, 37.4% of query |
| `NC_045512.2` SARS-CoV-2 | biological negative control | 0.00% | 0.35% | 80.0% id, **1/1000** hashes | no hit | no label | 0 alignments | 2 alignments ≥ 50, 0.4% of query |
| `random-query.fa` (random 10 kb) | technical negative control | 0.00% | 0.00% | no hit | no hit | no label | 0 alignments | 0 alignments ≥ 50 |

**Conclusion** — the positive control works, in every tool. About two thirds of
the cluster's protein k-mers are present in the merged bloom metagenome at 96% ANI, more
than half of its nucleotide 31-mers are there as well, and the alignment and graph tools
agree. Both negative controls stay at least two orders of magnitude below that. The
nucleotide methods (sourmash DNA, cmash, blastn, metagraph) reject SARS-CoV-2 outright; the approximate and
translated ones return a small nonzero floor — one hash in 286 for protein k-mers, one in
1000 for mash, a 39-amino-acid stretch for tblastx.

**Caution** — Every tool gets both the positive control and the random negative right,
but three of them — `sourmash-protein`, `mash` and `tblastx` — report SARS-CoV-2 as 
*found*, off 0.35% containment, one shared hash in 1000, and two strong local alignments respectively.
Their `do_query` rules test for "any hit at all" rather than a similarity threshold, 
which results in the error. The sourmash rules also count result lines, so they only work
against a sample with a single signature, as here. `metagraph`'s rule crashed on queries
that matched nothing until fixed here.

**Benchmarks** — single thread (`snakemake -j 1`) on Linux, over the same
560 Mbp of reads. Database prep is paid once per sample; the per-query cost is
what governs screening throughput. Peak RSS is resident
memory as recorded by snakemake's `benchmark:` files.

| Tool | Version | Database prep | Prep peak RSS | Search (per query) | Search peak RSS | Note |
| --- | --- | --- | --- | --- | --- | --- |
| sourmash DNA | 4.9.4 | 64.7 s (sketch) | 126 MB | 1.9 s | 122 MB | flat, independent of query |
| sourmash-protein | 4.9.4 | 213.3 s (sketch, six frames) | 161 MB | 3.4–3.5 s | 200–202 MB | flat, independent of query |
| mash | 2.3 | 0.5 s (builds no index) | 4 MB | 21.7–21.9 s | 22 MB | `mash screen` re-reads the reads for every query |
| cmash | 0.5.2 | 490.8 s (`MakeNodeGraph.py`) | 666 MB | 1.9 s | 734 MB | bloom filter of the reads, built once |
| metagraph | 0.2.0 | 591.4 s (build + annotate) | 2,940 MB | 1.0–1.1 s | 17–360 MB | only tool needing gigabytes of memory |
| blastn | 2.17.0 | 102.1 s (`makeblastdb`) | 118 MB | 2.1–2.6 s | 223–254 MB |  |
| tblastx | 2.17.0 | 99.8 s (`makeblastdb`) | 119 MB | 154–660 s | 230–257 MB | scales with query complexity |

The indexing methods pay once and then answer any query in one to four seconds;
`tblastx` pays 2½ to 11 minutes per query, which dominates as soon as more than a
handful of queries are screened. Memory stays under 260 MB for every step except cmash,
whose bloom filter of the reads takes about 0.7 GB, and building the metagraph index,
which peaks at 2.9 GB.

To reproduce, from the repo root in the `bothie` conda environment (see
[How to use Bothie](#how-to-use-bothie)):

```
hab-analysis/fetch-data.py         # 268 MB of reads, merged into one FASTA
snakemake --configfile hab-analysis/hab-config.yml
```

The results and benchmark tables land in [`hab-analysis/tables/`](hab-analysis/tables/).
See [`hab-analysis/writeup.md`](hab-analysis/writeup.md) for the write-up.

> **Note on earlier text.** An earlier version of this section reported 56%
> similarity with sourmash, and that figure is reproduced here: sourmash DNA at
> its default settings (k=31, scaled=1000) finds **55.74%** of the microcystin
> cluster's k-mers in the merged St. Lucie reads. That version cited GenBank
> `AF183401v1`, which is off by one digit: `AF183401` is a *Caenorhabditis
> elegans* mRNA of 4,165 bp, and the microcystin cluster is `AF183408.1`
> (63,626 bp).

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
