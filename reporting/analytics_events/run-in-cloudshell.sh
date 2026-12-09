#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: $0 [--environment <env>] [--local-port <port>] [--output-dir <dir>]"
  echo ""
  echo "  Runs the analytics_events export from AWS CloudShell, driving the same two .sql"
  echo "  files as the Python export through psql's \\copy. Same columns, same"
  echo "  analytics_events_<timestamp>.csv / organisations_<timestamp>.csv filenames."
  echo ""
  echo "  CloudShell cannot run 'python -m reporting.analytics_events': pyproject.toml pins"
  echo "  Python >=3.14 and CloudShell ships 3.9 with no poetry, and reporting's database"
  echo "  module imports common.settings, whose required fields (APP_URL, the queue names)"
  echo "  have nothing to do with the export. psql needs neither."
  echo ""
  echo "  Run from a repository checkout in CloudShell, in the same region as the bastion"
  echo "  and database (eu-west-2). No 'aws sso login' or AWS_PROFILE needed - CloudShell"
  echo "  already holds the console role."
  echo ""
  echo "  --environment  Environment name (default: production)"
  echo "  --local-port   Local port for the tunnel (default: 5433)"
  echo "  --output-dir   Directory to write the CSVs to (default: <script dir>/output)"
  exit 1
}

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"

ENVIRONMENT="production"
LOCAL_PORT="5433"
OUTPUT_DIR="$HERE/output"

while [[ $# -gt 0 ]]; do
  case $1 in
    --environment) [[ $# -ge 2 ]] || usage; ENVIRONMENT="$2"; shift 2 ;;
    --local-port)  [[ $# -ge 2 ]] || usage; LOCAL_PORT="$2"; shift 2 ;;
    --output-dir)  [[ $# -ge 2 ]] || usage; OUTPUT_DIR="$2"; shift 2 ;;
    --help|-h)     usage ;;
    *)             usage ;;
  esac
done

CACHE_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/local-transcribe"
PLUGIN_RPM="$CACHE_DIR/session-manager-plugin.rpm"
case "$(uname -m)" in
  aarch64|arm64) PLUGIN_ARCH="linux_arm64" ;;
  *)             PLUGIN_ARCH="linux_64bit" ;;
esac
PLUGIN_URL="https://s3.amazonaws.com/session-manager-downloads/plugin/latest/${PLUGIN_ARCH}/session-manager-plugin.rpm"

in_cloudshell() {
  [[ "${AWS_EXECUTION_ENV:-}" == "CloudShell" || -d /home/cloudshell-user ]]
}

# CloudShell resets everything outside $HOME on each new session, so a missing tool is the
# normal state rather than a misconfiguration: install it and carry on. Elsewhere, a missing
# tool is a real setup problem, so fail the same way connect-to-aws-db.sh does.
ensure_installed() {
  local command_name="$1" install_description="$2"
  shift 2
  if command -v "$command_name" >/dev/null 2>&1; then
    return
  fi
  if ! in_cloudshell; then
    echo "Error: '$command_name' is not installed, and this does not look like CloudShell."
    echo "Either install it, or use reporting/analytics_events/run-with-tunnel.sh instead."
    exit 1
  fi
  echo "Installing ${install_description} (CloudShell resets /usr/bin each session)..." >&2
  "$@"
}

install_session_manager_plugin() {
  # The rpm is cached under $HOME, which CloudShell keeps, so this downloads once and
  # reinstalls in a few seconds on later sessions.
  if [[ ! -s "$PLUGIN_RPM" ]]; then
    mkdir -p "$CACHE_DIR"
    curl --fail --location --silent --show-error --output "${PLUGIN_RPM}.tmp" "$PLUGIN_URL"
    mv "${PLUGIN_RPM}.tmp" "$PLUGIN_RPM"
  fi
  sudo dnf install -y "$PLUGIN_RPM" >/dev/null
}

install_postgresql_client() {
  # Amazon Linux 2023 has carried different postgresql majors over time and only the client
  # is needed here, so take the first package that resolves rather than pinning a version.
  for package in postgresql16 postgresql15 postgresql; do
    if sudo dnf install -y "$package" >/dev/null 2>&1; then
      return
    fi
  done
  echo "Error: could not install a postgresql client. Check what's available with:"
  echo "  dnf search --quiet postgresql"
  exit 1
}

ensure_installed session-manager-plugin "session-manager-plugin" install_session_manager_plugin
ensure_installed psql "the postgresql client" install_postgresql_client

# \copy is a line-oriented psql meta-command, so each query has to collapse onto a single
# line. Only whole-line '--' comments are dropped: the leading comment block in each file
# documents the columns, and keeping the SQL itself verbatim is what makes this export and
# the Python one the same export.
flatten_sql() {
  grep -v '^[[:space:]]*--' "$1" | tr '\n' ' ' | sed -E 's/[[:space:]]+/ /g; s/^ //; s/ $//; s/;$//'
}

EVENTS_QUERY="$(flatten_sql "$HERE/analytics-events.sql")"
ORGANISATIONS_QUERY="$(flatten_sql "$HERE/organisations.sql")"

mkdir -p "$OUTPUT_DIR"
OUTPUT_DIR="$(cd "$OUTPUT_DIR" && pwd)"
# Shared between both files so a single run's exports are easy to pair up, matching
# export.py's timestamp format.
TIMESTAMP="$(date -u +%Y-%m-%d_%H-%M)"
EVENTS_CSV="$OUTPUT_DIR/analytics_events_${TIMESTAMP}.csv"
ORGANISATIONS_CSV="$OUTPUT_DIR/organisations_${TIMESTAMP}.csv"

# One tunnel for both files. HEADER still writes the header row when a query returns
# nothing, so an empty range produces a header-only CSV rather than failing the run - the
# same behaviour write_csv() gives the Python export. COPY's framing differs from Python's
# csv module in two ways that no CSV reader cares about but a byte-for-byte diff against an
# older export would show: LF line endings rather than CRLF, and empty strings written as
# "" rather than left bare.
"$ROOT/connect-to-aws-db.sh" --environment "$ENVIRONMENT" --local-port "$LOCAL_PORT" -- \
  --no-psqlrc --variable ON_ERROR_STOP=1 \
  --command "\copy (${EVENTS_QUERY}) TO '${EVENTS_CSV}' WITH (FORMAT csv, HEADER)" \
  --command "\copy (${ORGANISATIONS_QUERY}) TO '${ORGANISATIONS_CSV}' WITH (FORMAT csv, HEADER)"

echo "" >&2
echo "Wrote:" >&2
echo "  ${EVENTS_CSV}" >&2
echo "  ${ORGANISATIONS_CSV}" >&2
echo "" >&2
echo "Retrieve them with Actions -> Download file, one at a time, using those absolute paths." >&2
echo "" >&2
echo "This is real user/organisation data and the CloudShell home directory persists for" >&2
echo "around 120 days, so delete it once downloaded:" >&2
if [[ "$OUTPUT_DIR" == "$HERE/output" ]]; then
  echo "  reporting/analytics_events/clear-output.sh" >&2
else
  echo "  rm -rf ${OUTPUT_DIR}" >&2
fi
