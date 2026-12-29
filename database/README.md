# The knowledge library

`pcb_knowledge.sqlite` gathers the two collections this project studied, the free ECSS standards and
Pi PCB's own checks in one SQLite file with full-text search in English and Persian.

**Local only.** PCB-Design-Rules and Untangler were downloaded without a licence. Their text is in
this file for study on this computer; do not publish the file, the `export/` folder or the `sources/`
folder unless their authors grant a licence. The ECSS standards are free to download from ecss.nl but
remain copyrighted. The KiCad package contains none of this (`tools/build_package.py` checks it).

## Build

```
"C:\Program Files\KiCad\10.0\bin\python.exe" tools\build_database.py
```

It reads `sources/PCB-Design-Rules-main`, `sources/untangler-main`, `sources/standards/*-clauses.json`
(made from the ECSS PDFs by `tools/extract_ecss.py`), `database/curated/*.json` and
`src/pi_pcb/data/*.json`, checks references and counts, and writes the library, the exports and
`standards-alignment.md`. About 10 seconds, standard library only.

| Source | Version | What was taken |
|---|---|---|
| PCB-Design-Rules | edition 24 | 184 task guides, 2001 rules, rule index, 512 failure cases, source register and evidence tables, status of standards, 100 calculators, vocabulary, example boards and footprints, test cases |
| Untangler | main branch | its features, control commands and default values, and its proposed routing measures (described in this project's words in `curated/untangler.json`) |
| ECSS-Q-ST-70-12C Rev.1 | 30 April 2025 | 594 numbered entries: requirements, tables, figures |
| ECSS-Q-ST-30-11C Rev.2 | 23 June 2021 | 219 numbered entries of the derating standard |
| Pi PCB | this repository | 51 checks, 30 limits with sources, 9 manufacturer profiles |

## Tables

| Table | Rows | Content |
|---|---|---|
| `task_group`, `guide` | 23, 184 | design tasks with use, inputs, output, Persian name, applicable documents |
| `guide_term`, `guide_related` | 3290, 546 | English and Persian words that lead to a task; related tasks |
| `rule`, `rule_use` | 2001, 2368 | rules with text, plain text (formulas written out), typical miss, method class, severity; every guide that repeats a rule |
| `rule_value` | 959 | every figure with a unit in a rule, converted to a base unit, with its bound (min, max, about) and status: stated, example, compared with a standard, recalculated |
| `failure_case` | 512 | fault, why it matters, what to inspect, what closes it |
| `source`, `rule_source` | 379, 1027 | publisher documents and the rules they support, with page or table |
| `standard` | 178 | code, title, publisher, current edition and date, status (current, no longer maintained, superseded, withdrawn, obsolete, revoked), replacement, IEC stability date, free or sold |
| `guide_standard`, `rule_standard` | 293, 219 | which task or rule names which standard, with the edition cited and how it relates to the current one |
| `standard_clause` | 813 | numbered ECSS requirements with clause, letter, shall/should/may and page |
| `alignment`, `alignment_clause` | 30, 31 | statements of the collections compared with the standard itself, and the clauses read |
| `recalculation` | 78 | worked numbers of rules computed again (all agree within rounding) |
| `calculator`, `guide_calculator` | 100, 178 | the collection's calculators with their scope, equation and worked example |
| `example_board`, `example_footprint`, `evaluation_case` | 520, 800, 1900 | public boards and KiCad footprints the collection examined; questions to test an assistant |
| `tool_feature`, `tool_command`, `tool_default`, `routing_metric` | 12, 31, 10, 15 | Untangler, and whether Pi PCB does the same |
| `board_check`, `check_rule`, `design_limit`, `check_limit` | 51, 122, 30, 30 | Pi PCB's checks, the rules they relate to and their limits |
| `manufacturer`, `manufacturer_limit` | 9, 163 | manufacturer profiles and their figures |
| `library_search` | | full-text index over rules, guides, failure cases, standards, clauses, sources, checks and metrics |

Views: `v_rule` (a rule with its task and group), `v_rule_standard` (every standard that touches a
rule), `v_outdated_reference` (references to documents no longer current), `v_coverage` (per group:
rules with a standard, a source, a failure case, figures, an automatic check).

## Examples

```sql
-- what a rule says, where it comes from and whether it was checked
SELECT id, title, body_plain FROM v_rule WHERE id = 'P12';
SELECT standard_code, clause, result, note_en FROM alignment WHERE subject = 'P12';

-- every spacing figure above 1 mm with its sentence
SELECT rule_id, value_text, context FROM rule_value WHERE quantity = 'length' AND low > 1 AND context LIKE '%spacing%';

-- search in Persian
SELECT kind, ref, title FROM library_search WHERE library_search MATCH '"آنتن"' LIMIT 10;
```

From Python, `pi_pcb.knowledge.search()`, `rule()`, `standard()` and `clause()` use the library when it
is found in `database/` (or at `PI_PCB_LIBRARY`).

## Exports

`export/*.jsonl` holds one file per table for other programs; `export/*.csv` (UTF-8 with BOM, for
Excel) the tables people read: rules, standards, alignment, recalculation, figures, failure cases,
outdated references, coverage, checks, limits and manufacturers. `schema.sql` defines everything.
