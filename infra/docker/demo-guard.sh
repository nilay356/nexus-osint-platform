#!/usr/bin/env sh
# demo-guard: blocks real PII / real secrets from entering demo fixtures, CI, or git.
# Fails (exit 1) when:
#   1. DEMO_MODE is explicitly set to a falsy value in a demo context, or
#   2. .env.example contains a real-looking secret, or
#   3. Tracked/demo files match real-PII patterns (AWS keys, SSN, live private keys).
# Usage: sh infra/docker/demo-guard.sh [--strict]
set -eu

FAIL=0
STRICT=0
if [ "${1:-}" = "--strict" ]; then STRICT=1; fi

say() { printf '%s\n' "$1"; }
fail() { printf 'GUARD-FAIL: %s\n' "$1"; FAIL=1; }

# ── 1. DEMO_MODE must not be disabled in demo guard context ──
if [ "${DEMO_MODE:-true}" = "false" ] || [ "${DEMO_MODE:-true}" = "0" ]; then
  fail "DEMO_MODE=${DEMO_MODE} — demo-guard requires DEMO_MODE=true (real backends need explicit prod deploy)."
fi

# ── 2. .env.example must contain only placeholders ──
if [ -f .env.example ]; then
  # Real-looking secrets: AWS AKIA keys, GitHub tokens, long base64 blobs, BEGIN PRIVATE KEY.
  if grep -rEnE '(AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|xox[bap]-|-----BEGIN (RSA )?PRIVATE KEY-----)' .env.example 2>/dev/null; then
    fail ".env.example contains a real-looking secret pattern."
  else
    say "GUARD-OK: .env.example has no real-secret patterns."
  fi
  # Every placeholder secret must look like a placeholder.
  if grep -E '^(JWT_SECRET|API_KEY_SALT|POSTGRES_PASSWORD)=' .env.example | grep -vEi 'changeme|example|placeholder|demo|local-only|test' >/dev/null 2>&1; then
    fail ".env.example secret does not look like a placeholder (must contain changeme/example/demo/local-only)."
  else
    say "GUARD-OK: .env.example secrets are placeholders."
  fi
else
  fail ".env.example missing."
fi

# ── 3. Scan demo/seed/docs fixtures for real PII ──
# Patterns: US SSN (###-##-####, excluding 000/666/9xx and docs examples 123-45-6789),
# AWS access keys, private key blocks. Scans only committed fixture paths.
SCAN_PATHS=""
for p in infra/seed docs/DEMO_MODE.md docs/SECURITY.md .env.example; do
  if [ -e "$p" ]; then SCAN_PATHS="$SCAN_PATHS $p"; fi
done
if [ -n "$SCAN_PATHS" ]; then
  # shellcheck disable=SC2086
  if grep -rEnE --exclude-dir=node_modules --exclude-dir=.next \
      -e '(AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16})' \
      -e '-----BEGIN (RSA )?PRIVATE KEY-----' \
      $SCAN_PATHS 2>/dev/null; then
    fail "Real credential pattern found in demo/seed files."
  else
    say "GUARD-OK: no credential patterns in seed/demo files."
  fi
  # SSN check (allow the canonical documentation examples 123-45-6789 and 000-00-0000;
  # ignore 000/666/9xx area numbers which are never validly issued).
  # Portable ERE only (no PCRE lookahead): match shape, then filter safe cases.
  # shellcheck disable=SC2086
  SSN_HITS=$(grep -rEn --exclude-dir=node_modules --exclude-dir=.next \
      -e '\b[0-9]{3}-[0-9]{2}-[0-9]{4}\b' \
      $SCAN_PATHS 2>/dev/null | grep -v '123-45-6789' | grep -v '000-00-0000' | grep -vE '\b(000|666|9[0-9]{2})-' || true)
  if [ -n "$SSN_HITS" ]; then
    printf '%s\n' "$SSN_HITS"
    fail "SSN-like pattern found in demo/seed files."
  else
    say "GUARD-OK: no SSN-like patterns in seed/demo files."
  fi
else
  say "GUARD-OK: no seed paths to scan (skipped)."
fi

# ── 4. Strict: also scan full tree for accidentally committed .env ──
if [ "$STRICT" = "1" ]; then
  if [ -f .env ]; then
    fail "Strict: .env present in working tree — never commit it (it is gitignored)."
  else
    say "GUARD-OK: no .env file present."
  fi
fi

if [ "$FAIL" = "1" ]; then
  say "demo-guard: FAILED — real PII/secret risk. Fix before merging."
  exit 1
fi
say "demo-guard: PASSED."
