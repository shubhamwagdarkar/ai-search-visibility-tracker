#!/bin/sh
# Prepare the database, then run one labeled experiment.
# Arguments are passed straight to runner/scripts/headless_run.py, e.g.
#   --label baseline --samples 3 --engines openai,perplexity,gemini
set -e
npx drizzle-kit push --force > /dev/null
npm run --silent seed
cd runner
exec python scripts/headless_run.py --out ../results "$@"
