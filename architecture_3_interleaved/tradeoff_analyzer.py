"""
=============================================================================
IMA Generator — Tradeoff Analyzer
=============================================================================
Given the selected architecture and config, explains:
  1. Why each rejected architecture was ruled out
  2. A comparison table across all 6 architectures
=============================================================================
"""


# ── Architecture comparison matrix ────────────────────────────────────────
# Scores 1–5: 5=best, 1=worst
ARCH_SCORES = {
    "monolithic": {
        "Bandwidth": 1, "Latency": 5, "Power": 5, "Area": 5,
        "Scalability": 1, "Complexity": 1,
    },
    "banked": {
        "Bandwidth": 3, "Latency": 3, "Power": 3, "Area": 3,
        "Scalability": 3, "Complexity": 2,
    },
    "interleaved": {
        "Bandwidth": 5, "Latency": 3, "Power": 3, "Area": 3,
        "Scalability": 5, "Complexity": 3,
    },
    "multi_port": {
        "Bandwidth": 5, "Latency": 4, "Power": 2, "Area": 2,
        "Scalability": 4, "Complexity": 5,
    },
    "replicated": {
        "Bandwidth": 4, "Latency": 5, "Power": 1, "Area": 1,
        "Scalability": 2, "Complexity": 3,
    },
}

ARCH_NAMES = {
    "monolithic":  "Arch 1 — Monolithic",
    "banked":      "Arch 2 — Banked",
    "interleaved": "Arch 3 — Interleaved",
    "multi_port":  "Arch 4 — Multi-Port",
    "replicated":  "Arch 5 — Replicated",
}

SCORE_BAR = {1: "█░░░░", 2: "██░░░", 3: "███░░", 4: "████░", 5: "█████"}


def _why_rejected(arch, config, selected):
    """Returns a specific rejection reason for each architecture."""
    ports  = config["num_ports"]
    reads  = config["read_ports"]
    writes = config["write_ports"]
    prio   = config["priority"]
    clock  = config["clock_frequency"]
    pat    = config["access_pattern"]

    reasons = {
        "monolithic": (
            f"Requires exactly 1 port — your config has {ports} port(s). "
            "Adding an arbiter and banks gives you superior parallelism."
        ),
        "banked": (
            "Standard block-mapped banking was the fallback. "
            f"Your parameters triggered a more optimized architecture ({selected.upper()}) "
            "that better matches your access pattern and performance target."
        ),
        "interleaved": (
            f"Requires: access_pattern='sequential' AND priority='bandwidth'. "
            f"Your config has pattern='{pat}' and priority='{prio}'. "
            "Interleaving only benefits sequential access — random access would waste the LSB routing."
        ),
        "multi_port": (
            f"Requires: num_ports >= 4 AND clock >= 500 MHz. "
            f"Your config has {ports} port(s) at {clock} MHz. "
            "A full NxM crossbar at this scale would add unnecessary routing complexity."
        ),
        "replicated": (
            f"Requires: read_ports > write_ports AND priority='latency'. "
            f"Your config has {reads}R / {writes}W and priority='{prio}'. "
            "Replication stores multiple copies of data — the area cost is only justified "
            "when reads vastly dominate and absolute minimum latency is critical."
        ),
    }
    return reasons.get(arch, "Not applicable.")


def generate_tradeoff_report(config, result):
    """Generates the full post-detection tradeoff analysis report."""
    selected = result["architecture"]
    lines    = []

    W = 60
    lines.append("=" * W)
    lines.append(f"  POST-DETECTION TRADEOFF ANALYSIS")
    lines.append(f"  Selected: {selected.upper().replace('_', '-')}")
    lines.append("=" * W)

    # ── Why other architectures were rejected ─────────────────────────────
    lines.append("\n  WHY OTHER ARCHITECTURES WERE REJECTED\n")
    lines.append(f"  {'Architecture':<22} {'Decision':<12} Reason")
    lines.append(f"  {'-'*22} {'-'*12} {'-'*20}")

    for arch in ["monolithic", "banked", "interleaved", "multi_port", "replicated"]:
        if arch == selected:
            decision = "✅ SELECTED"
            reason   = "Best match for your parameter combination."
        else:
            decision = "❌ Rejected"
            reason   = _why_rejected(arch, config, selected)

        lines.append(f"\n  {ARCH_NAMES[arch]}")
        lines.append(f"  → Status  : {decision}")
        lines.append(f"  → Reason  : {reason}")

    # ── Comparison table ──────────────────────────────────────────────────
    lines.append(f"\n\n{'=' * W}")
    lines.append("  ARCHITECTURE COMPARISON TABLE")
    lines.append("  (Scores: █████=Best  █░░░░=Worst  ★=Selected)")
    lines.append(f"{'=' * W}\n")

    metrics = ["Bandwidth", "Latency", "Power", "Area", "Scalability", "Complexity"]
    header  = f"  {'Metric':<14}" + "".join(f" {name.split('—')[0].strip():<12}" for name in ARCH_NAMES.values())
    lines.append(header)
    lines.append(f"  {'-'*14}" + (" " + "-"*12) * len(ARCH_NAMES))

    for metric in metrics:
        row = f"  {metric:<14}"
        for arch in ARCH_NAMES:
            score = ARCH_SCORES.get(arch, {}).get(metric, 0)
            bar   = SCORE_BAR.get(score, "?????")
            star  = "★" if arch == selected else " "
            row  += f" {star}{bar:<11}"
        lines.append(row)

    # ── Key insight ───────────────────────────────────────────────────────
    lines.append(f"\n{'=' * W}")
    lines.append("  KEY DESIGN INSIGHT")
    lines.append(f"{'=' * W}")

    insights = {
        "monolithic":  (
            "Zero overhead. Ideal for embedded/low-power systems where a single "
            "master accesses memory. No arbiter, no bank decoder — pure SRAM."
        ),
        "banked":      (
            "Best general-purpose choice. Block mapping keeps related data co-located "
            "in one bank, reducing cross-bank traffic. Suitable for most SoC designs."
        ),
        "interleaved": (
            "Maximum sequential bandwidth. Sequential addresses spread across N banks "
            "fire in parallel — N× bandwidth multiplier with zero extra logic (LSB wires)."
        ),
        "multi_port":  (
            "Maximum concurrency. A full P×N crossbar routes every port to every bank. "
            "Essential for AI accelerators and high-frequency shared caches where "
            "random conflicts must be resolved cycle-by-cycle."
        ),
        "replicated":  (
            "Minimum read latency. Each reader gets its own private copy of the data — "
            "no arbitration, no waiting. Write broadcasts keep all copies coherent. "
            "Area cost is justified only in latency-critical register files."
        ),
    }
    lines.append(f"\n  {insights.get(selected, '')}\n")

    # ── Pipeline overlay note ─────────────────────────────────────────────
    user_pd     = config["pipeline_depth"]
    final_pd    = result["pipeline_depth"]
    if final_pd > user_pd:
        lines.append(f"  ⚠  PIPELINE OVERRIDE APPLIED")
        lines.append(f"  Your clock ({config['clock_frequency']} MHz) requires pipeline_depth={final_pd}.")
        lines.append(f"  User requested {user_pd} — overridden to prevent timing violations.\n")

    return "\n".join(lines)
