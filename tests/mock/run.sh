#!/bin/bash
# Run the browser suites, each against a fresh local test server (fresh database).
#   cd tests/mock && npm install   (once)
#   tests/mock/run.sh [suite ...]   (default: every required browser suite)
# Logs: /tmp/feralina_<suite>.log
cd "$(dirname "$0")/../.." || exit 1
DIR=$PWD; PORT=${PORT:-8790}
SUITES=${@:-e2e e2e_guest_crisis e2e_answers e2e_trial e2e_body_galaxy e2e_capture e2e_shop_schedule}
for t in $SUITES; do
  pkill -f "server.mjs $DIR $PORT" 2>/dev/null; sleep 0.5
  (node tests/mock/server.mjs "$DIR" $PORT > /tmp/feralina_server_$t.log 2>&1 &); sleep 2.5
  timeout 900 python3 tests/$t.py http://localhost:$PORT > /tmp/feralina_$t.log 2>&1; rc=$?
  echo "$t: exit $rc, ok $(grep -c '^ok' /tmp/feralina_$t.log), FAIL $(grep -c '^FAIL' /tmp/feralina_$t.log), stopped early $(grep -c '^Call log' /tmp/feralina_$t.log)"
done
pkill -f "server.mjs $DIR $PORT" 2>/dev/null; true
