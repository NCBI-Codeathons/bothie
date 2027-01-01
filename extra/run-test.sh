#! /bin/bash
# Run every tool but cmash on the small test data set, from the repo root.
# (cmash's conda env cannot currently be built; see defaults.yml.)
set -x
set -e

cd "$(dirname "$0")/.."
snakemake sourmash sourmash_protein mash metagraph blastn tblastx \
    --configfile extra/test-config.yml

echo success!
