-- Pi PCB knowledge library, schema 1. Built by tools/build_database.py; do not edit the result by hand.
-- Lengths are in millimetres and values in SI units unless a column says otherwise.
-- Text in rule, guide, failure_case, source, example_* and standard_clause is quoted from its author:
-- keep the built database on this computer (see README.md in this folder).

PRAGMA foreign_keys = ON;

CREATE TABLE meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- Where the content comes from ---------------------------------------------------------------------

CREATE TABLE collection (
    id       TEXT PRIMARY KEY,          -- pcb-design-rules, untangler, ecss, pi-pcb
    title    TEXT NOT NULL,
    edition  TEXT NOT NULL,
    origin   TEXT NOT NULL,             -- file or address it was read from
    sha256   TEXT NOT NULL,             -- of the archive or document, empty for several files
    licence  TEXT NOT NULL,
    note     TEXT NOT NULL
);

-- Design rules --------------------------------------------------------------------------------------

CREATE TABLE task_group (
    id       INTEGER PRIMARY KEY,       -- order of the collection
    name     TEXT NOT NULL UNIQUE,
    name_fa  TEXT NOT NULL
);

CREATE TABLE guide (                     -- one design task, for example "Power budgets, trace sizing, vias"
    id         TEXT PRIMARY KEY,        -- 00 .. 183
    slug       TEXT NOT NULL UNIQUE,
    title      TEXT NOT NULL,
    title_fa   TEXT NOT NULL,           -- short Persian name of the target
    group_id   INTEGER NOT NULL REFERENCES task_group(id),
    level      TEXT NOT NULL,           -- the collection's level, L1 simple .. L4 dense or fast
    use_when   TEXT NOT NULL,
    inputs     TEXT NOT NULL,
    output     TEXT NOT NULL,
    check_fa   TEXT NOT NULL,           -- what to check, in Persian
    reference_documents TEXT NOT NULL,  -- the "Applicable references" line
    path       TEXT NOT NULL,
    sha256     TEXT NOT NULL,
    source_notes TEXT NOT NULL          -- books and courses the guide was studied from, when it says so
);

CREATE TABLE guide_term (                -- words that lead to a guide
    guide_id TEXT NOT NULL REFERENCES guide(id),
    term     TEXT NOT NULL,
    language TEXT NOT NULL CHECK (language IN ('en', 'fa')),
    kind     TEXT NOT NULL CHECK (kind IN ('keyword', 'phrase', 'hint')),
    PRIMARY KEY (guide_id, term, kind)
) WITHOUT ROWID;

CREATE TABLE guide_related (
    guide_id   TEXT NOT NULL REFERENCES guide(id),
    related_id TEXT NOT NULL REFERENCES guide(id),
    PRIMARY KEY (guide_id, related_id)
) WITHOUT ROWID;

CREATE TABLE rule (
    id           TEXT PRIMARY KEY,      -- P08, ZI04, ...
    guide_id     TEXT NOT NULL REFERENCES guide(id),   -- the guide that owns the rule
    position     INTEGER NOT NULL,      -- order inside that guide
    title        TEXT NOT NULL,
    body         TEXT NOT NULL,         -- Markdown with LaTeX formulas, as published
    body_plain   TEXT NOT NULL,         -- the same with formulas written as text, for search and reading
    typical_miss TEXT NOT NULL,         -- the "Typical miss" sentence, when there is one
    method_class TEXT NOT NULL,         -- Mandatory, Conditional, Recommended, ...
    severity     TEXT NOT NULL,         -- the collection's severity screen
    basis        TEXT NOT NULL,         -- how the collection supports it
    sha256       TEXT NOT NULL          -- canonical hash of the collection's rule index
);
CREATE INDEX rule_guide ON rule (guide_id, position);

CREATE TABLE rule_use (                  -- every guide that repeats a rule
    rule_id  TEXT NOT NULL REFERENCES rule(id),
    guide_id TEXT NOT NULL REFERENCES guide(id),
    PRIMARY KEY (rule_id, guide_id)
) WITHOUT ROWID;

