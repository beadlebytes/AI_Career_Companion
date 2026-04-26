#!/usr/bin/env bash
# tests/round3_smoke.sh — Round-3 end-to-end smoke harness.
#
# Walks the resume-import + tailor chains against the deterministic mock
# adapter and asserts the canonical artifacts (Master_Resume.md,
# Skills_Master.md, story seeds, resume-tailored.md) get written with the
# right shape. Designed to be re-runnable: it uses a fresh slug so it
# doesn't clobber a real application folder.
#
# Usage:  bash tests/round3_smoke.sh
# Exit:   0 = all passed, non-zero = first failing check
set -u  # don't set -e — we want to count failures
cd "$(dirname "$0")/.."

PY=python3
ROOT="$(pwd)"
SLUG="smoke-round3-co"
APP_DIR="vault/300-Applications/${SLUG}"
RESUME_FIXTURE="tests/fixtures/resumes/sample_resume.md"
JD_FIXTURE="tests/fixtures/jds/sample_identity_engineer.txt"

PASS=0
FAIL=0

ok()   { echo "  ✅ $*"; PASS=$((PASS+1)); }
nope() { echo "  ❌ $*"; FAIL=$((FAIL+1)); }

# ---------------------------------------------------------------------------
header() { printf "\n=== %s ===\n" "$*"; }

# ---------------------------------------------------------------------------
header "0. preflight"
$PY -c "from runtime.kernel import load_kernel; k = load_kernel(); print('active family:', k.models.active_family)" \
    | grep -q "active family: mock" && ok "active model family is mock" \
    || nope "active model family is NOT mock — set models.family=mock in config/user.yaml"

[[ -f "$RESUME_FIXTURE" ]] && ok "resume fixture present" || nope "resume fixture missing: $RESUME_FIXTURE"
[[ -f "$JD_FIXTURE"     ]] && ok "JD fixture present"     || nope "JD fixture missing: $JD_FIXTURE"

# ---------------------------------------------------------------------------
header "1. clean prior smoke artifacts"
# Reset lock to released sentinel; remove prior application folder so the test
# starts clean. Master_Resume / Skills_Master are intentionally preserved
# across runs (idempotent overwrite).
LOCK_FILE=".runs/_locks/app:${SLUG}.lock"
if [[ -f "$LOCK_FILE" ]]; then
    echo '{"released": true}' > "$LOCK_FILE" && ok "released stale lock" || nope "couldn't reset lock"
fi
if [[ -d "$APP_DIR" ]]; then
    rm -rf "$APP_DIR" && ok "removed prior $APP_DIR" || nope "couldn't remove $APP_DIR"
fi

# ---------------------------------------------------------------------------
header "2. resume-import"
$PY career.py import --file "$RESUME_FIXTURE" --overwrite > /tmp/import.out 2>&1
RC=$?
if [[ $RC -eq 0 ]]; then
    ok "career import exited 0"
else
    nope "career import RC=$RC"
    cat /tmp/import.out | tail -20
fi

[[ -f "vault/200-Profile/Master_Resume.md" ]] \
    && ok "Master_Resume.md written" \
    || nope "Master_Resume.md NOT written"
[[ -f "vault/200-Profile/Skills_Master.md" ]] \
    && ok "Skills_Master.md written" \
    || nope "Skills_Master.md NOT written"

STORY_COUNT=$(ls vault/200-Profile/stories/*.md 2>/dev/null | wc -l)
[[ $STORY_COUNT -ge 1 ]] \
    && ok "story seeds written ($STORY_COUNT)" \
    || nope "no story seeds written"

# Master_Resume should have at least one role bullet
grep -q "^- " vault/200-Profile/Master_Resume.md \
    && ok "Master_Resume has bullets" \
    || nope "Master_Resume missing bullets"

# ---------------------------------------------------------------------------
header "3. intake JD"
# Re-write the JD fixture with the smoke-only company name so it gets a
# unique slug.
SMOKE_JD=$(mktemp /tmp/smoke_jd_XXXX.txt)
sed "s/Acme Federal Credit Union/Smoke Round3 Co/g" "$JD_FIXTURE" > "$SMOKE_JD"

$PY career.py intake --file "$SMOKE_JD" --source LinkedIn --force > /tmp/intake.out 2>&1
RC=$?
if [[ $RC -eq 0 ]]; then
    ok "career intake exited 0"
else
    nope "career intake RC=$RC"
    cat /tmp/intake.out | tail -20
fi

# Intake derived slug from company — confirm it's our smoke slug
INTAKE_SLUG=$(grep -oE "company_slug: *[a-z0-9-]+" vault/300-Applications/*/Job_Analysis.md 2>/dev/null \
              | grep "smoke-round3" | head -1 | awk '{print $2}')
if [[ -n "$INTAKE_SLUG" ]]; then
    SLUG="$INTAKE_SLUG"
    APP_DIR="vault/300-Applications/${SLUG}"
    ok "intake produced slug: $SLUG"
else
    nope "intake produced no smoke-round3 slug"
fi

[[ -f "$APP_DIR/Job_Analysis.md" ]] \
    && ok "Job_Analysis.md written for $SLUG" \
    || nope "Job_Analysis.md NOT written for $SLUG"

