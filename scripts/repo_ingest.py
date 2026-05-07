#!/home/admin/.hermes/hermes-agent/venv/bin/python
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

SKIP_DIRS = {
    '.git', '.hg', '.svn', '__pycache__', 'node_modules', 'dist', 'build', '.next', '.nuxt',
    '.venv', 'venv', '.mypy_cache', '.pytest_cache', '.idea', '.vscode', 'coverage', 'vendor',
    'third_party', 'target', '.turbo', '.cache'
}
KEY_FILE_PATTERNS = [
    'README', 'README.md', 'README.rst', 'README.txt',
    'pyproject.toml', 'requirements.txt', 'package.json', 'pnpm-lock.yaml', 'yarn.lock',
    'package-lock.json', 'Cargo.toml', 'go.mod', 'Dockerfile', 'docker-compose.yml',
    'compose.yml', 'Makefile', 'AGENTS.md', 'CLAUDE.md', 'SECURITY.md', 'CONTRIBUTING.md'
]
TEXT_EXTENSIONS = {
    '.py', '.js', '.ts', '.tsx', '.jsx', '.json', '.md', '.rst', '.txt', '.toml', '.yaml', '.yml',
    '.sh', '.bash', '.zsh', '.go', '.rs', '.java', '.kt', '.c', '.cc', '.cpp', '.h', '.hpp', '.cs',
    '.rb', '.php', '.swift', '.sql', '.ini', '.cfg', '.conf', '.env.example', '.html', '.css',
    '.scss', '.vue', '.svelte', '.xml', '.gradle', '.properties', '.lock'
}


def run(cmd, cwd=None, check=True):
    proc = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if check and proc.returncode != 0:
        raise RuntimeError('command failed: {}\nstdout:\n{}\nstderr:\n{}'.format(' '.join(cmd), proc.stdout, proc.stderr))
    return proc


def normalize_url(url):
    url = url.strip()
    if not url:
        raise ValueError('empty URL')
    if url.endswith('.git'):
        url = url[:-4]
    parsed = urlparse(url)
    if parsed.scheme not in ('http', 'https') or parsed.netloc not in ('github.com', 'www.github.com'):
        raise ValueError('only github.com URLs are supported in v1')
    parts = [p for p in parsed.path.split('/') if p]
    if len(parts) < 2:
        raise ValueError('expected GitHub repo URL like https://github.com/owner/repo')
    owner, repo = parts[0], parts[1]
    branch = None
    subpath = ''
    if len(parts) >= 4 and parts[2] in ('tree', 'blob'):
        branch = parts[3]
        if len(parts) > 4:
            subpath = '/'.join(parts[4:])
    return {
        'url': 'https://github.com/{}/{}'.format(owner, repo),
        'owner': owner,
        'repo': repo,
        'branch_hint': branch,
        'subpath_hint': subpath,
    }


def safe_read_text(path, max_bytes):
    data = path.read_bytes()
    if b'\x00' in data:
        return None, 'binary'
    clipped = data[:max_bytes]
    text = clipped.decode('utf-8', errors='replace')
    truncated = len(data) > max_bytes
    return text, ('truncated' if truncated else 'ok')


def should_skip_dir(name):
    return name in SKIP_DIRS or name.startswith('.terraform')


def collect_tree(root, max_entries=400, max_depth=4):
    lines = []
    count = 0
    root = Path(root)
    for current, dirs, files in os.walk(root):
        rel = Path(current).relative_to(root)
        depth = len(rel.parts)
        dirs[:] = sorted([d for d in dirs if not should_skip_dir(d)])
        files = sorted(files)
        if depth > max_depth:
            dirs[:] = []
            continue
        indent = '  ' * depth
        if str(rel) != '.':
            lines.append('{}{}/'.format(indent, rel.name))
            count += 1
        for f in files:
            if count >= max_entries:
                lines.append('... tree truncated ...')
                return '\n'.join(lines)
            lines.append('{}  {}'.format(indent, f) if depth or str(rel) != '.' else f)
            count += 1
    return '\n'.join(lines)


def collect_language_counts(root, max_files=1200):
    counter = Counter()
    seen = 0
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not should_skip_dir(d)]
        for name in files:
            seen += 1
            if seen > max_files:
                return counter, True
            ext = Path(name).suffix.lower() or '[no_ext]'
            counter[ext] += 1
    return counter, False


def choose_key_files(root, subpath_hint=''):
    root = Path(root)
    chosen = []
    seen = set()

    def add_if_exists(candidate):
        p = root / candidate
        if p.exists() and p.is_file():
            rel = str(p.relative_to(root))
            if rel not in seen:
                seen.add(rel)
                chosen.append(p)

    for name in KEY_FILE_PATTERNS:
        add_if_exists(name)

    if subpath_hint:
        hinted = root / subpath_hint
        if hinted.exists():
            if hinted.is_file():
                add_if_exists(subpath_hint)
            else:
                for pattern in ('README.md', 'README', 'package.json', 'pyproject.toml', 'go.mod', 'Cargo.toml'):
                    p = hinted / pattern
                    if p.exists() and p.is_file():
                        rel = str(p.relative_to(root))
                        if rel not in seen:
                            seen.add(rel)
                            chosen.append(p)

    # A few shallow src/app entrypoints
    for shallow_dir in ('src', 'app', 'cmd'):
        base = root / shallow_dir
        if base.exists() and base.is_dir():
            for child in sorted(base.iterdir()):
                if child.is_file() and child.suffix.lower() in TEXT_EXTENSIONS:
                    rel = str(child.relative_to(root))
                    if rel not in seen:
                        seen.add(rel)
                        chosen.append(child)
                if len(chosen) >= 16:
                    return chosen
    return chosen[:16]