CREATE TABLE rule_value (                -- every number with a unit in a rule, found by program
    rule_id    TEXT NOT NULL REFERENCES rule(id),
    position   INTEGER NOT NULL,
    quantity   TEXT NOT NULL,           -- length, voltage, current, ...
    bound      TEXT NOT NULL,           -- min, max, about, or empty when the text does not say
    low        REAL NOT NULL,           -- in base_unit
    high       REAL NOT NULL,           -- in base_unit; equal to low for a single figure
    base_unit  TEXT NOT NULL,           -- mm, V, A, ohm, ...
    unit       TEXT NOT NULL,           -- unit as written
    value_text TEXT NOT NULL,           -- figure as written
    context    TEXT NOT NULL,           -- the sentence
    status     TEXT NOT NULL,           -- stated | example | compared with a standard | recalculated
    reference  TEXT NOT NULL,           -- the clause or calculation behind the status
    PRIMARY KEY (rule_id, position)
) WITHOUT ROWID;
CREATE INDEX rule_value_quantity ON rule_value (quantity, low);

CREATE TABLE failure_case (
    id         TEXT PRIMARY KEY,        -- AP001 .. AP512
    rule_id    TEXT NOT NULL REFERENCES rule(id),
    guide_id   TEXT NOT NULL REFERENCES guide(id),
    risk       TEXT NOT NULL,           -- what goes wrong
    reason     TEXT NOT NULL,           -- why it matters, or the decision at risk
    challenge  TEXT NOT NULL,           -- what to inspect
    acceptance TEXT NOT NULL            -- evidence or correction that closes it
);
CREATE INDEX failure_case_rule ON failure_case (rule_id);

-- Evidence ------------------------------------------------------------------------------------------

CREATE TABLE source (
    id        INTEGER PRIMARY KEY,
    publisher TEXT NOT NULL,
    title     TEXT NOT NULL,
    url       TEXT NOT NULL UNIQUE,
    kind      TEXT NOT NULL,            -- Board, Guide, Spec, Study, ... when registered
    access    TEXT NOT NULL,            -- PDF with hash, Excerpt, CAD
    decision  TEXT NOT NULL             -- what the collection uses it for
);

CREATE TABLE rule_source (
    rule_id   TEXT NOT NULL REFERENCES rule(id),
    source_id INTEGER NOT NULL REFERENCES source(id),
    locator   TEXT NOT NULL,            -- page, table, section
    PRIMARY KEY (rule_id, source_id, locator)
) WITHOUT ROWID;

-- Standards -----------------------------------------------------------------------------------------

CREATE TABLE standard (
    code         TEXT PRIMARY KEY,      -- without the edition: IPC-2221, IEC 62368-1
    title        TEXT NOT NULL,
    publisher    TEXT NOT NULL,
    edition      TEXT NOT NULL,         -- the edition its publisher calls current; empty when not looked up
    published    TEXT NOT NULL,
    status       TEXT NOT NULL CHECK (status IN ('current', 'no longer maintained', 'superseded', 'withdrawn', 'obsolete', 'revoked', 'not looked up')),
    replaced_by  TEXT NOT NULL,
    stable_until TEXT NOT NULL,         -- IEC stability date
    access       TEXT NOT NULL,         -- free to read, sold
    url          TEXT NOT NULL,
    note         TEXT NOT NULL
);

CREATE TABLE guide_standard (            -- a standard that applies to a whole task
    guide_id      TEXT NOT NULL REFERENCES guide(id),
    standard_code TEXT NOT NULL REFERENCES standard(code),
    as_written    TEXT NOT NULL,
    basis         TEXT NOT NULL,        -- "applicable references of the guide" | "status list of the collection"
    PRIMARY KEY (guide_id, standard_code, basis)
) WITHOUT ROWID;

