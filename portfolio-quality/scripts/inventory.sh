#!/usr/bin/env bash
# Evidence inventory for the portfolio-quality skill.
#
#   inventory.sh [repo-root]
#
# Lists, per quality gate, which evidence files exist in a repository. It reads
# file names and a few manifests and changes nothing. A "found" line is a place
# to look, not a pass: the review still has to open the file.
#
# Needs bash and the usual coreutils. Uses git to list files when the directory
# is a git repository (so ignored files are left out), find otherwise.
set -u

root="${1:-.}"
cd "$root" 2>/dev/null || { echo "inventory: cannot enter $root" >&2; exit 1; }

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  files="$(git ls-files -co --exclude-standard 2>/dev/null)"
else
  files="$(find . -type f \
    -not -path '*/.git/*' -not -path '*/node_modules/*' -not -path '*/vendor/*' \
    -not -path '*/target/*' -not -path '*/dist/*' -not -path '*/build/*' \
    -not -path '*/.venv/*' -not -path '*/bin/*' -not -path '*/obj/*' \
    2>/dev/null | sed 's|^\./||')"
fi

total="$(printf '%s\n' "$files" | grep -c . || true)"
echo "portfolio-quality inventory: $(pwd)"
echo "files considered: $total"
prefix="$(git rev-parse --show-prefix 2>/dev/null || true)"
if [ -n "$prefix" ]; then
  echo "note     this is a subdirectory of the repository at $(git rev-parse --show-toplevel 2>/dev/null);"
  echo "         CI, the license, lockfiles and the changelog may live at its root, so look there before recording a gap"
fi
echo

# check <gate> <label> <extended regex matched against each path, case-insensitive>
check() {
  local gate="$1" label="$2" pattern="$3" hits count first
  hits="$(printf '%s\n' "$files" | grep -iE -- "$pattern" || true)"
  if [ -z "$hits" ]; then
    printf 'missing  %-20s %s\n' "$gate" "$label"
    return
  fi
  count="$(printf '%s\n' "$hits" | grep -c .)"
  first="$(printf '%s\n' "$hits" | head -n 1)"
  if [ "$count" -gt 1 ]; then
    printf 'found    %-20s %s: %s (+%d more)\n' "$gate" "$label" "$first" "$((count - 1))"
  else
    printf 'found    %-20s %s: %s\n' "$gate" "$label" "$first"
  fi
}