def summarize_files(root, max_files=80, max_total_bytes=180000, per_file_bytes=12000):
    root = Path(root)
    chosen = choose_key_files(root)
    sections = []
    consumed = 0
    used = 0

    for path in chosen:
        if used >= max_files or consumed >= max_total_bytes:
            break
        text, status = safe_read_text(path, per_file_bytes)
        if text is None:
            continue
        rel = str(path.relative_to(root))
        sections.append('## FILE: {}\n```\n{}\n```{}'.format(
            rel,
            text.rstrip(),
            '\n[truncated]' if status == 'truncated' else ''
        ))
        consumed += min(path.stat().st_size, per_file_bytes)
        used += 1

    # If very little was captured, add a few more small text files from root/subdirs
    if used < 6:
        for current, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if not should_skip_dir(d)]
            for name in sorted(files):
                path = Path(current) / name
                rel = str(path.relative_to(root))
                if any(rel == str(p.relative_to(root)) for p in chosen):
                    continue
                if path.suffix.lower() not in TEXT_EXTENSIONS and name not in ('Dockerfile', 'Makefile'):
                    continue
                if path.stat().st_size > per_file_bytes:
                    continue
                text, status = safe_read_text(path, per_file_bytes)
                if text is None:
                    continue
                sections.append('## FILE: {}\n```\n{}\n```'.format(rel, text.rstrip()))
                consumed += path.stat().st_size
                used += 1
                if used >= max_files or consumed >= max_total_bytes or used >= 10:
                    return sections
    return sections


def build_digest(meta, repo_dir):
    repo_dir = Path(repo_dir)
    branch = run(['git', 'rev-parse', '--abbrev-ref', 'HEAD'], cwd=str(repo_dir)).stdout.strip()
    commit = run(['git', 'rev-parse', 'HEAD'], cwd=str(repo_dir)).stdout.strip()
    tree = collect_tree(repo_dir)
    lang_counts, lang_truncated = collect_language_counts(repo_dir)
    lang_lines = []
    for ext, count in lang_counts.most_common(12):
        lang_lines.append('- {}: {} files'.format(ext, count))
    if lang_truncated:
        lang_lines.append('- ... file scan truncated ...')
    file_sections = summarize_files(repo_dir)
    output = []
    output.append('# Repo Digest')
    output.append('')
    output.append('- repo: {}/{}'.format(meta['owner'], meta['repo']))
    output.append('- source_url: {}'.format(meta['url']))
    output.append('- branch: {}'.format(branch))
    output.append('- commit: {}'.format(commit))
    if meta.get('subpath_hint'):
        output.append('- subpath_hint: {}'.format(meta['subpath_hint']))
    output.append('')
    output.append('## Directory Tree (trimmed)')
    output.append('```')
    output.append(tree)
    output.append('```')
    output.append('')
    output.append('## File Type Snapshot')
    output.extend(lang_lines or ['- no files found'])
    output.append('')
    output.append('## Key File Contents')
    output.append('')
    output.extend(file_sections or ['(no key text files captured)'])
    return '\n'.join(output) + '\n'


def clone_repo(meta, target_dir):
    clone_url = meta['url'] + '.git'
    cmd = ['git', 'clone', '--depth', '1']
    if meta.get('branch_hint'):
        cmd.extend(['--branch', meta['branch_hint']])
    cmd.extend([clone_url, target_dir])
    run(cmd)


def default_output_path(meta, repo_dir):
    short_commit = run(['git', 'rev-parse', '--short=12', 'HEAD'], cwd=str(repo_dir)).stdout.strip()
    out_dir = (Path.home() / '.cache' / 'github-repo-ingest' / 'digests') / meta['owner'] / meta['repo']
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir / ('{}.md'.format(short_commit))


def main():
    parser = argparse.ArgumentParser(description='Create a prompt-friendly digest for a public GitHub repo.')
    parser.add_argument('url', help='GitHub repository URL')
    parser.add_argument('-o', '--output', default=None, help='Output file path. Use - for stdout. Default: fixed cache location')
    parser.add_argument('--json-meta', action='store_true', help='Print parsed metadata JSON to stderr')
    args = parser.parse_args()

    meta = normalize_url(args.url)
    cache_root = (Path.home() / '.cache' / 'github-repo-ingest')
    cache_root.mkdir(parents=True, exist_ok=True)
    temp_dir = tempfile.mkdtemp(prefix='repo-ingest-', dir=str(cache_root))

    try:
        if args.json_meta:
            print(json.dumps(meta, ensure_ascii=False), file=sys.stderr)
        clone_repo(meta, temp_dir)
        digest = build_digest(meta, temp_dir)
        if args.output == '-':
            sys.stdout.write(digest)
        else:
            out_path = Path(args.output).expanduser() if args.output else default_output_path(meta, temp_dir)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(digest, encoding='utf-8')
            print(str(out_path))
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == '__main__':
    main()
