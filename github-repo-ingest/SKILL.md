---
name: github-repo-ingest
description: Use when the user gives a GitHub repository URL and wants a fast, repeatable repo digest plus structured analysis. Prefer the local `repo-ingest` helper for public repos before ad-hoc browsing.
version: 1.1.0
author: Hermes
license: MIT
metadata:
  hermes:
    tags: [github, repository, ingest, digest, codebase, analysis]
    related_skills: [github-repo-management, codebase-inspection, hermes-agent]
---

# GitHub Repo Ingest

## Overview

This skill standardizes a fast first-pass workflow for understanding a GitHub repository.

Use it when the user pastes a repo URL and wants to know:
- what the project actually does
- how it is structured
- whether it looks mature
- whether it should be reused, adapted, or rewritten

This repo ships a **portable local helper** under:

```bash
./scripts/repo-ingest <github-url>
```

A typical Hermes-style installation places it at:

```bash
~/.hermes/bin/repo-ingest <github-url>
```

If no `-o` path is passed, the helper writes the digest under:

```text
~/.cache/github-repo-ingest/digests/<owner>/<repo>/<commit>.md
```

The helper performs a shallow clone, builds a trimmed directory tree, captures a file-type snapshot, and includes key file contents such as README files, manifests, and a few shallow entrypoints.

## When to Use

Use this skill when:
- the user pastes a public GitHub repo URL and asks for analysis
- the user frequently sends repos and wants a repeatable intake workflow
- a fast first-pass summary is needed before deeper code reading

Do **not** rely on v1 alone when:
- the repo is private and needs credentials
- the user needs an exhaustive audit
- the repo is huge and needs targeted subsystem analysis after the first pass

## Default Workflow

1. **Normalize the request**
   - Extract the repo URL.
   - If it is not a GitHub repo URL, switch workflows.

2. **Run the helper first**
   - Treat this as the default low-risk path for public repos.
   ```bash
   ./scripts/repo-ingest <github-url> -o /tmp/<repo>.digest.md
   ```
   - After installation into `~/.hermes/bin`, the equivalent command is:
   ```bash
   ~/.hermes/bin/repo-ingest <github-url> -o /tmp/<repo>.digest.md
   ```
   - Only pause if the repo is private, credentials are required, or the user explicitly says not to run shell commands.

3. **Use the digest as evidence, not as the final answer**
   Focus on:
   - README / top-level description
   - directory tree
   - build files such as `pyproject.toml`, `package.json`, `go.mod`
   - likely entrypoints under `src/`, `app/`, or `cmd/`

4. **Separate evidence storage from user-facing output**
   - The digest is internal evidence.
   - The answer to the user should be synthesized and more structured than the raw digest.

5. **Produce a clearer output shape than the digest**
   Default user-facing sections:
   - **一句话定位**
   - **主要功能**
   - **工作流 / 数据流**
   - **目录与模块映射**
   - **部署与依赖**
   - **成熟度判断**
   - **迁移 / skill 化可行性**
   - **复用 vs 重写判断**
   - **保留 / 改造 / 新增清单**
   - **你最值得继续看的点**
   - **备注 / 附录**

6. **Escalate only if needed**
   If the digest is not enough:
   - read specific files from the source
   - use web extraction for docs pages
   - use codebase inspection for size and language composition questions

## Relationship to gitingest

This skill is inspired by `coderamp-labs/gitingest`, but the helper included here is a thin independent implementation focused on Hermes-friendly first-pass repo analysis.

That means:
- it is not the official `gitingest` project
- it does not bundle upstream `gitingest` by default
- it keeps the workflow thin so the underlying helper can be replaced later if desired

## Command Reference

### Basic usage
```bash
./scripts/repo-ingest https://github.com/coderamp-labs/gitingest
```

### Write digest to file
```bash
./scripts/repo-ingest https://github.com/coderamp-labs/gitingest -o /tmp/gitingest.digest.md
```

### Supported v1 scope
- public GitHub repository URLs
- optional `/tree/<branch>/<path>` hints are accepted as hints, but analysis still begins from the repo as a whole

### Current non-goals in v1
- private repositories
- GitHub API integration
- PR / commit range ingest
- full token-optimized chunking across all files

## Updating Strategy

Keep this skill thin.

If the workflow changes:
- patch `github-repo-ingest/SKILL.md`

If the local helper behavior changes:
- patch `scripts/repo-ingest`
- patch `scripts/repo_ingest.py`

Do not copy large chunks of upstream `gitingest` internals into the skill unless you are intentionally forking it and preserving the proper upstream notices.

## Verification Checklist

- [ ] the URL is a GitHub repo URL
- [ ] the local helper ran successfully
- [ ] the digest includes a tree plus key file contents
- [ ] the final answer explains purpose, structure, stack, and maturity clearly
- [ ] any uncertainty or limitation is stated explicitly
