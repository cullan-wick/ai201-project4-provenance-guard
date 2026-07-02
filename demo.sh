#!/usr/bin/env bash
# Provenance Guard — portfolio walkthrough demo.
# Usage: start the server in one terminal (python app.py), then run: bash demo.sh
set -e
HOST="http://127.0.0.1:${PORT:-5000}"
PY="./venv/bin/python"

pause() { echo; read -rp "  (press Enter to continue)"; echo; }
show() { $PY -c "import sys,json;d=json.load(sys.stdin);print('  attribution :',d['attribution']);print('  confidence  :',d['confidence']);print('  label       :',d['label'])"; }

echo "=================================================================="
echo " PROVENANCE GUARD — end-to-end demo"
echo "=================================================================="

echo; echo ">> 1. HIGH-CONFIDENCE AI  (uniform, repetitive marketing copy)"
curl -s -X POST "$HOST/submit" -H "Content-Type: application/json" \
  -d '{"text":"Our platform helps teams work better. Our platform helps teams grow faster. Our platform helps teams save time. Our platform helps teams reduce costs. Our platform helps teams stay aligned.","creator_id":"demo-ai"}' | show
pause

echo ">> 2. HIGH-CONFIDENCE HUMAN  (casual, bursty personal anecdote)"
curl -s -X POST "$HOST/submit" -H "Content-Type: application/json" \
  -d '{"text":"The dog ate my homework. No, really. I know how it sounds. But there he was, tail wagging, bits of my calculus assignment stuck to his whiskers, looking way too pleased with himself. My teacher did not believe a word of it.","creator_id":"demo-human"}' | show
pause

echo ">> 3. UNCERTAIN  (borderline — signals disagree)"
RESP=$(curl -s -X POST "$HOST/submit" -H "Content-Type: application/json" \
  -d '{"text":"I have been thinking about remote work lately. There are genuine tradeoffs, flexibility and no commute on one side, isolation on the other. Productivity varies by individual and role.","creator_id":"demo-border"}')
echo "$RESP" | show
CID=$(echo "$RESP" | $PY -c "import sys,json;print(json.load(sys.stdin)['content_id'])")
echo "  content_id  : $CID"
pause

echo ">> 4. APPEAL the uncertain classification"
curl -s -X POST "$HOST/appeal" -H "Content-Type: application/json" \
  -d "{\"content_id\":\"$CID\",\"creator_reasoning\":\"I wrote this myself; English is my second language so my style reads formal.\"}" | $PY -m json.tool
pause

echo ">> 5. AUDIT LOG  (decisions + the appeal; note status + appeal_reasoning)"
curl -s "$HOST/log" | $PY -c "
import sys,json
for e in json.load(sys.stdin)['entries']:
    s=e['signals']; sa=s['signal_a']['ai_likelihood']; sb=s['signal_b']['ai_likelihood']
    ar=(e['appeal_reasoning'][:30]+'...') if e['appeal_reasoning'] else '-'
    print(f\"  #{e['id']} {e['event_type']:8s} status={e['status']:12s} attr={e['attribution']:12s} conf={e['confidence']} A={sa} B={sb} appeal={ar}\")
"
echo; echo "Done."
