# bothie -- every tool, one table

Every tool against every query, for sample(s) all4. `What the tool reported` is each tool's own measure; `RESULT` is the verdict its `do_query` rule wrote, and `right?` compares that verdict to what the control should produce.

## microcystin_BGC — positive

microcystin synthetase (mcy) cluster of Microcystis aeruginosa PCC 7806, GenBank AF183408.1, downloaded by fetch-data.py

| Tool | Sample | Measure | What the tool reported | RESULT | right? |
| --- | --- | --- | --- | --- | --- |
| `sourmash-protein` | all4 | containment | 67.57% of query k-mers | found | yes |
| `sourmash` | all4 | containment | 55.74% of query k-mers | found | yes |
| `mash` | all4 | screen identity | 98.32% identity, 592/1000 hashes, p=0 | found | yes |
| `cmash` | all4 | containment index | 70.00% of query hashes, 350 shared | found | yes |
| `metagraph` | all4 | labels matched | all4.fa matched | found | yes |
| `blastn` | all4 | local alignments (bitscore >= 50) | 500 of 500; 27.3% of query covered | found | yes |
| `tblastx` | all4 | local alignments (bitscore >= 50) | 3,135 of 3,978; 37.4% of query covered | found | yes |

## sars_cov2 — negative (biological)

SARS-CoV-2, NC_045512.2 -- a real genome, with real sequence complexity, that has no business being in estuarine water

| Tool | Sample | Measure | What the tool reported | RESULT | right? |
| --- | --- | --- | --- | --- | --- |
| `sourmash-protein` | all4 | containment | 0.35% of query k-mers | found | NO |
| `sourmash` | all4 | containment | 0.00% of query k-mers | not found | yes |
| `mash` | all4 | screen identity | 80.03% identity, 1/1000 hashes, p=6.0687e-08 | found | NO |
| `cmash` | all4 | containment index | no hit | not found | yes |
| `metagraph` | all4 | labels matched | none | not found | yes |
| `blastn` | all4 | local alignments (bitscore >= 50) | 0 of 0; 0.0% of query | not found | yes |
| `tblastx` | all4 | local alignments (bitscore >= 50) | 2 of 620; 0.4% of query covered | found | NO |

## random_10kb — negative (technical)

10 kb of random sequence -- nothing should match it at all

| Tool | Sample | Measure | What the tool reported | RESULT | right? |
| --- | --- | --- | --- | --- | --- |
| `sourmash-protein` | all4 | containment | 0.00% of query k-mers | not found | yes |
| `sourmash` | all4 | containment | 0.00% of query k-mers | not found | yes |
| `mash` | all4 | screen identity | no hit | not found | yes |
| `cmash` | all4 | containment index | no hit | not found | yes |
| `metagraph` | all4 | labels matched | none | not found | yes |
| `blastn` | all4 | local alignments (bitscore >= 50) | 0 of 0; 0.0% of query | not found | yes |
| `tblastx` | all4 | local alignments (bitscore >= 50) | 0 of 428; 0.0% of query covered | not found | yes |

## Verdicts that are wrong

| Tool | Sample | Query | Role | What the tool reported | RESULT said | should be |
| --- | --- | --- | --- | --- | --- | --- |
| `sourmash-protein` | all4 | sars_cov2 | negative (biological) | 0.35% of query k-mers | found | not found |
| `mash` | all4 | sars_cov2 | negative (biological) | 80.03% identity, 1/1000 hashes, p=6.0687e-08 | found | not found |
| `tblastx` | all4 | sars_cov2 | negative (biological) | 2 of 620; 0.4% of query covered | found | not found |

In each case the measurement itself is fine and the decision rule is what fails. Read the measurement column, not `RESULT`.