CREATE TABLE rule_standard (             -- a standard named by the rule or by its evidence
    rule_id       TEXT NOT NULL REFERENCES rule(id),
    standard_code TEXT NOT NULL REFERENCES standard(code),
    basis         TEXT NOT NULL,        -- "named in the rule" | "evidence of the rule"
    as_written    TEXT NOT NULL,
    cited_edition TEXT NOT NULL,        -- empty for an undated reference
    edition_state TEXT NOT NULL,        -- current edition | other edition | undated | not maintained | replaced | not looked up
    PRIMARY KEY (rule_id, standard_code, basis)
) WITHOUT ROWID;

CREATE TABLE standard_clause (           -- numbered requirements of standards that are free to read
    id            TEXT PRIMARY KEY,     -- ECSS-Q-ST-70-12_1200041
    standard_code TEXT NOT NULL REFERENCES standard(code),
    clause        TEXT NOT NULL,
    letter        TEXT NOT NULL,
    heading       TEXT NOT NULL,
    kind          TEXT NOT NULL,        -- requirement, table, figure, deleted
    modality      TEXT NOT NULL,        -- shall, should, may
    page          INTEGER NOT NULL,
    text          TEXT NOT NULL
);
CREATE INDEX standard_clause_place ON standard_clause (standard_code, clause);

CREATE TABLE alignment (                 -- statements of the collections compared with the standard itself
    id               INTEGER PRIMARY KEY,
    subject_kind     TEXT NOT NULL CHECK (subject_kind IN ('rule', 'calculator')),
    subject          TEXT NOT NULL,
    standard_code    TEXT NOT NULL REFERENCES standard(code),
    edition          TEXT NOT NULL,
    clause           TEXT NOT NULL,
    topic_en         TEXT NOT NULL,
    topic_fa         TEXT NOT NULL,
    collection_says  TEXT NOT NULL,
    standard_says    TEXT NOT NULL,
    result           TEXT NOT NULL,     -- agrees | agrees, condition left out | differs: ... | not checked
    access           TEXT NOT NULL,     -- how the standard was read
    url              TEXT NOT NULL,
    note_en          TEXT NOT NULL,
    note_fa          TEXT NOT NULL,
    checked_on       TEXT NOT NULL
);

CREATE TABLE alignment_clause (
    alignment_id INTEGER NOT NULL REFERENCES alignment(id),
    clause_id    TEXT NOT NULL REFERENCES standard_clause(id),
    PRIMARY KEY (alignment_id, clause_id)
) WITHOUT ROWID;

CREATE TABLE recalculation (             -- worked numbers of rules, computed again
    id         INTEGER PRIMARY KEY,
    rule_id    TEXT NOT NULL REFERENCES rule(id),
    description TEXT NOT NULL,
    stated     REAL NOT NULL,
    computed   REAL NOT NULL,
    unit       TEXT NOT NULL,
    expression TEXT NOT NULL,
    deviation_percent REAL NOT NULL,
    result     TEXT NOT NULL            -- agrees | differs
);

-- Calculators and example material of the collection ------------------------------------------------

CREATE TABLE calculator (
    name           TEXT PRIMARY KEY,
    scope          TEXT NOT NULL,
    equation       TEXT NOT NULL,       -- LaTeX
    example_input  TEXT NOT NULL,       -- JSON
    example_result TEXT NOT NULL        -- JSON, computed while building
);

CREATE TABLE guide_calculator (
    guide_id   TEXT NOT NULL REFERENCES guide(id),
    calculator TEXT NOT NULL REFERENCES calculator(name),
    PRIMARY KEY (guide_id, calculator)
) WITHOUT ROWID;

CREATE TABLE example_board (             -- published boards the collection examined
    id         TEXT PRIMARY KEY,        -- CAD001 ..
    guide_id   TEXT NOT NULL REFERENCES guide(id),
    repository TEXT NOT NULL,
    commit_id  TEXT NOT NULL,
    board_url  TEXT NOT NULL,
    schematic_url TEXT NOT NULL,
    net        TEXT NOT NULL,
    vias       INTEGER,
    widths_mm  TEXT NOT NULL,           -- JSON list
    drills_mm  TEXT NOT NULL,           -- JSON list
    question   TEXT NOT NULL
);

