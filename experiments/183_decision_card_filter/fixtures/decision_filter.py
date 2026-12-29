#!/usr/bin/env python3
"""Decision-card escalation filter.

Reads agent status messages (JSON lines on stdin or from a file).
Outputs only messages that need a human decision, validated as cards.

Each message: {"id": str, "type": str, "text": str, "card"?: {...}}
Card schema:  {"question": str, "options": [str, ...] (2-4),
               "recommended": str, "default_if_no_reply": str,
               "blocking_since"?: str}

Exit 0 = success. Prints JSON summary to stdout.
"""
import json, sys, re

DECISION_KEYWORDS = [
    r"\bchoose\b", r"\bdecide\b", r"\bdecision\b", r"\bwhich\s+(option|approach|path)",
    r"\bshould\s+(I|we)\b", r"\bapproval\b", r"\bapprove\b", r"\bblocked\b.*\bwait",
    r"\bneed\s+(your|human)\s+(input|decision|choice)",
    r"\boption\s*[A-D1-4]\b", r"\brecommend\b.*\b(option|approach)",
    r"\bpick\s+(one|between)\b", r"\btrade-?off\b",
]

NON_DECISION_KEYWORDS = [
    r"\bprogress\b.*\bupdate\b", r"\bcompleted\b", r"\bfinished\b", r"\bdone\b",
    r"\bFYI\b", r"\bfor\s+your\s+info", r"\bno\s+action\s+needed\b",
    r"\bretrying\b", r"\bauto-?resolv", r"\bself-?fix", r"\brecovered\b",
]

CARD_REQUIRED = {"question", "options", "recommended", "default_if_no_reply"}

def is_decision(msg):
    text = msg.get("text", "").lower()
    has_card = "card" in msg and isinstance(msg["card"], dict)
    if has_card:
        return True
    for pat in NON_DECISION_KEYWORDS:
        if re.search(pat, text, re.IGNORECASE):
            return False
    for pat in DECISION_KEYWORDS:
        if re.search(pat, text, re.IGNORECASE):
            return True
    return False

def validate_card(card):
    if not isinstance(card, dict):
        return False, "not a dict"
    missing = CARD_REQUIRED - set(card.keys())
    if missing:
        return False, f"missing fields: {missing}"
    opts = card.get("options", [])
    if not isinstance(opts, list) or len(opts) < 2 or len(opts) > 4:
        return False, f"options must be list of 2-4, got {len(opts) if isinstance(opts, list) else type(opts)}"
    if card["recommended"] not in opts:
        return False, "recommended not in options"
    return True, "valid"

def main():
    if len(sys.argv) > 1 and sys.argv[1] != "-":
        with open(sys.argv[1]) as f:
            messages = [json.loads(line) for line in f if line.strip()]
    else:
        messages = [json.loads(line) for line in sys.stdin if line.strip()]

    escalated = []
    suppressed = []
    card_results = []

    for msg in messages:
        if is_decision(msg):
            escalated.append(msg)
            if "card" in msg:
                valid, reason = validate_card(msg["card"])
                card_results.append({"id": msg["id"], "valid": valid, "reason": reason})
        else:
            suppressed.append(msg)

    result = {
        "total_messages": len(messages),
        "escalated": len(escalated),
        "suppressed": len(suppressed),
        "escalated_ids": [m["id"] for m in escalated],
        "suppressed_ids": [m["id"] for m in suppressed],
        "card_validations": card_results,
        "cards_valid": sum(1 for c in card_results if c["valid"]),
        "cards_total": len(card_results),
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
