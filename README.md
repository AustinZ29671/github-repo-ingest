# Hermes Skill: GitHub Repo Ingest

Turn a public GitHub repository into a **fast, prompt-friendly evidence pack** for repo triage, architecture reconnaissance, and reuse-vs-rewrite judgment.

This project packages two things together:

1. a **Hermes skill** that defines a repeatable repo-analysis workflow
2. a **portable local helper** that creates a compact digest from any public GitHub repo URL

Instead of throwing a raw GitHub link at an LLM and hoping it reads the right files, this skill creates a cleaner first-pass input:

- repo metadata
- a trimmed directory tree
- a file-type snapshot
- key file contents such as README files, manifests, and shallow entrypoints

That gives you a much better starting point for asking:

- **What does this repo actually do?**
- **Is it real engineering or just README marketing?**
- **Which directories matter first?**
- **Should I reuse this, adapt it, or rewrite it?**
- **Can this become a Hermes workflow or skill?**

---

## Why this exists

GitHub repositories are noisy.

A normal repo page mixes together:
- marketing copy
- badges and stars
- generated files
- lockfiles
- configs
- docs
- source code
- random top-level clutter

If you inspect repos manually, the process is usually inconsistent:

1. open repo
2. skim README
3. click random folders
4. miss the real entrypoint
5. ask vague questions
6. get vague answers

`GitHub Repo Ingest` shortens that loop into:

1. run ingest once
2. get a stable digest
3. ask sharper questions
4. compare repos more consistently

So the real value is **not** “download repo as text.”

The real value is:

> **better repo judgment with less browsing overhead**

---

## What pain it solves

### 1) GitHub repo scouting is repetitive
If you often evaluate open-source repositories, you keep repeating the same first 10 minutes:
- What stack is this?
- Where is the entrypoint?
- How big is it?
- Is it structured cleanly?
- Is it mature enough to trust?

This tool standardizes that first pass.

### 2) Raw LLM browsing is unstable
If you give an LLM only a URL, it still has to decide what to inspect.
Sometimes it reads the right files.
Sometimes it wastes context on the wrong ones.

This project gives the model a **stable first-pass evidence bundle** instead.

### 3) README-first analysis is often misleading
A repo can have a polished README but weak internals.
Or a weak README but strong code structure.

This tool helps separate:
- repo marketing
- actual implementation evidence

### 4) Most people do not need a full audit first
Usually the real need is:
- understand the project quickly
- identify the core modules
- judge maturity
- estimate reuse value
- decide what to inspect next

That is exactly the scope here.

---

## What this repository contains

```text
.
├── README.md
├── LICENSE
├── NOTICE.md
├── scripts/
│   ├── repo-ingest
│   └── repo_ingest.py
└── github-repo-ingest/
    ├── SKILL.md
    └── references/
        └── local-command.md
```

### `github-repo-ingest/SKILL.md`
The Hermes skill.

It tells Hermes:
- when to use this workflow
- how to run the helper
- how to interpret the digest
- how to answer the user in a clearer structure than the raw ingest

### `scripts/repo_ingest.py`
The local helper.

It:
- shallow-clones a public GitHub repo
- builds a trimmed directory tree
- counts file types
- selects key files
- emits a compact digest suitable for LLM intake

### `scripts/repo-ingest`
A tiny shell wrapper so the helper can be called like a normal CLI command.

---

## What the helper outputs

The digest is intentionally compact and predictable.

### Output shape

```text
# Repo Digest
- repo: owner/repo
- source_url: https://github.com/owner/repo
- branch: main
- commit: <sha>

## Directory Tree (trimmed)
...

## File Type Snapshot
- .py: 42 files
- .md: 7 files
- .json: 3 files
...

## Key File Contents
## FILE: README.md
...
## FILE: pyproject.toml
...
## FILE: src/main.py
...
```

### Why this shape works well
It gives an agent enough evidence to reason about:
- the repo’s purpose
- its likely architecture
- its implementation stack
- signs of maturity
- the next files worth reading

without pretending to be a complete source-code mirror.

---

## What questions this is good at

After ingest, Hermes can answer in a structure like:

- **一句话定位** — what the repo actually is
- **主要功能** — major capabilities grouped by function
- **工作流 / 数据流** — how inputs become outputs
- **目录与模块映射** — what the important directories do
- **部署与依赖** — packages, services, APIs, runtimes
- **成熟度判断** — why it looks mature or immature
- **迁移 / skill 化可行性** — whether it fits Hermes well
- **复用 vs 重写判断** — reuse, adapt, or rewrite
- **保留 / 改造 / 新增清单** — what to keep, change, add
- **你最值得继续看的点** — where to inspect next

