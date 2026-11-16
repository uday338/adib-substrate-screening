#!/usr/bin/env bash
# Builds docs/ADIB_Project_Learning_Guide.pdf from src/*.html with headless Chrome.
# Needs Google Chrome (or Edge) and an internet connection (fonts + KaTeX from CDNs).
# Run from anywhere:  bash docs/learning_guide/build.sh
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cat "$here"/src/*.html > "$here/guide.html"
cat >> "$here/guide.html" <<'EOF'
<script>
renderMathInElement(document.body, {delimiters: [
  {left: "$$", right: "$$", display: true},
  {left: "$", right: "$", display: false}], throwOnError: false});
</script>
</body></html>
EOF
chrome="/c/Program Files/Google/Chrome/Application/chrome.exe"
[ -x "$chrome" ] || chrome="/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
out="$(cygpath -w "$here/../ADIB_Project_Learning_Guide.pdf")"
"$chrome" --headless=new --disable-gpu --no-pdf-header-footer --virtual-time-budget=30000 \
  --run-all-compositor-stages-before-draw \
  --print-to-pdf="$out" "file:///$(cygpath -m "$here")/guide.html" 2>/dev/null
echo "written: $out"