grep -q "^status: 📋 Intake Complete" "$APP_DIR/Job_Analysis.md" \
    && ok "Job_Analysis status = Intake Complete" \
    || nope "Job_Analysis status not 'Intake Complete'"

grep -q "^jd_keywords:" "$APP_DIR/Job_Analysis.md" \
    && ok "Job_Analysis has jd_keywords frontmatter" \
    || nope "Job_Analysis missing jd_keywords"

INTAKE_RUNS=$(grep -c "  agent: intake" "$APP_DIR/Job_Analysis.md")
[[ $INTAKE_RUNS -ge 1 ]] \
    && ok "intake run_history entry present" \
    || nope "intake run_history entry missing"

# ---------------------------------------------------------------------------
header "4. tailor"
LOCK_FILE=".runs/_locks/app:${SLUG}.lock"
[[ -f "$LOCK_FILE" ]] && echo '{"released": true}' > "$LOCK_FILE"

$PY career.py tailor --slug "$SLUG" --top-k 8 --drop-threshold 0.30 > /tmp/tailor.out 2>&1
RC=$?
if [[ $RC -eq 0 ]]; then
    ok "career tailor exited 0"
else
    nope "career tailor RC=$RC"
    cat /tmp/tailor.out | tail -25
fi

TAILORED="$APP_DIR/resume-tailored.md"
[[ -f "$TAILORED" ]] \
    && ok "resume-tailored.md written" \
    || nope "resume-tailored.md NOT written"

if [[ -f "$TAILORED" ]]; then
    grep -q "^type: tailored_resume" "$TAILORED" \
        && ok "tailored frontmatter type=tailored_resume" \
        || nope "tailored frontmatter wrong type"

    grep -q "^bullets_kept: " "$TAILORED" \
        && ok "tailored frontmatter has bullets_kept" \
        || nope "tailored frontmatter missing bullets_kept"

    grep -q "^bullets_rewritten: " "$TAILORED" \
        && ok "tailored frontmatter has bullets_rewritten" \
        || nope "tailored frontmatter missing bullets_rewritten"

    grep -q "^summary_replaced: true" "$TAILORED" \
        && ok "tailored summary was replaced" \
        || nope "tailored summary NOT replaced"

    grep -q "^injected_keywords:" "$TAILORED" \
        && ok "tailored has injected_keywords" \
        || nope "tailored missing injected_keywords"

    BULLET_COUNT=$(grep -c "^- " "$TAILORED")
    [[ $BULLET_COUNT -ge 3 ]] \
        && ok "tailored has $BULLET_COUNT bullets" \
        || nope "tailored has only $BULLET_COUNT bullets (expected >= 3)"
fi

# Job_Analysis should now show Tailored status
grep -q "^status: 📝 Tailored" "$APP_DIR/Job_Analysis.md" \
    && ok "Job_Analysis status = Tailored" \
    || nope "Job_Analysis status not 'Tailored'"

# Both intake AND tailor entries should be in run_history
TAILOR_RUNS=$(grep -c "  agent: tailor" "$APP_DIR/Job_Analysis.md")
[[ $TAILOR_RUNS -ge 1 ]] \
    && ok "tailor run_history entry appended" \
    || nope "tailor run_history entry missing"

INTAKE_RUNS=$(grep -c "  agent: intake" "$APP_DIR/Job_Analysis.md")
[[ $INTAKE_RUNS -ge 1 ]] \
    && ok "intake run_history entry preserved through tailor" \
    || nope "intake run_history entry was wiped by tailor"

# ---------------------------------------------------------------------------
header "5. tailor — dropped role omitted"
# The mock bullet-rank assigns score 0.20 to the bottom-third of bullets,
# which falls below the 0.30 threshold. Sample resume's "Senior Systems
# Engineer — Beta LLC" role has both bullets in the bottom third, so the
# entire role should be omitted from the tailored resume.
if [[ -f "$TAILORED" ]]; then
    if grep -q "Beta LLC" "$TAILORED"; then
        nope "Beta LLC role was NOT dropped (both bullets should have scored < 0.30)"
    else
        ok "Beta LLC role correctly dropped (all bullets below threshold)"
    fi
fi

# ---------------------------------------------------------------------------
header "6. tailor — re-run idempotency"
[[ -f "$LOCK_FILE" ]] && echo '{"released": true}' > "$LOCK_FILE"
$PY career.py tailor --slug "$SLUG" > /tmp/tailor2.out 2>&1
RC=$?
[[ $RC -eq 0 ]] && ok "tailor re-run exited 0" || nope "tailor re-run RC=$RC"

# After re-run, run_history should have at least 2 tailor entries
TAILOR_RUNS=$(grep -c "  agent: tailor" "$APP_DIR/Job_Analysis.md")
[[ $TAILOR_RUNS -ge 2 ]] \
    && ok "run_history accumulated $TAILOR_RUNS tailor entries" \
    || nope "run_history only $TAILOR_RUNS tailor entries (expected >= 2)"

# ---------------------------------------------------------------------------
header "7. cleanup"
rm -f "$SMOKE_JD"
ok "removed temp JD"

# ---------------------------------------------------------------------------
echo ""
echo "============================="
echo " Round-3 smoke: $PASS passed, $FAIL failed"
echo "============================="
[[ $FAIL -eq 0 ]] && exit 0 || exit 1
