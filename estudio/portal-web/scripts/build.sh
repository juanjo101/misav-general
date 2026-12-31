#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf dist
mkdir -p dist/server dist/.openai dist/drizzle
printf 'const SCHEMA = ' > dist/server/index.js
cat schema.json >> dist/server/index.js
printf ';\n' >> dist/server/index.js
cat worker/index.js >> dist/server/index.js
cp .openai/hosting.json dist/.openai/hosting.json
cp drizzle/*.sql dist/drizzle/