check "Business relevance"  "specification"        '(^|/)(specs?|prd)(\.[a-z]+)?$|(^|/)requirements\.(md|rst|adoc)$|(^|/)docs/(specs?|prd|requirements)'
check "Architecture"        "architecture doc"     '(^|/)architecture[^/]*$|(^|/)docs/(architecture|design)'
check "Architecture"        "decision records"     '(^|/)(adrs?|decisions)/[^/]+\.(md|adoc|rst)$'
check "Architecture"        "diagrams"             '\.(mmd|puml|plantuml|drawio|excalidraw|d2|dot)$'
check "Engineering quality" "lint or type config"  '(^|/)(\.eslintrc[^/]*|eslint\.config\.[a-z]+|biome\.jsonc?|\.prettierrc[^/]*|ruff\.toml|\.ruff\.toml|\.flake8|mypy\.ini|pyrightconfig\.json|tsconfig[^/]*\.json|\.golangci\.ya?ml|clippy\.toml|rustfmt\.toml|\.editorconfig|\.rubocop\.yml|Directory\.Build\.props|\.pre-commit-config\.yaml)$'
check "Engineering quality" "tests"                '(^|/)(tests?|__tests__|specs?|e2e)/[^/]|[._-](test|spec)\.[a-z]+$|_test\.[a-z]+$|(^|/)test_[^/]+\.py$|tests?\.(cs|fs|vb)proj$|Tests?\.(cs|java|kt)$'
check "Reproducibility"     "pinned versions"      '(^|/)(package-lock\.json|pnpm-lock\.yaml|yarn\.lock|bun\.lockb?|uv\.lock|poetry\.lock|Pipfile\.lock|requirements[^/]*\.txt|Cargo\.lock|go\.sum|packages\.lock\.json|Gemfile\.lock|composer\.lock|global\.json|\.tool-versions|\.nvmrc|\.python-version)$'
check "Reproducibility"     "config example"       '(^|/)\.env\.(example|sample|template|dist)$|\.(example|sample)\.(json|ya?ml|toml|ini|env)$'
check "Reproducibility"     "container or devenv"  '(^|/)(Dockerfile[^/]*|(docker-)?compose[^/]*\.ya?ml|devcontainer\.json|flake\.nix|shell\.nix|Makefile|justfile|Taskfile\.ya?ml)$'
check "Reproducibility"     "seed or sample data"  '(^|/)(fixtures?|samples?|seeds?|testdata|sample[_-]data)/[^/]'
check "Security & privacy"  "security policy"      '(^|/)SECURITY[^/]*$|threat[_-]?model'
check "Security & privacy"  "dependency checks"    '(^|/)(dependabot\.ya?ml|renovate\.json5?|\.renovaterc[^/]*|\.snyk|\.gitleaks\.toml|\.trivyignore)$|codeql'
check "Operability"         "runbook or deploy"    'runbook|(^|/)docs/(deploy|operations|ops)|(^|/)(deploy|infra|terraform|helm|k8s|kubernetes)/[^/]'
check "Performance & cost"  "benchmarks"           '(^|/)(bench(marks?)?|perf|loadtests?)/[^/]|[._-]bench\.[a-z]+$|(^|/)docs/(benchmarks?|performance)'
check "Delivery"            "CI configuration"     '(^|/)\.github/workflows/[^/]+\.ya?ml$|(^|/)(\.gitlab-ci\.yml|azure-pipelines\.ya?ml|Jenkinsfile|bitbucket-pipelines\.yml)$|(^|/)\.circleci/'
check "Delivery"            "changelog"            '(^|/)(CHANGELOG|CHANGES|HISTORY|RELEASES?)[^/]*$'
check "Documentation"       "README"               '(^|/)README[^/]*$'
check "Documentation"       "license"              '(^|/)(LICEN[CS]E|COPYING|NOTICE)[^/]*$'
check "Documentation"       "contributing guide"   '(^|/)CONTRIBUTING[^/]*$'
check "Documentation"       "quality record"       '(^|/)QUALITY[^/]*$'
check "AI gates"            "prompts"              '(^|/)prompts?/[^/]|\.prompt(\.[a-z]+)?$'
check "AI gates"            "evaluation sets"      '(^|/)evals?(uations?)?/[^/]|(^|/)(golden|datasets?)/[^/]'

echo

# Release tags, if this is a git repository.
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  tags="$(git tag 2>/dev/null | grep -c . || true)"
  echo "note     git tags: $tags"
fi

# Model or agent SDKs named in a manifest: a hint that the AI gates apply.
manifests="$(printf '%s\n' "$files" | grep -iE '(^|/)(package\.json|pyproject\.toml|requirements[^/]*\.txt|Cargo\.toml|go\.mod|Gemfile|[^/]+\.csproj)$' || true)"
if [ -n "$manifests" ]; then
  sdk_hits="$(printf '%s\n' "$manifests" | while IFS= read -r m; do
    [ -f "$m" ] && grep -ilE 'anthropic|openai|langchain|llama[-_]?index|semantic[-_.]?kernel|google[-_.]generativeai|mistralai|cohere|ollama|transformers|litellm|bedrock' "$m" 2>/dev/null
  done)"
  if [ -n "$sdk_hits" ]; then
    echo "note     model SDK named in: $(printf '%s\n' "$sdk_hits" | tr '\n' ' ')"
    echo "         the AI and agent gates probably apply"
  else
    echo "note     no model SDK named in a manifest"
  fi
fi

# Secret-like files that git tracks or would track. Names only; never contents.
secrets="$(printf '%s\n' "$files" | grep -iE '(^|/)\.env(\.(local|prod|production|dev|development|staging))?$|\.(pem|pfx|p12|key)$|(^|/)id_(rsa|ed25519|ecdsa)$|(^|/)credentials(\.json)?$' || true)"
if [ -n "$secrets" ]; then
  echo "warning  secret-like files present and not gitignored:"
  printf '%s\n' "$secrets" | sed 's/^/           /'
fi

echo
echo "Presence is not a pass. Open each file before recording a status."