CREATE TABLE example_footprint (         -- KiCad library footprints the collection measured
    url        TEXT PRIMARY KEY,
    library    TEXT NOT NULL,
    pads       INTEGER NOT NULL,
    terminals  INTEGER NOT NULL,
    smallest_side_mm REAL,
    shapes     TEXT NOT NULL,           -- JSON
    types      TEXT NOT NULL            -- JSON
);

CREATE TABLE evaluation_case (           -- synthetic questions for testing an assistant
    id        TEXT PRIMARY KEY,
    kind      TEXT NOT NULL,            -- decision, routing, brief
    guide_ids TEXT NOT NULL,            -- JSON list
    rule_id   TEXT NOT NULL,
    question  TEXT NOT NULL,            -- JSON input or the brief itself
    expected  TEXT NOT NULL
);

-- Untangler -----------------------------------------------------------------------------------------

CREATE TABLE tool_feature (
    id        TEXT PRIMARY KEY,
    area      TEXT NOT NULL,
    name_en   TEXT NOT NULL,
    name_fa   TEXT NOT NULL,
    what      TEXT NOT NULL,
    reference TEXT NOT NULL,
    in_pi_pcb TEXT NOT NULL,            -- yes, partly, no
    note      TEXT NOT NULL
);

CREATE TABLE tool_command (              -- commands of its control channel
    name          TEXT PRIMARY KEY,
    changes_design INTEGER NOT NULL,
    arguments     TEXT NOT NULL,        -- JSON list
    help          TEXT NOT NULL
);

CREATE TABLE tool_default (
    name  TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    unit  TEXT NOT NULL,
    note  TEXT NOT NULL
);

CREATE TABLE routing_metric (
    id         TEXT PRIMARY KEY,
    category   TEXT NOT NULL,
    name_en    TEXT NOT NULL,
    name_fa    TEXT NOT NULL,
    definition TEXT NOT NULL,
    use        TEXT NOT NULL,
    in_pi_pcb  TEXT NOT NULL,           -- yes, partly, no, KiCad DRC
    place      TEXT NOT NULL,           -- function or check that measures it
    literature TEXT NOT NULL
);

-- What Pi PCB checks by itself ----------------------------------------------------------------------

CREATE TABLE board_check (
    id       TEXT PRIMARY KEY,          -- FAB-01 ..
    category TEXT NOT NULL,
    severity TEXT NOT NULL,
    title_en TEXT NOT NULL,
    title_fa TEXT NOT NULL,
    why_en   TEXT NOT NULL,
    why_fa   TEXT NOT NULL,
    fix_en   TEXT NOT NULL,
    fix_fa   TEXT NOT NULL
);

CREATE TABLE check_rule (
    check_id TEXT NOT NULL REFERENCES board_check(id),
    rule_id  TEXT NOT NULL REFERENCES rule(id),
    PRIMARY KEY (check_id, rule_id)
) WITHOUT ROWID;

CREATE TABLE design_limit (
    key      TEXT PRIMARY KEY,
    quantity TEXT NOT NULL,
    unit     TEXT NOT NULL,
    data     TEXT NOT NULL,             -- JSON with the figures
    document TEXT NOT NULL,
    edition  TEXT NOT NULL,
    locator  TEXT NOT NULL,
    access   TEXT NOT NULL,             -- primary, secondary or engineering
    url      TEXT NOT NULL
);

CREATE TABLE check_limit (
    check_id  TEXT NOT NULL REFERENCES board_check(id),
    limit_key TEXT NOT NULL REFERENCES design_limit(key),
    PRIMARY KEY (check_id, limit_key)
) WITHOUT ROWID;

