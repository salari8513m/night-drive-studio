#!/bin/sh
# Rebuild index.html from src/ exactly the way CI checks it (.github/workflows/check.yml).
set -e
cd "$(dirname "$0")/../src"
cat a.js b.js c.js d.js e.js f.js g.js h.js > /tmp/nds_all.js
node --check /tmp/nds_all.js
(cat head.html /tmp/nds_all.js; echo '</script></body></html>') > ../index.html
echo "index.html rebuilt ($(wc -c < ../index.html) bytes)"
