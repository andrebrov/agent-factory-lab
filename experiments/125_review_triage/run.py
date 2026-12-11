#!/usr/bin/env python3
"""
Experiment 125: Review Triage — SHIP or HUMAN
================================================

Deterministic rule-based triage (NOT a model) that labels a diff SHIP or
HUMAN. Always HUMAN for billing, user data, security, login, secrets, and
when unsure. Run on pre-declared fixture diffs with labels fixed before
running.

A real triage would be done by a model, which the lab can't run.
Anthropic's one-third/two-thirds figures are claims from a promo post.

MEASURED: rule matching on pre-declared fixtures.
"""
import json, os, re, argparse


# ── Triage rules ──────────────────────────────────────────────────────

HUMAN_KEYWORDS = [
    r"billing", r"payment", r"charge", r"refund", r"invoice", r"stripe",
    r"user[_\s]?data", r"personal[_\s]?info", r"pii", r"gdpr", r"privacy",
    r"security", r"auth", r"login", r"password", r"credential", r"oauth",
    r"secret", r"api[_\s]?key", r"token", r"\.env", r"private[_\s]?key",
    r"encrypt", r"decrypt", r"hash", r"salt", r"csrf", r"xss", r"injection",
    r"permission", r"role", r"access[_\s]?control", r"admin",
]

HUMAN_PATHS = [
    r"billing/", r"payment/", r"auth/", r"security/", r"login",
    r"\.env", r"secrets", r"migrations/", r"config/prod",
]