CREATE TABLE manufacturer (
    key     TEXT PRIMARY KEY,
    name    TEXT NOT NULL,
    kind    TEXT NOT NULL,              -- manufacturer, standard, envelope
    layers_min INTEGER NOT NULL,
    layers_max INTEGER NOT NULL,
    source  TEXT NOT NULL,
    read_on TEXT NOT NULL
);

CREATE TABLE manufacturer_limit (
    manufacturer TEXT NOT NULL REFERENCES manufacturer(key),
    quantity     TEXT NOT NULL,         -- track, space, via_drill, ...
    condition    TEXT NOT NULL,         -- copper thickness, or empty
    value_mm     REAL NOT NULL,         -- aspect_ratio is a plain number
    PRIMARY KEY (manufacturer, quantity, condition)
) WITHOUT ROWID;

-- Views ---------------------------------------------------------------------------------------------

CREATE VIEW v_rule AS
SELECT r.id, r.title, r.body, r.body_plain, r.typical_miss, r.method_class, r.severity, r.basis,
       r.guide_id, g.title AS guide_title, g.title_fa AS guide_title_fa, t.name AS group_name, t.name_fa AS group_name_fa, g.path
FROM rule r JOIN guide g ON g.id = r.guide_id JOIN task_group t ON t.id = g.group_id;

CREATE VIEW v_rule_standard AS           -- every standard that touches a rule, from the closest link to the widest
SELECT rule_id, standard_code, basis, cited_edition, edition_state FROM rule_standard
UNION ALL
SELECT r.id, gs.standard_code, 'applies to the task', '', ''
FROM rule r JOIN guide_standard gs ON gs.guide_id = r.guide_id
WHERE NOT EXISTS (SELECT 1 FROM rule_standard rs WHERE rs.rule_id = r.id AND rs.standard_code = gs.standard_code)
GROUP BY r.id, gs.standard_code;

CREATE VIEW v_outdated_reference AS      -- references to documents that are replaced, withdrawn or no longer maintained
SELECT 'rule' AS kind, rs.rule_id AS id, r.title, rs.as_written, s.code, s.status, s.replaced_by
FROM rule_standard rs JOIN rule r ON r.id = rs.rule_id JOIN standard s ON s.code = rs.standard_code
WHERE s.status NOT IN ('current', 'not looked up')
UNION ALL
SELECT 'guide', gs.guide_id, g.title, gs.as_written, s.code, s.status, s.replaced_by
FROM guide_standard gs JOIN guide g ON g.id = gs.guide_id JOIN standard s ON s.code = gs.standard_code
WHERE s.status NOT IN ('current', 'not looked up') AND gs.basis = 'applicable references of the guide';

CREATE VIEW v_coverage AS                -- how far each group of rules is covered
SELECT t.name AS group_name, t.name_fa AS group_name_fa,
       COUNT(*) AS rules,
       SUM(EXISTS (SELECT 1 FROM check_rule c WHERE c.rule_id = r.id)) AS with_automatic_check,
       SUM(EXISTS (SELECT 1 FROM rule_standard s WHERE s.rule_id = r.id)) AS naming_a_standard,
       SUM(EXISTS (SELECT 1 FROM v_rule_standard s WHERE s.rule_id = r.id)) AS under_a_standard,
       SUM(EXISTS (SELECT 1 FROM rule_source s WHERE s.rule_id = r.id)) AS with_source,
       SUM(EXISTS (SELECT 1 FROM failure_case f WHERE f.rule_id = r.id)) AS with_failure_case,
       SUM(EXISTS (SELECT 1 FROM rule_value v WHERE v.rule_id = r.id)) AS with_figures
FROM rule r JOIN guide g ON g.id = r.guide_id JOIN task_group t ON t.id = g.group_id
GROUP BY t.id ORDER BY t.id;

-- Full-text search in English and Persian -----------------------------------------------------------

CREATE VIRTUAL TABLE library_search USING fts5 (
    kind UNINDEXED,                     -- check, rule, guide, failure_case, standard, clause, metric, source
    ref UNINDEXED,
    title,
    body,
    tokenize = 'porter unicode61 remove_diacritics 2'
);
