# colharmonize

Public gene expression studies often record the same information under
different column names, which makes their samples hard to combine.
colharmonize works out which columns mean the same thing, links them to a
standard ontology, and builds one table with a row for every sample.

## Example

Four rheumatoid arthritis studies from
[GEO](https://www.ncbi.nlm.nih.gov/geo/), 105 samples in all, describe tissue
and disease in different ways:

| | What the studies wrote | In the combined table |
|---|---|---|
| **Disease status**, column names | `diagnosis`, `disease`, `clinical status` | one disease status column |
| **Disease status**, healthy samples | "normal control" | "healthy control" |
| **Tissue**, values | "synovial tissue", "synovial biopsies", "synovial membrane" | "synovium" |

The original values are kept alongside the standardized ones, so every change
can be checked. A run like this takes about 4 minutes to reach the review
step, where a person accepts or edits the results.

## Results

Tested once on 16 studies set aside in advance (1,623 samples; breast cancer,
inflammatory bowel disease, type 2 diabetes and sepsis):

| Method | Precision | Recall | F1 |
|---|---|---|---|
| **colharmonize** | **100%** | **70.9%** | **83.0%** |
| Matching identical column names | 99.0% | 36.9% | 53.8% |
| MetaMend's built-in suggestions | 98.8% | 29.9% | 45.8% |

It never combined columns that should have stayed apart, but it missed some
that belonged together. Its main ontology term was right for 71.5% of columns,
which is why a person reviews the results. Claude drafted the answer key and
the author reviewed it; an independent check hasn't been done yet. See the
[full results](eval/sealed/RESULTS.md), including what didn't work.

## Quick start

You need [uv](https://docs.astral.sh/uv/) and
[Claude Code](https://code.claude.com/docs/en/setup), signed in.

```bash
uv tool install --python 3.13 git+https://github.com/clars32/colharmonize.git
colharmonize setup
```

Then open Claude Code in an empty folder and list the studies to combine:

```
/colharmonize:harmonize GSE77298 GSE55457 GSE36700 GSE153015
```

See the [installation guide](docs/INSTALL.md) for requirements and details.

## About

Built by Carter Larsen in Dr. Stephen Piccolo's lab at Brigham Young
University, using Claude Code. It reads studies with
[MetaMend](https://pypi.org/project/metamend/), created by Preston Raab.

## License

The code is under the [MIT License](LICENSE). Mapping files (SSSOM) that this
project publishes are under
[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Your own runs
are yours to license: `colharmonize publish --license URL` records your choice,
and without it the file says the license is unspecified. Data from GEO and the
ontology keep their own terms.

---

# Technical details

For every (dataset, column), colharmonize decides two things:

- **which harmonized variable the column belongs to.** Columns that can be
  stacked into one column of a pooled table without losing meaning share a
  variable.
- **what the variable means in the ontology.** That is a primary term with a
  match type (exact, broad, indicator or none), plus qualifiers: subject,
  object, reference event, method and unit.

The judgment steps run through Claude Code subagents. The package itself never
calls a model. It writes task files, validates the answers, and records every
decision with its provenance.

## How a run goes

In Claude Code with the plugin installed, `/harmonize <workspace> <sources...>`
runs every stage. The only human step is review.

| Stage | Command | Who judges |
|---|---|---|
| Ingest | `colharmonize ingest` | MetaMend parses and profiles (offline by default) |
| Preprocess | `colharmonize preprocess` | MetaMend, offline and with no model: concept candidates, merge suggestions, units, kept as evidence |
| Repair | `tasks write repair`, then `repair apply` | One subagent run: variables hidden in titles, columns that encode two things |
| Candidates | `colharmonize candidates` | Code: exact match, two embedding models, values-to-category, ZOOMA/OLS4 cache |
| Annotate | `tasks write annotate` (runs 1 and 2), then `annotate apply` | Two independent subagent runs, one answer per column |
| Reconcile | `tasks write reconcile` (runs 1 and 2), then `reconcile apply` | Two independent subagent runs: related columns side by side, partitioned into variables |
| Score | `colharmonize score` | Code: run agreement and checks set each column's review tier |
| Review | `review page`, then `review apply EXPORT` | A person, on a local HTML page |
| Publish | `colharmonize publish` | Code: the pooled sample table (`pooled_samples.tsv`, and `pooled_values.tsv` with raw values), plus `variables.tsv`, `columns.tsv` and `mappings.sssom.tsv`; review overlay applied last |
| Registry | `registry use` before reconcile, `registry add` after review | Code: carries reviewed variables to later runs |
| MetaMend write-back | `metamend propose` | Code: each published characteristic column becomes a MetaMend provider proposal, pending MetaMend's own review |

Every identifier is validated against the pinned ontology file, never a live
service. Answers are checked against a content hash of the batch they answer,
so stale or misfiled answers are refused.

## colharmonize and MetaMend are separate tools

[MetaMend](https://pypi.org/project/metamend/) prepares the data;
colharmonize decides what the columns mean and which ones pool. Each must stay
useful on its own.

| | MetaMend | colharmonize |
|---|---|---|
| Purpose | Turn GEO series and local tables into profiled, reviewable, exportable cohort projects | Decide which columns pool across datasets and what they mean in the ontology |
| Owns | SOFT/table parsing, profiling (types, units, missingness, reference events), unit normalization, lexical retrieval, the concept-decision data model, review packets, project export and replay | Claude task files and the Claude Code plugin, property-space retrieval (embeddings, ZOOMA, OLS4), annotation, cross-dataset reconciliation, scoring, the persistent variable registry, SSSOM/TSV export, evaluation |
| Models | Optional, local and loopback-only (Ollama), off unless a model is configured. colharmonize ingests with it off | Claude, via Claude Code subagents |
| Knows about the other | No | Reads MetaMend projects through `metamend.project.ProjectClient`; writes back only through MetaMend's public operations (`project concepts`, `project transformations` provider proposals, review packets) |

**Overlap since MetaMend 0.0.7.** With a local model configured, MetaMend's
categorical inference proposes cross-study variables with value recodes. That
is the decision colharmonize's reconcile stage makes with Claude. They differ:
- MetaMend's is opt-in, runs once, and handles unitless fields with at most 32
  categories.
- MetaMend treats co-occurring fields as evidence; colharmonize refuses to pool
  them.

Settled by the owners (decisions log 1.6): colharmonize stays separate and
takes any help MetaMend offers, as preprocessing. MetaMend's output is evidence
for colharmonize's stages. It never replaces their decisions.

**Where a change belongs.** Would it help a MetaMend user who never runs Claude?
Then it goes to MetaMend as a pull request: a parser fix, better unit detection,
ID validation, a richer concept-relation model. Does it need Claude, agreement
between independent runs, or memory across projects? Then it belongs here. colharmonize never edits
MetaMend's files or databases directly, and nothing in MetaMend depends on
colharmonize.

## Layout

| Path | Contents |
|---|---|
| `src/colharmonize/` | The package. `ontology.py` holds the pinned release and validator, `metamend_bridge.py` the only MetaMend imports, `detect.py` value-shape hints, and `cli.py` the `colharmonize` command |
| `tests/` | pytest suite: regression cases from iteration 2 and contract tests for the MetaMend boundary |
| `plugin/` | The Claude Code plugin: the `/harmonize` skill and the repairer, annotator and reconciler agents |
| `docs/` | The decisions log and proposed MetaMend changes |
| `eval/` | Sealed evaluation corpora, gold standards and how they were selected. Self-contained so it can move to `geomend-research`. |
| `work/` | Run workspaces and scratch projects (git-ignored; a MetaMend project is ~1.5 GB) |

## Development setup

To use colharmonize on your own datasets, follow the
[installation guide](docs/INSTALL.md). These steps set up this repository for
development.

```bash
/opt/anaconda3/bin/conda create -p ./.venv --override-channels -c conda-forge python=3.13
./.venv/bin/python -m pip install -e ".[dev]"
./.venv/bin/python -m pytest
./.venv/bin/colharmonize ontology fetch --tag v3.94.0 --out work/ontology/efo-v3.94.0
```

MetaMend requires Python 3.13. The pinned ontology directory and the store are
regenerable and kept under `work/`. `colharmonize status --workspace DIR`
shows how far a workspace has got.

`candidates` caches embeddings and ZOOMA/OLS4 answers per user, in
`~/.cache/colharmonize`. The recorded runs used `work/cache`, and a run
without `--remote` still reads the remote answers its cache holds, so pass
`--cache work/cache` to reproduce their candidates.

## Status

Iteration 3, in progress. The Down syndrome corpus from iteration 2
(`../efo-column-mapping`) is the tuning set. A 16-series corpus in four other
disease areas is sealed for a single final measurement.

On the sealed corpus (16 series, 137 gold columns, measured once), pooling
precision is 100%, recall 70.9% and F1 83.0%. The baselines score 53.8%
(identical names) and 45.8% (MetaMend's `propose()`). Primary-term accuracy is
71.5%. Full results, including what didn't generalize, are in
`eval/sealed/RESULTS.md`.

On the tuning set (13 series, 84 columns), pooling F1 is 82.6%, against 67.7%
for iteration 2.
