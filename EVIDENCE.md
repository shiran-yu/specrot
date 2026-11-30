# specrot: evidence

The measurements behind the README's numbers, each with the script that reproduces it. Numbers come from `facts.json` (regenerate with `scripts/facts.py`); `tests/test_facts.py` checks them against this file and the README.

**How big is the problem in code?** We scanned 26 well-known open-source projects at pinned commits
(curl, CPython's `Lib`, Go's `net` and `crypto`, Node, undici, OpenSSL, nginx, HAProxy, Netty,
OkHttp, hyper, requests, Django, oauthlib, dnspython, ...). Of **8,034** RFC citations in source
and docs (Sphinx `:rfc:` roles included; tests and identifiers such as `time.RFC1123` excluded), **1,603 (20%)** point at an RFC
that a later RFC has obsoleted, in **24 of 26** projects. Citations of
an older *protocol version* (TLS 1.2's RFC 5246 and its extensions, OAuth 1.0's RFC 5849, Certificate
Transparency v1, the retired TLS 1.0 and 1.1 and DTLS 1.0; 377 more) are not counted: they are reported as `old-version`, or `historic` when that version was
itself retired. The most common: RFC 2616 (18 projects), RFC 7230
(16), RFC 7231 (15), RFC 7540 / HTTP/2 (13). Reproduce with `uv run python scripts/showcase.py`;
per-project numbers in [`scripts/showcase-results.json`](scripts/showcase-results.json).