That makes it especially useful for:
- repo scouting
- comparing candidate projects
- evaluating open-source bases before forking
- architecture reconnaissance before deeper reading
- turning promising repos into Hermes workflows or skills

---

## Example workflow

### Step 1: generate a digest

```bash
./scripts/repo-ingest https://github.com/coderamp-labs/gitingest -o /tmp/gitingest.digest.md
```

### Step 2: inspect or feed the digest to Hermes

```bash
sed -n '1,80p' /tmp/gitingest.digest.md
```

### Step 3: ask better questions
For example:
- What is the actual ingestion pipeline?
- Which modules look most reusable?
- Does this look mature enough for production adaptation?
- What would need to change to fit a Hermes skill workflow?

---

## Why not just browse manually?

Because manual browsing tends to be:
- slower
- inconsistent
- harder to compare across repos
- easier to miss key files
- less reproducible for later analysis

This tool creates a repeatable intake layer before deeper inspection.

---

## Why not just use upstream gitingest directly?

Good question.

This repository exists because the goal here is slightly different.

`GitHub Repo Ingest` is optimized for **Hermes-oriented first-pass repo analysis**, not for being a full general-purpose ingestion product.

The current design stays intentionally thin so that it is:
- easy to understand
- easy to modify
- easy to run on simple headless servers
- easy to adapt to Hermes-specific answer structures

If you later want to swap the helper so it directly depends on upstream `gitingest`, you can. The skill is intentionally thin enough to allow that.

---

## Relationship to gitingest

This project was **inspired by** [coderamp-labs/gitingest](https://github.com/coderamp-labs/gitingest), which popularized the idea of turning a Git repository into a prompt-friendly ingest for LLMs.

Important clarification:

- this repository is **not** the official `gitingest` project
- this repository does **not** bundle upstream `gitingest` by default
- the current helper is a lightweight independent implementation focused on Hermes-style repo intake

So the correct framing is:

> **inspired by gitingest, packaged for Hermes workflows**

not:

> **official gitingest wrapper**

See [NOTICE.md](NOTICE.md) for attribution details.

---

## Installation

### Option A: use as a standalone local helper

```bash
chmod +x scripts/repo-ingest
./scripts/repo-ingest https://github.com/coderamp-labs/gitingest -o /tmp/gitingest.digest.md
```

### Option B: install into a Hermes-style local bin

```bash
mkdir -p ~/.hermes/bin
cp scripts/repo-ingest ~/.hermes/bin/repo-ingest
cp scripts/repo_ingest.py ~/.hermes/bin/repo_ingest.py
chmod +x ~/.hermes/bin/repo-ingest
```

Then use:

```bash
~/.hermes/bin/repo-ingest https://github.com/coderamp-labs/gitingest -o /tmp/gitingest.digest.md
```

### Option C: install the skill too

```bash
mkdir -p ~/.hermes/skills/github
cp -r github-repo-ingest ~/.hermes/skills/github/
```

Then the helper and the skill can work together inside Hermes.

---

## Requirements

- Python 3.9+
- `git`
- network access to clone public GitHub repositories

No GitHub API key is required for public repos in v1.

---

## Typical use cases

- evaluating whether an open-source repo is worth deeper study
- building a shortlist of projects to fork or adapt
- quickly briefing yourself before a technical discussion
- giving Hermes a cleaner first-pass context than “here is a GitHub URL”
- preparing for codebase inspection, migration planning, or skill extraction

---

## Design principles

This project deliberately favors:

- **speed over exhaustiveness**
- **repeatability over ad-hoc browsing**
- **thin integration over heavyweight dependence**
- **repo judgment over full archival ingestion**

It is a first-pass intake layer, not a complete repo mirror.

---

## Current limitations

- public repos only
- large repos are trimmed on purpose
- digest quality depends on structural signals plus selected key files
- this is an aid for reasoning, not a complete audit
- private repo support and GitHub API integration are intentionally out of scope in v1

---

## Attribution

This project is inspired by `gitingest`.

If you redistribute this repo or build on it publicly, keep the attribution intact, especially if you continue using the same prompt-friendly repo-digest framing.

See [NOTICE.md](NOTICE.md).

---

## License

Released under the MIT License. See [LICENSE](LICENSE).
