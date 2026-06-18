#!/bin/bash
# Usage: bash scripts/submit.sh "your message"
MSG=${1:-"baseline random agent"}

cd "$(dirname "$0")/.."

tar -czvf submission.tar.gz main.py deck.csv requirements.txt agent/ --exclude='**/__pycache__' --exclude='*.pyc'

echo "Bundle contents:"
tar -tzf submission.tar.gz

echo ""
echo "Submitting: $MSG"
kaggle competitions submit pokemon-tcg-ai-battle -f submission.tar.gz -m "$MSG"