Not every one of these is a mistake. We took 100 of them (then 1,687), the first by a seeded hash
([`scripts/audit/draw.py`](scripts/audit/draw.py)), and had two models label each from its code
context, independently, with the same [instructions](scripts/audit/LABELING.md) and no tools:
Claude Sonnet 5.5 and GPT-6 Luna (through GitHub Copilot). Both labelled **49 of 100** as citing
the old RFC as the specification the code follows, worth updating (58 Claude, 53 GPT); 34 and 42 as
deliberate references to the old text (compatibility, history, a list of supported RFCs); 8 and 5
as scanner errors (an identifier or not a citation at all). The labelers agree on 78% of items
(Cohen's κ 0.60). Three of the 100, Certificate Transparency v1 (RFC 6962) cited by HAProxy and Go,
are no longer counted: both labelers had called them deliberate, and CT 2.0 is now a `version` edge,
so the labelled sample is kept as drawn. These are model labels, not human ones, and they vary between runs: earlier runs on samples
sharing 95 or more of these items gave 62 and 54 (git history of `scripts/audit/`). [`scripts/audit/label.py`](scripts/audit/label.py)
reruns a labeler into new files, `raw/` keeps each full prompt, reply and model (the instructions
still name the earlier population, 1,645, as given to the labelers), and
[`scripts/audit/score.py`](scripts/audit/score.py) recomputes the summary. specrot reports; a person
decides, and `.specrot-ignore` records the decision.

**Do maintainers make these changes?** Yes, by hand. CPython merged "Update selected RFC 2822 references
to RFC 5322" in 2025; Django merged "Updated documentation and comments for RFC updates" in 2022. A fixed
GitHub search over the 26 projects, with a rule that does not use specrot, finds 17 merged PRs that
replace RFC citations ([`scripts/maintainer_eval/`](scripts/maintainer_eval/RESULTS.md), every candidate
and reason in `cohort.json`). Replaying them: maintainers replaced **113** citations; specrot calls **106**
obsolete, and the other 7 correct a wrong RFC number or swap an RFC that is in force. `fix` proposes an
edit for 50 of the 106 (`scan` reports all of them) and names the maintainers' RFC in **47 of 50**; of 19
proposals with a section, 16 match the maintainers' section (RFC 7232 §3.1 → RFC 9110 §13.1.1). Nobody
on this project chose these edits; two `fix` rules and Sphinx `:rfc:` support were added while building
the comparison, which RESULTS.md lists.

**Merged upstream:** [hyperium/hyper#4290](https://github.com/hyperium/hyper/pull/4290), comment-only, was approved
and merged by a hyper maintainer on 2026-11-30 (merge commit `cb3981c`). Its 11 edited lines (4 files: RFC 7230/7231/7540/2616 →
RFC 9110/9112/9113 sections) are exactly what `specrot fix` prints at the PR's base commit `5524776`, checked by diffing the two.
One PR, so it shows that a maintainer accepted a specrot fix as written, not a merge rate.

**Upstream PRs from specrot (open):** [nginx/nginx#2051](https://github.com/nginx/nginx/pull/2051) (RFC 8941 →
RFC 9651 in the Priority parser comments, qualified after an automated Copilot review on the PR: the parser keeps RFC 8941's types) and
[encode/httpx#3874](https://github.com/encode/httpx/pull/3874) (RFC 7230/7231 → RFC 9110 sections). Like the hyper
PR, both were generated with `specrot fix` and reviewed line by line before opening.

**On Relate itself.** `specrot scan` on [relatedb/relate](https://github.com/relatedb/relate) at commit
`c3949f4` (2026-11-29): 151 RFC citations of 15 RFCs (82 more in tests or identifiers skipped): 2 obsolete RFCs (9 citations),
9 amended RFCs, 4 in force. The 9 obsolete citations: RFC 4122 in 6 places (the Cypher reference's `uuid()`
docs, `relate-core`'s UUID parser, the variant bits of the UUIDv7 generator in `relate-executor`; RFC 4122 defines those bits but
not version 7, and RFC 9562 defines both) and RFC 7235 in 3 (`relate-auth`'s scheme parsing, now RFC 9110
§11.1). The repository never mentions RFC 9562. `specrot fix` proposes all 9 edits; Relate takes outside
fixes as issues, not PRs (its CONTRIBUTING.md), so the diff went in as issue [relatedb/relate#994](https://github.com/relatedb/relate/issues/994) (open).

**How big is the problem for coding agents?** We asked Claude Haiku 5.5 and Claude Sonnet 5.5 (via
`claude -p`) "which RFC is the current specification for X? If several RFCs together form it, list
them" for 34 protocols, under three conditions. **No tools:** Haiku included an obsolete RFC in its
answer for **8 of 34** (2 times alone, 6 times listed beside the current one, e.g. "RFC 8259, RFC
7159" for JSON; two more answers named an older protocol version beside the current one, IMAP4rev1 and CT v1,
which specrot rates `old-version` and does not count as wrong); Sonnet gave only the obsolete RFC for **2 of 34**, exactly the two replaced in 2026
(TLS 1.3 → RFC 9846, DHCPv6 → RFC 9915). **Web search allowed** (the only tools in that arm): the
models took more than one turn, i.e. called a tool, on 16 (Haiku) and 4 (Sonnet) of the 34 questions
and still named an obsolete RFC for 1 and 2, each time in a one-turn answer from memory. **specrot
MCP server attached** (its tools only): every answer took a tool call and none named an obsolete
RFC, **34 of 34**; 32 (Haiku) and 33 (Sonnet) named every RFC of the current specification, the
others one part of a split (RFC 9112 alone for HTTP/1.1). One sample per question, so single
answers vary between runs (of the 10 no-tool answers that named any replaced RFC, 5 were right, without a tool call, in the web
arm); turns, not tool traces, are recorded. The answer key is the RFC Editor's own `OBSOLETES`
data read from the graph (the documents in force at the end of the chain from each topic's classic
RFC); [`check_key.py`](scripts/agent_eval/check_key.py) checks, against the RFC Editor's per-RFC
records (`obsoleted_by`) outside the graph, that no RFC in any of the 34 keys is obsoleted and that each
seed RFC not in its key is. It does not check that a key lists every part of a split. Prompt, questions, answers and script in [`scripts/agent_eval/`](scripts/agent_eval/).

**Rerun, three times, with a placebo arm** (2026-11-29, [`repeats.json`](scripts/agent_eval/repeats.json), 816 answers, none
failed). The placebo is an MCP server with specrot's instructions and the same `check_rfcs` tool, which returns only
each RFC's number, title and date ([`placebo_mcp.py`](scripts/agent_eval/placebo_mcp.py)); it separates the graph from the
prompt and the habit of calling a tool. Answers naming an obsolete RFC, out of 102 (34 questions × 3 runs):

| | No tools | Web search | Placebo | specrot |
|---|---|---|---|---|
| Claude Haiku 5.5 | 22 (10, 6, 6) | 1 (0, 0, 1) | 6 (2, 2, 2) | **0** |
| Claude Sonnet 5.5 | 6 (2, 2, 2) | 6 (1, 3, 2) | 3 (1, 1, 1) | **0** |

The placebo removes most of Haiku's errors without any data: the instructions and a tool call do much of the work.
It also fixes TLS 1.3 because the instructions name RFC 9846 as their example. What it does not fix is what
needs the RFC Editor's obsoletes record: both models named RFC 8415 for DHCPv6 (replaced by RFC 9915 in 2026) in all 6
placebo answers, and Haiku named RFC 8941 for Structured Fields (replaced by RFC 9651) in 3 of 3; with specrot, 0 of 204.
So the 9 placebo misses are 2 protocols, and in both the RFC the models named is one `OBSOLETES` hop from the
answer (RFC 8415 → RFC 9915, RFC 8941 → RFC 9651; DHCPv6's seed, RFC 3315, is two), which the RFC index's "obsoleted
by" field alone would also answer: this eval does not test multi-hop chains or section lineage (23 of its 25 replaced seeds are one
hop from the answer). The specrot arm may call four tools (`check_rfcs`, `search_rfcs`, `read_cypher`, `get_schema`), the
placebo one; tool traces are not recorded.

**Sections: what the one-hop field cannot answer** (2026-11-29, [`sections.py`](scripts/agent_eval/sections.py),
[`sections_results.json`](scripts/agent_eval/sections_results.json), 720 answers, none failed). The RFC index has no
sections. 40 sections of obsolete RFCs that the 26 projects cite and that have a home in force, drawn by a seeded hash
(28 renumbered, e.g. RFC 7232 §4.1 → RFC 9110 §15.4.5); the question gives the RFC, section and heading and asks for
the current RFC and section. The placebo here returns each RFC's one-hop `obsoleted_by` from the index as well as its
title. Correct answers, out of 120 (40 × 3 runs), and out of 84 for the renumbered sections:

| | No tools | One-hop placebo | specrot |
|---|---|---|---|
| Claude Haiku 5.5 | 90 (63 of 84) | 105 (72 of 84) | **120** (84 of 84) |
| Claude Sonnet 5.5 | 103 (71 of 84) | 110 (75 of 84) | **120** (84 of 84) |

Most of the gap is TLS 1.3: RFC 9846 renumbered parts of RFC 8446 (§4.2.8.1, §4.2.7 and §4.6.3 became §4.3.8.1, §4.3.7
and §4.7.3), and both models with the placebo answered the old number in all 18 of those answers. On the other 35
questions specrot answered 210 of 210, the placebo 203, no tools 190.

The answer key is specrot's own `CONTINUES_AS` data (every current home of the section, matched by heading), so this
measures whether agents use the tool, not whether the data is right; 37 of the 40 keys are identical headings, and the
other 3 are reworded headings ("413 Payload Too Large" → "413 Content Too Large", "Field Parsing" → "Field Line
Parsing", "Client Hello Extensions" → "Client Hello"). Two corrections before these numbers: the first scoring regex
missed appendix sections ("§B.2"), and the key for RFC 4492 §5.1 left out RFC 8422 §5.1, the TLS 1.2 edition with
the same heading, because the section lookup skipped old-version editions (judge round 16; fixed in `section_now`, so
`check` and the MCP server now list both). Both were rescored from the saved answers (`--rescore`), without new model
calls.

## Limits in detail

- "Obsolete" is the RFC Editor's relation, not a judgement of the code. The edge `kind` (edition,
  version, split, retired) is inferred from the two titles at build time (deprecation wording;
  differing version numbers in a *protocol's* title, as in TLS 1.2 → 1.3, IMAP 4rev1 → 4rev2,
  a TLS 1.2 extension folded into a TLS 1.3 document, CT → CT 2.0,
  RTSP → RTSP 2.0, while PKCS #1 v2.1 → v2.2 is a new edition and IPv6 or HTTP/1.1 in a title is not
  a version change; tests in `tests/test_specrot.py::test_obsoletes_kind`; number of successors), so it can be wrong for an unusual title. All 55
  `version` edges are listed by `MATCH (n)-[e:OBSOLETES {kind:'version'}]->(o) RETURN o.title, n.title`.
  Two edges are marked `partial` by hand (`build.PARTIAL`: RFC 1738's telnet and gopher schemes moved to
  RFC 4248 and 4266, while URL syntax went to RFC 3986, which only *updates* 1738), so `fix` leaves those too.
  Six edges are marked `redesign` by hand, each with its reason (`build.REDESIGN`: RFC 6874 → 9844,
  TCP MD5 → TCP-AO, HTML 2.0 and form upload → text/html, BSD syslog → RFC 5424, Cookie2 → RFC 6265):
  the replacement is a different design, so `fix` leaves those citations to a person. Only the 76
  pairs `fix` proposes on the 26 projects were reviewed; other edges may hide the same case.
  Citations that deliberately describe legacy behaviour are reported like any other; list them in
  `.specrot-ignore`.
- Citations are found with a regular expression. Media types such as `message/rfc822` are skipped;
  identifiers (`time.RFC1123`, `rfc2822_date`) and test files are excluded by default
  (`--all-kinds` includes them).
- Sections are mapped by heading: a section continues as the section of the replacement with the
  same heading (a near-identical one is marked `~`/reworded and never rewritten by `fix`). Of the 287
  distinct obsolete (RFC, section) pairs cited in the 26 projects, 224 have a home in a current RFC (or, after a version change, in the old version's newest edition)
  (211 by identical heading; `facts.json` `sections`); a section whose content moved under a new heading
  gets none, and about 1% of headings parsed from the plain text are noise (addresses, ASN.1 lines). The
  headings come from the RFC Editor's plain-text RFCs (`data/raw/txt`, fetched by `specrot build`).
- `specrot fix` rewrites only unambiguous citations and prints a diff; it leaves code names
  (`RFC_4122`, `rfc_822`), protocol strings (`RFC822.TEXT`), quoted examples, lines that already talk
  about history or the replacement, and files that are not UTF-8 alone, and `--write` changes only the
  lines in the diff. It also skips chains that change protocol version and appendices named in prose.
  On a held-out sample of 100 edits (the fixer frozen first, no line seen in the earlier rounds), both
  model labelers (no human labels) called **74** mergeable as is and 9 wrong; 4 of the 9 were stale section numbers the
  pattern missed, fixed since, and 2 a section mapped by an identical heading whose content moved
  ([`scripts/fix_eval/RESULTS.md`](scripts/fix_eval/RESULTS.md), with the two earlier rounds). 34 to 42 of 100 stale citations are
  deliberate (the audit above), so a person reviews the diff before committing.
- The Datatracker records references for most RFCs, but not for every early one (pre-1990s RFCs
  mostly have none).
- The store reflects the sources on the day it was built (see `git log store/rfc.rl`).
