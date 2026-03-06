"""
=============================================================================
IMA Generator — Random Fuzz Tester
=============================================================================
Generates N random valid configs and runs them through the decision engine.
Checks: no crashes, valid architecture returned, pipeline_depth >= required.
Run with:  python fuzz_test.py
=============================================================================
"""

import random
import math
import sys
from generator import intelligent_architecture_selector

# ── Valid option pools matching config.json schema ─────────────────────────

MEMORY_SIZES  = [2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048]
DATA_WIDTHS   = [8, 16, 32, 64, 128, 256]
PRIORITIES    = ["bandwidth", "latency", "power"]
PATTERNS      = ["sequential", "random"]
MAX_BANKS     = [1, 2, 4, 8, 16, 32]
ARBITER_TYPES = ["round_robin", "priority", "age_based", "none"]
CLOCKS        = [50, 100, 150, 200, 250, 300, 400, 500,
                 600, 800, 1000, 1200, 1500, 2000, 2500, 3000]
VALID_ARCHS   = {"monolithic", "banked", "interleaved", "multi_port", "replicated"}

GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

NUM_TESTS = 200
SEED      = 42


def random_config(rng):
    num_ports = rng.randint(1, 8)
    read_ports  = rng.randint(0, num_ports)
    write_ports = num_ports - read_ports         # keep total consistent
    return {
        "memory_size":    rng.choice(MEMORY_SIZES),
        "data_width":     rng.choice(DATA_WIDTHS),
        "num_ports":      num_ports,
        "read_ports":     read_ports,
        "write_ports":    write_ports,
        "priority":       rng.choice(PRIORITIES),
        "clock_frequency":rng.choice(CLOCKS),
        "access_pattern": rng.choice(PATTERNS),
        "max_banks":      rng.choice(MAX_BANKS),
        "pipeline_depth": rng.randint(0, 5),
        "arbiter_type":   rng.choice(ARBITER_TYPES),
    }


def required_pipeline(clock):
    if   clock >= 1500: return 3
    elif clock >= 1000: return 2
    elif clock >=  500: return 1
    return 0


def validate(config, result, idx):
    errors = []

    # 1. Architecture must be a known value
    if result["architecture"] not in VALID_ARCHS:
        errors.append(f"Unknown architecture: '{result['architecture']}'")

    # 2. pipeline_depth must be >= clock-required minimum
    req = required_pipeline(config["clock_frequency"])
    if result["pipeline_depth"] < req:
        errors.append(
            f"pipeline_depth={result['pipeline_depth']} < required={req} "
            f"for clock={config['clock_frequency']}MHz")

    # 3. Monolithic must always get arbiter=none
    if result["architecture"] == "monolithic" and result["arbiter_type"] != "none":
        errors.append(f"Monolithic got arbiter='{result['arbiter_type']}' (must be 'none')")

    # 4. Replicated must always get arbiter=none
    if result["architecture"] == "replicated" and result["arbiter_type"] != "none":
        errors.append(f"Replicated got arbiter='{result['arbiter_type']}' (must be 'none')")

    # 5. Interleaved banks must be a power of 2
    if result["architecture"] == "interleaved":
        nb = result["num_banks"]
        if nb < 1 or (nb & (nb - 1)) != 0:
            errors.append(f"Interleaved num_banks={nb} is not a power of 2")

    # 6. ADDR_WIDTH must be positive and plausible
    if result["addr_width"] < 1 or result["addr_width"] > 32:
        errors.append(f"addr_width={result['addr_width']} out of plausible range [1,32]")

    # 7. Single port must always → monolithic
    if config["num_ports"] == 1 and result["architecture"] != "monolithic":
        errors.append(
            f"num_ports=1 must select monolithic, got '{result['architecture']}'")

    return errors


def run_fuzz():
    print(f"\n{BOLD}{'=' * 65}{RESET}")
    print(f"{BOLD}  IMA GENERATOR — RANDOM FUZZ TEST ({NUM_TESTS} cases){RESET}")
    print(f"{BOLD}{'=' * 65}{RESET}\n")

    rng   = random.Random(SEED)
    passed = 0
    failed = 0
    errors_log = []
    arch_dist  = {}

    for i in range(NUM_TESTS):
        config = random_config(rng)
        try:
            result = intelligent_architecture_selector(config)
        except Exception as e:
            failed += 1
            errors_log.append((i + 1, config, [f"EXCEPTION: {e}"]))
            continue

        errs = validate(config, result, i + 1)
        arch = result.get("architecture", "?")
        arch_dist[arch] = arch_dist.get(arch, 0) + 1

        if errs:
            failed += 1
            errors_log.append((i + 1, config, errs))
        else:
            passed += 1

    # ── Print failures ────────────────────────────────────────────────────
    if errors_log:
        print(f"{RED}{BOLD}  FAILURES:{RESET}\n")
        for idx, cfg, errs in errors_log[:10]:   # show first 10
            print(f"  {RED}● Test #{idx}{RESET}")
            for e in errs:
                print(f"    ↳ {e}")
            print(f"    Config: ports={cfg['num_ports']}, clock={cfg['clock_frequency']}, "
                  f"pattern={cfg['access_pattern']}, priority={cfg['priority']}")
        if len(errors_log) > 10:
            print(f"  ... and {len(errors_log) - 10} more failures\n")

    # ── Architecture distribution ─────────────────────────────────────────
    print(f"{CYAN}  ARCHITECTURE DISTRIBUTION (across {NUM_TESTS} random configs):{RESET}")
    for arch, count in sorted(arch_dist.items(), key=lambda x: -x[1]):
        bar = "█" * int(count / NUM_TESTS * 40)
        pct = count / NUM_TESTS * 100
        print(f"  {arch:<14} {bar:<40} {count:>3}  ({pct:.1f}%)")

    # ── Summary ───────────────────────────────────────────────────────────
    print()
    bar_fill  = int((passed / NUM_TESTS) * 50)
    bar       = f"{GREEN}{'█' * bar_fill}{RESET}{'░' * (50 - bar_fill)}"
    print(f"  [{bar}]  {passed}/{NUM_TESTS} passed")

    if failed == 0:
        print(f"\n  {GREEN}{BOLD}🎉 ALL {NUM_TESTS} RANDOM TESTS PASSED — Generator is robust!{RESET}\n")
    else:
        print(f"\n  {RED}{BOLD}⚠  {failed} test(s) failed.{RESET}\n")

    return failed == 0


if __name__ == "__main__":
    ok = run_fuzz()
    sys.exit(0 if ok else 1)
