# specrot

[![ci](https://github.com/shiran-yu/specrot/actions/workflows/ci.yml/badge.svg)](https://github.com/shiran-yu/specrot/actions/workflows/ci.yml)

**Award:** Honorable Mention, [Relate by Neo4j Hackathon](https://relate.devpost.com/) (December 2026; 700+ projects
entered). Devpost entry: [devpost.com/software/specrot](https://devpost.com/software/specrot).

Find the obsolete RFCs your code still cites. specrot puts every IETF RFC and how they relate into one
Relate graph file, so a developer, a CI job or a coding agent can ask "is this still the spec, and
if not, what replaced it?"

**Demo video (1:46):** https://youtu.be/6YXWmBQ5X_4

**Try it:** [live explorer](https://shiran-yu.github.io/specrot/) (Relate WASM in the browser, no install;
[paste your own code](https://shiran-yu.github.io/specrot/#scan) and it is written into the graph and walked) ·
`git clone https://github.com/shiran-yu/specrot && cd specrot && uv run specrot check 2616` (the graph ships
in the repo) · **Evidence:** 1,603 of 8,034 RFC citations in 26 major codebases point at obsolete RFCs
([below](#use-case), method in [EVIDENCE.md](EVIDENCE.md)); Relate's own source cites RFC 4122, replaced by
RFC 9562 in 2024, in 6 places, among them the Cypher `uuid()` docs ([relate#994](https://github.com/relatedb/relate/issues/994)).

```console
$ uv run specrot check 8446
✗ OBSOLETE  RFC8446  The Transport Layer Security (TLS) Protocol Version 1.3  (2018-08, Proposed Standard)
├── replaced by (OBSOLETES chains to documents still in force)
│   └── RFC8446 → RFC9846  The Transport Layer Security (TLS) Protocol Version 1.3  (new edition of the same specification)
└── 11 verified technical errata  https://www.rfc-editor.org/errata/rfc8446
```

[![The live explorer: RFC 2616, obsolete, and the chains to RFC 9110, 9111 and 9112 that replace it](docs/img/check-2616.png)](https://shiran-yu.github.io/specrot/#rfc=2616)

## Use case

Protocol code is full of comments like `// see RFC 7230, section 3.3.2`. RFCs are never edited
after publication; they are *obsoleted* or *updated* by later RFCs. HTTP/1.1 has been rewritten
twice since RFC 2616 (RFC 7230–7235 in 2014, RFC 9110–9112 in 2022), TLS 1.3's own RFC 8446 was
replaced by RFC 9846 in July 2026, and OAuth 2.0 (RFC 6749) is amended by a security best practice
(RFC 9700) that rules out parts of it, such as the implicit grant (`specrot check 6749` lists it under
"updated by"). A citation that was right when it was written quietly
starts pointing a reader, a reviewer or an AI coding agent at the wrong text.

**Who benefits:** maintainers of protocol libraries (HTTP clients and servers, TLS stacks, DNS,
mail, OAuth/JWT), security reviewers checking that an implementation follows the current spec,
and coding agents, whose training data predates recent replacements.

Every verdict comes from the IETF's own records (the RFC Editor index and the Datatracker), never inferred
from prose: an RFC is obsolete only when the RFC Editor recorded what obsoletes it, and specrot shows the chain.

**Evidence in short** ([EVIDENCE.md](EVIDENCE.md) has the method, the caveats and the scripts):

| Question | Answer |
|---|---|
| Does real code cite obsolete RFCs? | **1,603 of 8,034** RFC citations in 26 major codebases (20%), in 24 of the 26 (25 repositories: Go's `net` and `crypto` are counted apart) |
| Are they worth fixing? | About half, by model labels (no human labels): two models labelling 100 of them agree on 49; they call 34 and 42 deliberate references, 8 and 5 scanner errors, and disagree on 22 |
| Do maintainers fix them? | Yes, by hand: 17 merged PRs replaced 106 obsolete citations; `fix` proposes 50 of those edits, 47 with the maintainers' RFC (rules refined on these PRs, each change tested; it would also edit 49 lines they left: [details](scripts/maintainer_eval/RESULTS.md)) |
| Do coding agents get it right? | Asked which RFC is current for 34 protocols, with no tools Claude Haiku 5.5 names an obsolete one 22 times in 102 answers and Sonnet 5.5 6 times; with the specrot MCP server, never. Asked where 40 cited sections live now (the RFC index has no sections), 240 answers each: 240 right with specrot, 215 with a placebo that gives the index's one-hop "obsoleted by", 193 with no tools; most of the gap is TLS 1.3's renumbered sections ([details](EVIDENCE.md)) |
| Does Relate's own code? | Yes: at commit `c3949f4` it cites RFC 4122 (replaced by RFC 9562 in 2024) in 6 places, among them the Cypher `uuid()` docs and the UUIDv7 generator, and RFC 7235 in 3 ([details](EVIDENCE.md)) |
| Upstream | Merged: [hyper#4290](https://github.com/hyperium/hyper/pull/4290) (2026-11-30), 11 comment lines exactly as `specrot fix` wrote them. Open: [nginx#2051](https://github.com/nginx/nginx/pull/2051), [httpx#3874](https://github.com/encode/httpx/pull/3874); issue [relate#994](https://github.com/relatedb/relate/issues/994) with the fix for Relate's own citations |

**Which relationships matter:**

| Question | Graph walk |
|---|---|
| What replaced this RFC? | follow `OBSOLETES` backwards, any length, to documents nobody obsoletes (`2616 → 7230 → 9112`); each edge has a `kind`: new *edition*, newer protocol *version*, *split* into several documents, or *retired* by a deprecation notice |
| Is it still in force but changed? | `UPDATES` from documents still in force; titles saying *Deprecating/Prohibiting* are flagged; verified technical `Erratum` nodes |
| What must I read to implement it? | `NORMATIVE_REF` closure, references to `BCP`/`STD` series resolved to member RFCs, obsolete targets swapped for replacements |
| Who is affected if it changes? | `NORMATIVE_REF` backwards from documents still in force |
| Where does section 6.5.1 of RFC 7231 live now? | `(:Section)-[:CONTINUES_AS]->+(:Section)` to a section of a document still in force: §6.5.1 *400 Bad Request* → RFC 9110 §15.5.1; 2616 §14.20 → 7231 → 9110 §10.1.1 |
| Which projects still cite it? | `(:Project)-[:HAS_FILE]->(:File)-[:CITES]->(:RFC)` |

## Why a graph, not a table

The RFC index already lists each RFC's "obsoleted by", one hop. Used alone, that field would send **341** of the
1,603 obsolete citations (**21%**, 31 RFCs) to at least one document that is itself obsolete: RFC 2616 to RFC 7230-7235
(replaced in 2022), RFC 822 to RFC 2822 (replaced by RFC 5322). The index has no sections at all; the 224 cited
sections with a home in force come from `CONTINUES_AS` between headings. Measured by
[`scripts/facts.py`](scripts/facts.py) (`one_hop` in [`facts.json`](facts.json)); a one-hop target that is an
older protocol version still in use, such as TLS 1.2's RFC 8422, does not count as wrong.

Every answer specrot gives is a walk of unknown length across several kinds of node, which a lookup table
cannot hold and SQL needs a recursive CTE plus a join per hop for:

[![The blast-radius query running in the browser's Cypher tab, 13 replaced documents with projects and citations](docs/img/blast-radius.png)](https://shiran-yu.github.io/specrot/#cypher)

```cypher
// Blast radius of a new RFC: every document it replaces, any number of hops back, still cited in the projects
MATCH (:RFC {id: 'RFC9110'})-[:OBSOLETES]->+(old:RFC)
WITH DISTINCT old  // an RFC reached by several OBSOLETES paths counts once
MATCH (old)<-[c:CITES]-(:File)<-[:HAS_FILE]-(p:Project) WHERE size(c.readerLines) > 0
RETURN count(DISTINCT old) AS replaced, count(DISTINCT p) AS projects, sum(size(c.readerLines)) AS citations
```

RFC 9110 (HTTP Semantics, 2022) replaces 15 documents through chains such as 2616 → 7231 → 9110; 13 of them are
still cited, **558** times in **20** of the 26 projects (reader-facing citations: tests and identifiers left
out). The same query for TLS 1.3's new RFC 9846 (July 2026) gives 358 citations in 8 projects, older TLS
versions included. One edge type answers "what replaced it",
another "which section", a third "who cites it", and the question chains them:

```cypher
// Where does RFC 2616 §14.20 live today? Section lineage across two rewrites
MATCH p = (:Section {id: 'RFC2616#14.20'})-[:CONTINUES_AS]->+(t:Section)
RETURN [x IN nodes(p) | x.id + ' ' + x.title]    // RFC2616#14.20 Expect → RFC7231#5.1.1 → RFC9110#10.1.1
```

Adding a scanned project, a new RFC or an erratum adds nodes and edges; no query changes. The CLI, the MCP
server and the browser explorer all run these Cypher queries against the same graph (the browser loads an export of `store/rfc.rl`).

## How it uses Relate

- **Mode: single file:** [`store/rfc.rl`](store/rfc.rl) (8 MB).
- **Why this mode:** the graph is a dataset that ships with the code: one file to commit, clone,
  open read-only from the Python package, the `relate` CLI and the MCP server, and replace as a
  whole when the RFC index changes. Nothing to start, no server. Writes (`scan --save`) go to the
  same file; reads open it with `read_only=True`. A write appends to the file (one save doubled it to 16 MB
  in a test), so save into a copy (`--store my.rl`) and compact with `relate clone`.
- **What the graph models:** 9,869 `RFC`s, 377 `Series` (BCP/STD/FYI), 8,215 `Erratum`, 532
  `WorkingGroup`s in 16 `Area`s, 51,653 `Section`s, and 26 scanned `Project`s with 2,442 `File`s.
  Relationships: 1,546 `OBSOLETES`, 2,172 `UPDATES`, 58,954 `NORMATIVE_REF`, 69,790 `INFORMATIVE_REF`,
  `INCLUDES`, `AMENDS`, `FROM_WG`, `IN_AREA`, `HAS_FILE`, `CITES`, `HAS_SECTION`, and 29,343
  `CONTINUES_AS` between sections of an RFC and its replacements (27,799 with an identical heading). Of the normative references,
  42,164 are RFC→RFC as recorded by the Datatracker, 8,112 point at a BCP/STD series, and 8,678 are
  derived from those series' members (marked `{via: 'BCP14'}`).
- **Relate features used:** embedded Python API (`relate-db`), Cypher 25 quantified path patterns
  (`(r)<-[:OBSOLETES]-+(n)`), hop-by-hop traversal over id sets for the normative closure,
  `EXISTS {}` / `COUNT {}` subqueries,
  uniqueness constraints and indexes, a BM25 `FULLTEXT INDEX` with the `SEARCH` clause, the
  `relate` CLI (`clone` to compact the store, `serve --mcp` / `--bolt` for exploration), and an MCP
  server of our own for agents.
- **Relate transactions:** `save_scan` deletes the old copy of a project and writes its files and `CITES`
  edges with `autocommit` off, then commits, or rolls back on any error, so a failed save never leaves half a project
  ([`mcp_server.py`](specrot/mcp_server.py)).
- **Relate in the browser:** the [explorer](https://shiran-yu.github.io/specrot/) runs the same graph in Relate's WASM
  build (`relate-wasm` 1.3.0, vendored), and its Scan tab writes your pasted code into that graph before querying it.

```
(:RFC)-[:OBSOLETES {kind}]->(:RFC)           (:RFC)-[:UPDATES]->(:RFC)        (:Series)-[:INCLUDES]->(:RFC)
(:RFC)-[:NORMATIVE_REF|INFORMATIVE_REF]->(:RFC|:Series)
(:Erratum)-[:AMENDS]->(:RFC)                 (:RFC)-[:FROM_WG]->(:WorkingGroup)-[:IN_AREA]->(:Area)
(:Project)-[:HAS_FILE]->(:File)-[:CITES {lines, readerLines, sections}]->(:RFC)
(:RFC)-[:HAS_SECTION]->(:Section)-[:CONTINUES_AS {exact}]->(:Section)
```

## Setup and run

Prerequisites: Python 3.10+ and [uv](https://docs.astral.sh/uv/) (`curl -LsSf https://astral.sh/uv/install.sh | sh`).
No account, key or server.

```bash
git clone https://github.com/shiran-yu/specrot && cd specrot
uv run specrot check 2616 8446 6749     # first run installs dependencies (~10 s)
```

Without uv: `python -m venv .venv && . .venv/bin/activate && pip install -e . && specrot check 2616`.

**Judge check, one minute.** Each line should print what follows the `#`:

```bash
uv run specrot check 2616                  # ✗ OBSOLETE, chains to RFC9110, RFC9111 and RFC9112
uv run specrot check "RFC 7231 §6.5.1"     # └── RFC9110 §15.5.1  400 Bad Request
uv run pytest -q                           # 68 passed (~30 s; test_facts.py pins this README's numbers to facts.json)
```

**No install at all:** open the [in-browser explorer](https://shiran-yu.github.io/specrot/) (or
`python3 -m http.server -d docs 8000` in a clone, which works offline: Relate WASM and cytoscape are vendored in
`docs/vendor/`). It runs the Relate WebAssembly build in the tab
and rebuilds a subset of the graph there in about 3 s: RFCs, series, `OBSOLETES` with kinds,
`UPDATES`, the 50,842 RFC-level normative references and the 26 projects (no errata, working groups
or informative references; only files with reader-facing citations, so 1,705 `File`s rather than 2,442,
and only series with a member RFC), from [`docs/data/graph.json`](docs/data/graph.json), which
`scripts/export_web.py` exports because the WASM build cannot open a `.rl` file. The sections and
`CONTINUES_AS` load from `docs/data/sections.json` on the first section lookup
([`#rfc=7231&s=6.5.1`](https://shiran-yu.github.io/specrot/#rfc=7231&s=6.5.1)). It offers check
with a lineage graph and section lookup, paste-and-scan, the 26-project table with links to the exact lines on
GitHub, and a Cypher console. A scan is written into the tab's graph as
`(:Paste)-[:HAS_FILE]->(:File)-[:CITES]->(:RFC)` and one query walks it from your file through each stale RFC's
OBSOLETES chain to the RFC in force, through CONTINUES_AS to where the cited section lives now, and out to the
scanned projects that cite the same RFC ([`#scan`](https://shiran-yu.github.io/specrot/#scan); the
Cypher tab's "Your last scan" example runs the same walk).

Then:

```bash
uv run specrot scan /path/to/any/repo          # stale RFC citations, with file:line and the fix
uv run specrot scan . --markdown               # a table to paste into a PR
uv run specrot scan . --fail-on obsolete       # CI gate: exit 1 on obsolete citations
uv run specrot fix .                           # unified diff: RFC and section rewritten where unambiguous
uv run specrot check "RFC 7231 §6.5.1"         # where that section lives now (RFC 9110 §15.5.1)
uv run specrot read 9110 --depth 2             # normative reading list for an implementation (depth 1-3)
uv run specrot impact 5280                     # what still in force depends on RFC 5280 (depth 1-3)
uv run specrot check "BCP 14" "STD 66"         # series resolve to their member RFCs
uv run specrot search "token revocation"       # full-text search over titles and abstracts
uv run specrot cypher "MATCH (p:Project)-[:HAS_FILE]->()-[:CITES]->(r:RFC {id:'RFC2616'}) RETURN DISTINCT p.name"
```

### In CI

```yaml
# .github/workflows/specrot.yml
on: [pull_request]
jobs:
  specrot:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: shiran-yu/specrot@main      # writes a report to the job summary, fails on obsolete citations
```

Or before each commit, with [pre-commit](https://pre-commit.com) (the graph ships inside the package):

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/shiran-yu/specrot
    rev: main
    hooks:
      - id: specrot                     # fails the commit on citations of obsoleted RFCs
```

Without a clone or a config file: `uvx --from git+https://github.com/shiran-yu/specrot specrot scan .`

Citations that deliberately describe legacy behaviour go in a `.specrot-ignore` at the scanned root:

```
RFC5849  oauthlib/oauth1/*   # this module implements OAuth 1.0
RFC5246                      # we still ship TLS 1.2
*        docs/rfc-notes/*    # notes about old RFCs, any RFC
```

`specrot scan . --baseline` appends today's findings as such lines, so a CI gate added to an existing
project fails only on new stale citations. specrot's own repository runs its own gate in CI ([`.specrot-ignore`](.specrot-ignore)): data, evaluation
files and docs about obsolete RFCs are accepted wholesale, while the code and the skill are accepted one RFC at a
time, so a new stale citation there fails the build.

### For coding agents

MCP server (tools `check_rfcs`, `scan_path`, `scan_text`, `reading_list`, `dependents`,
`search_rfcs`, `get_schema`, `read_cypher`, `save_scan`; bad input comes back as an error message that says how
to fix the call). `save_scan` writes the agent's own repository into the graph in one transaction (to a
private session copy; the committed store never changes), so `read_cypher` can then ask graph questions
about that code, such as which of its files cite a document RFC 9110 replaced, any number of hops back.
`read_cypher` stops a query after 20 s.

```bash
claude mcp add specrot -- uv run --directory "$PWD" specrot mcp
```

To watch one eval question live (the demo video's beat at 1:28), with the eval's exact prompt and only the
specrot tools: `scripts/agent_eval/ask_agent.sh --section 8446 4.2.8.1 'Diffie-Hellman Parameters'` (or a
protocol name, such as `"TLS 1.3"`). It prints the tool calls and the answer.

Skill: copy [`skills/specrot`](skills/specrot/SKILL.md) into `.claude/skills/` (or your agent's
skills folder). It tells the agent to check an RFC before citing or implementing it.

### Explore the raw graph

With the [Relate CLI](https://relatedb.ai/docs/get-started/install/)
(`curl -sSfL https://relatedb.ai/install.sh | bash`):

```bash
relate query --database store/rfc.rl --read-only                    # interactive Cypher shell
relate serve --database store/rfc.rl --read-only --mcp stdio        # Relate's own MCP server
relate serve --database store/rfc.rl --read-only --bolt 7687 --bolt-identity Neo4j/5.26.0
```

Some queries to try:

```cypher
// the longest replacement chain in the RFC series (32 hops, 1988 to 2013)
MATCH p = (old:RFC)<-[:OBSOLETES]-+(new:RFC)
WHERE NOT new.obsolete AND NOT EXISTS { (old)-[:OBSOLETES]->() }
RETURN length(p) AS hops, [x IN nodes(p) | x.id] AS chain, new.title ORDER BY hops DESC LIMIT 3;

// documents still in force that normatively cite an obsolete RFC
MATCH (a:RFC)-[:NORMATIVE_REF]->(b:RFC) WHERE NOT a.obsolete AND b.obsolete
RETURN b.id, b.title, count(a) AS citedBy ORDER BY citedBy DESC LIMIT 10;
```

## Where the data lives

- **Store:** [`store/rfc.rl`](store/rfc.rl), a single-file Relate store, committed.
- **Sources** (metadata only, no RFC full text): the
  [RFC Editor index](https://www.rfc-editor.org/rfc-index.xml), the
  [RFC Editor errata API](https://www.rfc-editor.org/api/v1/errata.json) (submitter names dropped),
  and normative/informative references from the
  [IETF Datatracker API](https://datatracker.ietf.org/api/v1/doc/relateddocument/).
- **Rebuild:** `uv run specrot build` downloads into `data/raw/` (git-ignored; ~1 min, plus ~40 min once for the 2,221 RFC texts used for sections) and rewrites
  the store; `uv run python scripts/showcase.py` re-scans the 26 projects at the commits pinned in
  [`scripts/showcase.json`](scripts/showcase.json).
- Code: [`specrot/build.py`](specrot/build.py) (graph model and load),
  [`specrot/graph.py`](specrot/graph.py) (all queries), [`specrot/scan.py`](specrot/scan.py),
  [`specrot/mcp_server.py`](specrot/mcp_server.py).

## Limits

One line each; the details, numbers and tests are in [EVIDENCE.md](EVIDENCE.md#limits-in-detail).

- "Obsolete" is the RFC Editor's relation, not a judgement of the code; the replacement kind is inferred
  from titles, with 2 `partial` and 6 `redesign` edges set by hand.
- Citations are found by a regular expression; identifiers and test files are excluded by default.
- Sections are mapped by heading, so a section whose content moved under a new heading gets no home.
- `fix` rewrites only unambiguous citations, as a diff for a person to review: about half of stale
  citations are deliberate, and its precision is measured with model labels, not human ones.
- Early RFCs have few recorded references; the store reflects the sources on the day it was built.

Levels used everywhere (CLI, MCP, CI, browser), most severe first: `obsolete` (a newer edition
replaced it, or it was retired), `historic` (including retired protocol versions such as TLS 1.0
and 1.1), `old-version` (only a newer protocol version exists, the old one is still in use: TLS 1.2),
`amended` (in force, updated or with verified technical errata), `ok`, `unknown` (not in the index).

## Built with

Relate 1.3 (`relate-db` Python package, Relate CLI), Python, rich, the MCP Python SDK.
AI tools: the code, data pipeline and docs were written with Claude Code (Anthropic). The audit
labels come from two models (Claude and a GPT model through GitHub Copilot), not from people; the
agent evaluation runs Claude models through the `claude` CLI.
This is a new project started for the Relate by Neo4j Hackathon; no earlier code is reused.

MIT licence. RFC metadata © IETF Trust, used under the IETF Trust Legal Provisions.
