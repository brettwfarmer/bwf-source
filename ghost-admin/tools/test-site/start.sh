#!/usr/bin/env bash
# Build this theme and run it in a private Ghost on this computer.
#
#   ./start.sh /path/to/ghost-content-export.json
#   BWF_LAUNCH_COPY=1 ./start.sh EXPORT   # only for an export from before 2026-12-29
#
# Installs into ~/bwf-test-site (override with BWF_TEST_DIR), serves
# http://localhost:2368, and never contacts the live site's admin.
# Re-running rebuilds the test site from scratch. Stop it with ./stop.sh.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
DIR="${BWF_TEST_DIR:-$HOME/bwf-test-site}"
GHOST_VERSION="${GHOST_VERSION:-~6.84}"     # match the live site's version
PORT="${BWF_TEST_PORT:-2368}"
EXPORT="${1:-}"

[ -n "$EXPORT" ] && [ ! -f "$EXPORT" ] && { echo "Export file not found: $EXPORT"; exit 1; }
[ -n "$EXPORT" ] && EXPORT="$(cd "$(dirname "$EXPORT")" && pwd)/$(basename "$EXPORT")"
[ -n "$(git -C "$REPO" status --porcelain)" ] && echo "WARNING: uncommitted changes are not in this build (it uses the last commit)."

"$HERE/stop.sh" >/dev/null 2>&1 || true
if curl -s -o /dev/null --noproxy '*' "http://localhost:$PORT/"; then
  echo "Port $PORT is in use by something else. Set BWF_TEST_PORT."; exit 1
fi
mkdir -p "$DIR"

# 1. Release zip, from the committed theme files only.
VERSION="$(node -p "require('$REPO/package.json').version")"
ZIP="$DIR/bwf-source-$VERSION.zip"
STAGE="$(mktemp -d)"
git -C "$REPO" archive HEAD | tar x -C "$STAGE"
( cd "$STAGE" && rm -rf .claude .github ghost-admin ./*.md .env.example .gitattributes .gitignore \
  && rm -f "$ZIP" && zip -qr "$ZIP" . )
echo "Checking the theme..."
( cd "$DIR" && npx -y gscan@latest "$STAGE" )
rm -rf "$STAGE"

# 2. Ghost itself (kept between runs).
if [ ! -f "$DIR/package/.ready-$GHOST_VERSION" ]; then
  echo "Installing Ghost $GHOST_VERSION..."
  rm -rf "$DIR/package" "$DIR"/ghost-*.tgz
  ( cd "$DIR" && npm pack --silent "ghost@$GHOST_VERSION" >/dev/null && tar xzf ghost-*.tgz )
  cd "$DIR/package"
  PNPM="$(node -p "require('./package.json').packageManager.split('+')[0]")"
  npx -y "$PNPM" install --prod --frozen-lockfile
  if ! node -e "new (require('better-sqlite3'))(':memory:')" 2>/dev/null; then
    echo "Building the database driver (needs Xcode command line tools on a Mac)..."
    ( cd "$(node -p "require('path').dirname(require.resolve('better-sqlite3/package.json'))")" && npx -y node-gyp rebuild --release )
    node -e "new (require('better-sqlite3'))(':memory:')"
  fi
  touch "$DIR/package/.ready-$GHOST_VERSION"
fi

# 3. Fresh content and database on every run.
cd "$DIR/package"
rm -rf "$DIR/content" "$DIR"/test.db*
cp -r content "$DIR/content"
cat > config.development.json <<J
{"url":"http://localhost:$PORT","server":{"port":$PORT,"host":"127.0.0.1"},
 "database":{"client":"better-sqlite3","connection":{"filename":"$DIR/test.db"},"useNullAsDefault":true},
 "mail":{"transport":"SMTP","options":{"host":"127.0.0.1","port":2525}},
 "security":{"staffDeviceVerification":false},
 "privacy":{"useUpdateCheck":false,"useGravatar":false},
 "logging":{"transports":["stdout"],"level":"warn"},
 "paths":{"contentPath":"$DIR/content"}}
J
NODE_ENV=development nohup node index.js > "$DIR/ghost.log" 2>&1 &
echo $! > "$DIR/ghost.pid"
for _ in $(seq 60); do
  sleep 1; curl -sf -o /dev/null --noproxy '*' "http://localhost:$PORT/" && break
done
curl -sf -o /dev/null --noproxy '*' "http://localhost:$PORT/" || { echo "Ghost did not start. See $DIR/ghost.log"; exit 1; }

# 4. Content, theme, routes, styles, settings. Then the checks.
python3 "$HERE/configure.py" --port "$PORT" --zip "$ZIP" ${EXPORT:+--export "$EXPORT"}
# The launch copy is already in every export made since the 2026-12-29 launch.
# Loading it again would hide newer edits, so it is off unless asked for.
COPY_OK=1; [ -n "$EXPORT" ] && [ "${BWF_LAUNCH_COPY:-0}" = 1 ] && { python3 "$HERE/apply_copy.py" --port "$PORT" || COPY_OK=0; }
python3 "$HERE/check.py" --port "$PORT"
[ "$COPY_OK" = 1 ] || { echo "The approved copy did not load correctly. See FAIL above."; exit 1; }
echo
echo "Test site: http://localhost:$PORT/"
echo "Launch files: $ZIP"
echo "              $DIR/site-header-styles.html"
echo "              $REPO/ghost-admin/routes.yaml"
