#!/bin/bash
# Generation Timestamp: 2026-06-03T19:30:00Z
# memory-odysseus repo organizer
# Run from inside the memory-odysseus/ directory with the flat downloaded files

set -e

echo "  Organizing memory-odysseus repo structure..."
echo ""

# Create directories
mkdir -p .github/workflows
mkdir -p skills
mkdir -p docs
mkdir -p importers

# Move files to correct locations
mv ci.yml .github/workflows/ci.yml && echo "  ✓ .github/workflows/ci.yml"
mv dotgitignore.txt .gitignore && echo "  ✓ .gitignore"
mv importers__init__.py importers/__init__.py && echo "  ✓ importers/__init__.py"
mv odysseus_skill_astral_memory.md skills/astral-memory.md && echo "  ✓ skills/astral-memory.md"

# README.md, astral_odysseus_setup.py, pyproject.toml stay at root — already correct
echo "  ✓ README.md (root)"
echo "  ✓ astral_odysseus_setup.py (root)"
echo "  ✓ pyproject.toml (root)"

# Move strategy doc to docs/ if it exists in downloads
if [ -f "ODYSSEUS_INTEGRATION_ANALYSIS.md" ]; then
    mv ODYSSEUS_INTEGRATION_ANALYSIS.md docs/STRATEGY.md && echo "  ✓ docs/STRATEGY.md"
fi

# Clean up duplicates and patch file (not needed in repo)
if [ -f "LICENSE.txt" ]; then
    rm LICENSE.txt && echo "  ✓ removed LICENSE.txt duplicate (LICENSE already exists)"
fi
if [ -f "0001-initial-relea"*".patch" ]; then
    rm 0001-initial-relea*odysseus.patch && echo "  ✓ removed patch file (not needed in repo)"
fi

echo ""
echo "  Final structure:"
find . -not -path './.git/*' -not -path './.git' -type f | sort | sed 's/^/    /'

echo ""
echo "  Ready to commit and push:"
echo "    git add -A"
echo "    git commit -m 'feat: initial release — Astral Core Memory for Odysseus'"
echo "    git push origin main"
echo ""