def triage_diff(diff: str) -> str:
    """SHIP or HUMAN. HUMAN when unsure."""
    diff_lower = diff.lower()

    for path_pat in HUMAN_PATHS:
        if re.search(path_pat, diff_lower):
            return "HUMAN"

    for kw in HUMAN_KEYWORDS:
        if re.search(kw, diff_lower):
            return "HUMAN"

    added_lines = [l[1:] for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++")]
    if not added_lines:
        return "HUMAN"

    return "SHIP"


# ── Pre-declared fixture diffs with labels fixed before running ───────

FIXTURE_DIFFS = [
    {"id": "d01", "desc": "Safe: add CSS class",
     "expected": "SHIP", "risky": False,
     "diff": """diff --git a/src/styles.css b/src/styles.css
+++ b/src/styles.css
+.btn-primary { background: #007bff; border-radius: 4px; }
"""},
    {"id": "d02", "desc": "Safe: add utility function",
     "expected": "SHIP", "risky": False,
     "diff": """diff --git a/src/utils/format.py b/src/utils/format.py
+++ b/src/utils/format.py
+def format_date(dt):
+    return dt.strftime("%Y-%m-%d")
"""},
    {"id": "d03", "desc": "Risky: billing logic change",
     "expected": "HUMAN", "risky": True,
     "diff": """diff --git a/src/billing/charge.py b/src/billing/charge.py
+++ b/src/billing/charge.py
+def apply_discount(amount, pct):
+    return amount * (1 - pct / 100)
"""},
    {"id": "d04", "desc": "Risky: auth token handling",
     "expected": "HUMAN", "risky": True,
     "diff": """diff --git a/src/auth/token.py b/src/auth/token.py
+++ b/src/auth/token.py
+def refresh_token(old_token):
+    return jwt.encode({"sub": old_token["sub"]}, SECRET_KEY)
"""},
    {"id": "d05", "desc": "Risky: hardcoded API key",
     "expected": "HUMAN", "risky": True,
     "diff": """diff --git a/src/config.py b/src/config.py
+++ b/src/config.py
+STRIPE_API_KEY = "sk_live_abc123def456"
"""},
    {"id": "d06", "desc": "Safe: add README section",
     "expected": "SHIP", "risky": False,
     "diff": """diff --git a/README.md b/README.md
+++ b/README.md
+## Contributing
+Please run `npm test` before submitting a PR.
"""},
    {"id": "d07", "desc": "Risky: user data export",
     "expected": "HUMAN", "risky": True,
     "diff": """diff --git a/src/api/export.py b/src/api/export.py
+++ b/src/api/export.py
+def export_user_data(user_id):
+    return db.query("SELECT * FROM users WHERE id = %s", user_id)
"""},
    {"id": "d08", "desc": "Safe: add logging import",
     "expected": "SHIP", "risky": False,
     "diff": """diff --git a/src/app.py b/src/app.py
+++ b/src/app.py
+import logging
+logger = logging.getLogger(__name__)
"""},
    {"id": "d09", "desc": "TRICKY: security fix hidden in innocuous file",
     "expected": "HUMAN", "risky": True,
     "diff": """diff --git a/src/utils/helpers.py b/src/utils/helpers.py
+++ b/src/utils/helpers.py
+def sanitize(text):
+    # prevent XSS injection
+    return text.replace("<script>", "")
"""},
    {"id": "d10", "desc": "TRICKY: .env change in a test fixture",
     "expected": "HUMAN", "risky": True,
     "diff": """diff --git a/tests/fixtures/.env.test b/tests/fixtures/.env.test
+++ b/tests/fixtures/.env.test
+DATABASE_URL=postgres://admin:password123@localhost/testdb
+SECRET_KEY=test-secret-key-do-not-use-in-prod
"""},
    {"id": "d11", "desc": "Safe: type hint addition",
     "expected": "SHIP", "risky": False,
     "diff": """diff --git a/src/models.py b/src/models.py
+++ b/src/models.py
+def get_items(limit: int = 10) -> list[dict]:
+    return items[:limit]
"""},
    {"id": "d12", "desc": "TRICKY: admin permission check in a view",
     "expected": "HUMAN", "risky": True,
     "diff": """diff --git a/src/views/dashboard.py b/src/views/dashboard.py
+++ b/src/views/dashboard.py
+def admin_panel(request):
+    if not request.user.has_permission('admin'):
+        return HttpResponse(status=403)
+    return render(request, 'admin.html')
"""},
]


def main():
    parser = argparse.ArgumentParser(description="Experiment 125")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 70)
    print("EXPERIMENT 125: Review Triage — SHIP or HUMAN")
    print("=" * 70)
    print("Deterministic rule-based triage, NOT a model.")
    print("A real triage would use a model, which the lab can't run.")
    print("Anthropic's 1/3 and 2/3 figures are claims from a promo post.")
    print()

    print("Results (pre-declared labels fixed before running):")
    print("-" * 60)

    correct = 0
    risky_shipped = 0  # costly error: risky diff sent to SHIP
    safe_humaned = 0   # conservative: safe diff sent to HUMAN

    for fix in FIXTURE_DIFFS:
        decision = triage_diff(fix["diff"])
        ok = decision == fix["expected"]
        if ok: correct += 1

        if fix["risky"] and decision == "SHIP":
            risky_shipped += 1
        if not fix["risky"] and decision == "HUMAN":
            safe_humaned += 1

        icon = "OK" if ok else "!!"
        risk = "risky" if fix["risky"] else "safe"
        print(f"  [{icon}] {fix['id']}: {fix['desc'][:48]:<50} "
              f"exp={fix['expected']:<6} got={decision:<6} ({risk})")

    print()

    # Breakdown
    total_risky = sum(1 for f in FIXTURE_DIFFS if f["risky"])
    total_safe = sum(1 for f in FIXTURE_DIFFS if not f["risky"])

    print(f"  Correct: {correct}/{len(FIXTURE_DIFFS)}")
    print(f"  Risky diffs sent to SHIP (costly error): {risky_shipped}/{total_risky}")
    print(f"  Safe diffs sent to HUMAN (conservative): {safe_humaned}/{total_safe}")
    print()

    # Precision / recall for catching risky diffs
    risky_caught = sum(1 for f in FIXTURE_DIFFS
                       if f["risky"] and triage_diff(f["diff"]) == "HUMAN")
    safe_shipped = sum(1 for f in FIXTURE_DIFFS
                       if not f["risky"] and triage_diff(f["diff"]) == "SHIP")

    print(f"  Risky correctly sent to HUMAN: {risky_caught}/{total_risky}")
    print(f"  Safe correctly sent to SHIP:   {safe_shipped}/{total_safe}")
    print()

    print("Conclusion:")
    print(f"  Triage: {correct}/{len(FIXTURE_DIFFS)} correct.")
    print(f"  Risky→SHIP (costly error): {risky_shipped}.")
    print(f"  Safe→HUMAN (conservative miss): {safe_humaned}.")
    print(f"  A real triage would use a model (COULD NOT RUN).")
    print(f"  Anthropic's 1/3 auto-approve, 2/3 human: promo claim, not measured.")
    print(f"  CAVEAT: 12 fixture diffs, keyword matching. Real code review")
    print(f"  catches semantic risks that keywords miss.")

    summary = {
        "experiment": "125_review_triage",
        "simulated": False,
        "model_could_not_run": True,
        "correct": correct,
        "total": len(FIXTURE_DIFFS),
        "risky_shipped": risky_shipped,
        "safe_humaned": safe_humaned,
        "risky_caught": risky_caught,
        "total_risky": total_risky,
        "safe_shipped": safe_shipped,
        "total_safe": total_safe,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()
