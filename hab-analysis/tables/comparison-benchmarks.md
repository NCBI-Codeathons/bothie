# bothie -- every tool, timings and peak memory

`database prep` is the one-time cost of indexing or sketching a sample, amortised over every later query; `search` is one query against it, given as a range over the queries where they differ. All come from snakemake `benchmark:` files; they are comparable only when the run used one core (the default profile does).

| Tool | Sample | Step | Seconds | Peak RSS (MB) |
| --- | --- | --- | --- | --- |
| sourmash-protein | all4 | database prep | 213.34 | 161 |
| sourmash-protein | all4 | query prep | 1.71 | 122 |
| sourmash-protein | all4 | search | 3.44–3.46 | 200–202 |
| sourmash-protein | all4 | verdict | 0.01 | 94 |
| sourmash | all4 | database prep | 64.74 | 126 |
| sourmash | all4 | query prep | 1.68–1.70 | 122 |
| sourmash | all4 | search | 1.87–1.88 | 122 |
| sourmash | all4 | verdict | 0.01 | 94 |
| mash | all4 | database prep | 0.45 | 4 |
| mash | all4 | query prep | 0.46–0.47 | 4 |
| mash | all4 | search | 21.74–21.92 | 22 |
| mash | all4 | verdict | 0.01 | 94 |
| cmash | all4 | database prep | 490.81 | 666 |
| cmash | all4 | query prep | 1.15–1.26 | 100–102 |
| cmash | all4 | search | 1.89–1.90 | 734 |
| metagraph | all4 | database prep | 591.40 | 2940 |
| metagraph | all4 | query prep | 0.45–0.46 | 4 |
| metagraph | all4 | search | 1.00–1.11 | 17–360 |
| blastn | all4 | database prep | 102.13 | 118 |
| blastn | all4 | query prep | 0.46 | 4 |
| blastn | all4 | search | 2.14–2.55 | 223–254 |
| blastn | all4 | verdict | 0.01 | 94 |
| tblastx | all4 | database prep | 99.75 | 119 |
| tblastx | all4 | query prep | 0.46–0.47 | 4 |
| tblastx | all4 | search | 153.62–659.74 | 230–257 |
| tblastx | all4 | verdict | 0.01 | 94 |

Peak RSS is the `max_rss` column of the same files. It shows — where snakemake recorded 0, as it does on macOS, where psutil cannot read the resident set size of a child process.
