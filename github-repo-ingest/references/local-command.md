# github-repo-ingest references

## Portable helper included in this repository

```bash
./scripts/repo-ingest
```

Files:
- Shell wrapper: `scripts/repo-ingest`
- Python helper: `scripts/repo_ingest.py`

## Default output location

If you do not pass `-o`, the digest is written to:

```text
~/.cache/github-repo-ingest/digests/<owner>/<repo>/<commit>.md
```

## Quick checks

```bash
./scripts/repo-ingest --help
./scripts/repo-ingest https://github.com/coderamp-labs/gitingest -o /tmp/gitingest.digest.md
```

## Hermes-style installation

```bash
mkdir -p ~/.hermes/bin
cp scripts/repo-ingest ~/.hermes/bin/repo-ingest
cp scripts/repo_ingest.py ~/.hermes/bin/repo_ingest.py
chmod +x ~/.hermes/bin/repo-ingest
```

## How to update later

### If only the analysis workflow changes
Patch the skill:
- `github-repo-ingest/SKILL.md`

### If the local ingest behavior changes
Patch the helper:
- `scripts/repo-ingest`
- `scripts/repo_ingest.py`

### If you want to add private repo support later
Likely additions:
- `GITHUB_TOKEN` / PAT handling
- authenticated clone or GitHub API fallback
- optional cache retention instead of deleting temp clones
