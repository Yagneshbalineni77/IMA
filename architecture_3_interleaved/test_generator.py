"""
=============================================================================
IMA Generator — Full Test Suite (18 Test Cases across 6 Architectures)
=============================================================================
Tests the intelligent_architecture_selector() function against all 18 cases.
Checks: architecture selected, final pipeline_depth, final arbiter_type.
Run with:  python test_generator.py
=============================================================================
"""

import sys
import json
from generator import intelligent_architecture_selector

# =============================================================================
# COLOUR HELPERS
# =============================================================================
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

def passed():  return f"{GREEN}✅ PASS{RESET}"
def failed():  return f"{RED}❌ FAIL{RESET}"


# =============================================================================
# TEST CASE DEFINITIONS
# =============================================================================
# Each entry: (name, config_dict, expected_dict)
# expected keys: architecture, pipeline_depth, arbiter_type

TEST_CASES = [

    # -------------------------------------------------------------------------
    # ARCHITECTURE 1 — MONOLITHIC (ports == 1)
    # -------------------------------------------------------------------------
    (
        "1.1 Simple Embedded Microcontroller",
        {
            "memory_size": 16, "data_width": 32,
            "num_ports": 1, "read_ports": 1, "write_ports": 1,
            "priority": "power", "clock_frequency": 50,
            "access_pattern": "random", "max_banks": 1,
            "pipeline_depth": 0, "arbiter_type": "none"
        },
        {"architecture": "monolithic", "pipeline_depth": 0, "arbiter_type": "none"},
    ),
    (
        "1.2 Small Sensor Data Buffer",
        {
            "memory_size": 4, "data_width": 8,
            "num_ports": 1, "read_ports": 1, "write_ports": 0,
            "priority": "latency", "clock_frequency": 100,
            "access_pattern": "sequential", "max_banks": 1,
            "pipeline_depth": 0, "arbiter_type": "none"
        },
        {"architecture": "monolithic", "pipeline_depth": 0, "arbiter_type": "none"},
    ),
    (
        "1.3 FPGA Block RAM",
        {
            "memory_size": 32, "data_width": 64,
            "num_ports": 1, "read_ports": 1, "write_ports": 1,
            "priority": "bandwidth", "clock_frequency": 200,
            "access_pattern": "random", "max_banks": 1,
            "pipeline_depth": 1, "arbiter_type": "none"
        },
        {"architecture": "monolithic", "pipeline_depth": 1, "arbiter_type": "none"},
    ),

    # -------------------------------------------------------------------------
    # ARCHITECTURE 2 — BANKED (else / fallthrough)
    # -------------------------------------------------------------------------
    (
        "2.1 Multi-Core SoC (Standard)",
        {
            "memory_size": 64, "data_width": 32,
            "num_ports": 4, "read_ports": 2, "write_ports": 2,
            "priority": "bandwidth", "clock_frequency": 250,
            "access_pattern": "random", "max_banks": 4,
            "pipeline_depth": 0, "arbiter_type": "round_robin"
        },
        {"architecture": "banked", "pipeline_depth": 0, "arbiter_type": "round_robin"},
    ),
    (
        "2.2 DSP with Localized Data",
        {
            "memory_size": 128, "data_width": 64,
            "num_ports": 2, "read_ports": 1, "write_ports": 1,
            "priority": "power", "clock_frequency": 150,
            "access_pattern": "random", "max_banks": 8,
            "pipeline_depth": 0, "arbiter_type": "priority"
        },
        {"architecture": "banked", "pipeline_depth": 0, "arbiter_type": "priority"},
    ),
    (
        "2.3 Audio Processing Buffer",
        {
            "memory_size": 256, "data_width": 16,
            "num_ports": 3, "read_ports": 2, "write_ports": 1,
            "priority": "bandwidth", "clock_frequency": 100,
            "access_pattern": "random", "max_banks": 4,
            "pipeline_depth": 0, "arbiter_type": "age_based"
        },
        {"architecture": "banked", "pipeline_depth": 0, "arbiter_type": "age_based"},
    ),

    # -------------------------------------------------------------------------
    # ARCHITECTURE 3 — INTERLEAVED (sequential + bandwidth)
    # -------------------------------------------------------------------------
    (
        "3.1 GPU Texture Fetcher",
        {
            "memory_size": 512, "data_width": 128,
            "num_ports": 4, "read_ports": 4, "write_ports": 0,
            "priority": "bandwidth", "clock_frequency": 400,
            "access_pattern": "sequential", "max_banks": 16,
            "pipeline_depth": 1, "arbiter_type": "round_robin"
        },
        {"architecture": "interleaved", "pipeline_depth": 1, "arbiter_type": "round_robin"},
    ),
    (
        "3.2 High-Speed DMA Transfer",
        {
            "memory_size": 256, "data_width": 64,
            "num_ports": 2, "read_ports": 1, "write_ports": 1,
            "priority": "bandwidth", "clock_frequency": 500,
            "access_pattern": "sequential", "max_banks": 8,
            "pipeline_depth": 1, "arbiter_type": "round_robin"
        },
        {"architecture": "interleaved", "pipeline_depth": 1, "arbiter_type": "round_robin"},
    ),
    (
        "3.3 Vector Processor Instruction Memory",
        {
            "memory_size": 64, "data_width": 32,
            "num_ports": 2, "read_ports": 2, "write_ports": 0,
            "priority": "bandwidth", "clock_frequency": 300,
            "access_pattern": "sequential", "max_banks": 4,
            "pipeline_depth": 0, "arbiter_type": "round_robin"
        },
        {"architecture": "interleaved", "pipeline_depth": 0, "arbiter_type": "round_robin"},
    ),

    # -------------------------------------------------------------------------
    # ARCHITECTURE 4 — MULTI-PORT (ports >= 4 and clock >= 500)
    # -------------------------------------------------------------------------
    (
        "4.1 Shared AI Scratchpad",
        {
            "memory_size": 1024, "data_width": 64,
            "num_ports": 8, "read_ports": 4, "write_ports": 4,
            "priority": "bandwidth", "clock_frequency": 600,
            "access_pattern": "random", "max_banks": 16,
            "pipeline_depth": 1, "arbiter_type": "round_robin"
        },
        {"architecture": "multi_port", "pipeline_depth": 1, "arbiter_type": "round_robin"},
    ),
    (
        "4.2 High-Speed Network Switch",
        {
            "memory_size": 2048, "data_width": 256,
            "num_ports": 6, "read_ports": 3, "write_ports": 3,
            "priority": "latency", "clock_frequency": 800,
            "access_pattern": "random", "max_banks": 8,
            "pipeline_depth": 2, "arbiter_type": "age_based"
        },
        {"architecture": "multi_port", "pipeline_depth": 2, "arbiter_type": "age_based"},
    ),
    (
        "4.3 Multi-Core CPU Shared Cache",
        {
            "memory_size": 512, "data_width": 64,
            "num_ports": 4, "read_ports": 2, "write_ports": 2,
            "priority": "bandwidth", "clock_frequency": 1000,
            "access_pattern": "random", "max_banks": 8,
            "pipeline_depth": 2, "arbiter_type": "priority"
        },
        {"architecture": "multi_port", "pipeline_depth": 2, "arbiter_type": "priority"},
    ),

    # -------------------------------------------------------------------------
    # ARCHITECTURE 5 — REPLICATED (reads > writes + latency priority)
    # Note: pipeline_depth overridden by clock safety check
    # -------------------------------------------------------------------------
    (
        "5.1 Superscalar CPU Register File",
        {
            "memory_size": 2, "data_width": 64,
            "num_ports": 5, "read_ports": 4, "write_ports": 1,
            "priority": "latency", "clock_frequency": 1200,
            "access_pattern": "random", "max_banks": 1,
            "pipeline_depth": 0, "arbiter_type": "none"
        },
        # clock=1200 >= 1000 → required=2, max(0,2)=2 override
        {"architecture": "replicated", "pipeline_depth": 2, "arbiter_type": "none"},
    ),
    (
        "5.2 DSP Coefficient Table",
        {
            "memory_size": 8, "data_width": 32,
            "num_ports": 6, "read_ports": 6, "write_ports": 0,
            "priority": "latency", "clock_frequency": 500,
            "access_pattern": "random", "max_banks": 1,
            "pipeline_depth": 0, "arbiter_type": "none"
        },
        # clock=500 >= 500 → required=1, max(0,1)=1 override
        {"architecture": "replicated", "pipeline_depth": 1, "arbiter_type": "none"},
    ),
    (
        "5.3 GPU Execution Thread Registers",
        {
            "memory_size": 16, "data_width": 128,
            "num_ports": 3, "read_ports": 2, "write_ports": 1,
            "priority": "latency", "clock_frequency": 1500,
            "access_pattern": "random", "max_banks": 1,
            "pipeline_depth": 0, "arbiter_type": "none"
        },
        # clock=1500 >= 1500 → required=3, max(0,3)=3 override
        {"architecture": "replicated", "pipeline_depth": 3, "arbiter_type": "none"},
    ),

    # -------------------------------------------------------------------------
    # ARCHITECTURE 6 — PIPELINE OVERLAY (very high clock forces override)
    # Base architecture is selected normally; pipeline_depth is overridden.
    # -------------------------------------------------------------------------
    (
        "6.1 3GHz CPU L1 Cache  [base=banked + pipeline override]",
        {
            "memory_size": 32, "data_width": 64,
            "num_ports": 2, "read_ports": 1, "write_ports": 1,
            "priority": "bandwidth", "clock_frequency": 3000,
            "access_pattern": "random", "max_banks": 4,
            "pipeline_depth": 4, "arbiter_type": "round_robin"
        },
        # ports=2, random → banked; clock=3000 >= 1500, required=3, max(4,3)=4
        {"architecture": "banked", "pipeline_depth": 4, "arbiter_type": "round_robin"},
    ),
    (
        "6.2 High-Speed Telecom Buffer  [base=multi_port + pipeline override]",
        {
            "memory_size": 1024, "data_width": 256,
            "num_ports": 4, "read_ports": 2, "write_ports": 2,
            "priority": "bandwidth", "clock_frequency": 2500,
            "access_pattern": "random", "max_banks": 16,
            "pipeline_depth": 5, "arbiter_type": "priority"
        },
        # ports=4, clock=2500>=500 → multi_port; required=3, max(5,3)=5
        {"architecture": "multi_port", "pipeline_depth": 5, "arbiter_type": "priority"},
    ),
    (
        "6.3 Overclocked GPU Shared Memory  [base=interleaved + pipeline override]",
        {
            "memory_size": 256, "data_width": 128,
            "num_ports": 8, "read_ports": 4, "write_ports": 4,
            "priority": "bandwidth", "clock_frequency": 2000,
            "access_pattern": "sequential", "max_banks": 32,
            "pipeline_depth": 3, "arbiter_type": "round_robin"
        },
        # sequential+bandwidth → interleaved; clock=2000>=1500, required=3, max(3,3)=3
        {"architecture": "interleaved", "pipeline_depth": 3, "arbiter_type": "round_robin"},
    ),
]


# =============================================================================
# TEST RUNNER
# =============================================================================

def run_tests():
    print(f"\n{BOLD}{'=' * 70}{RESET}")
    print(f"{BOLD}  IMA GENERATOR — FULL TEST SUITE (18 Cases / 6 Architectures){RESET}")
    print(f"{BOLD}{'=' * 70}{RESET}\n")

    total  = len(TEST_CASES)
    passed_count = 0
    failed_cases = []

    arch_groups = {
        "1": [], "2": [], "3": [],
        "4": [], "5": [], "6": []
    }

    for name, config, expected in TEST_CASES:
        arch_num = name.split(".")[0]
        result = intelligent_architecture_selector(config)

        # Check all three fields
        checks = {
            "architecture":   (result["architecture"],   expected["architecture"]),
            "pipeline_depth": (result["pipeline_depth"], expected["pipeline_depth"]),
            "arbiter_type":   (result["arbiter_type"],   expected["arbiter_type"]),
        }

        all_pass = all(got == exp for got, exp in checks.values())
        status   = passed() if all_pass else failed()

        if all_pass:
            passed_count += 1
        else:
            failed_cases.append(name)

        arch_groups[arch_num].append((name, all_pass, checks))

    # -----------------------------------------------------------------------
    # PRINT BY ARCHITECTURE GROUP
    # -----------------------------------------------------------------------
    arch_labels = {
        "1": "Architecture 1 — MONOLITHIC",
        "2": "Architecture 2 — BANKED",
        "3": "Architecture 3 — INTERLEAVED",
        "4": "Architecture 4 — MULTI-PORT",
        "5": "Architecture 5 — REPLICATED",
        "6": "Architecture 6 — PIPELINE OVERLAY",
    }

    for num, label in arch_labels.items():
        print(f"{CYAN}{BOLD}  {label}{RESET}")
        print(f"  {'-'*60}")
        for name, all_pass, checks in arch_groups[num]:
            status = passed() if all_pass else failed()
            print(f"  {status}  TC {name}")
            if not all_pass:
                for field, (got, exp) in checks.items():
                    if got != exp:
                        print(f"           {RED}↳ {field}: got '{got}' | expected '{exp}'{RESET}")
        print()

    # -----------------------------------------------------------------------
    # SUMMARY
    # -----------------------------------------------------------------------
    print(f"{BOLD}{'=' * 70}{RESET}")
    bar_fill  = int((passed_count / total) * 50)
    bar_empty = 50 - bar_fill
    bar = f"{GREEN}{'█' * bar_fill}{RESET}{'░' * bar_empty}"
    print(f"  [{bar}]  {passed_count}/{total} passed")

    if passed_count == total:
        print(f"\n  {GREEN}{BOLD}🎉 ALL TESTS PASSED — IMA Generator is fully correct!{RESET}\n")
    else:
        print(f"\n  {RED}{BOLD}⚠ {total - passed_count} test(s) failed:{RESET}")
        for fc in failed_cases:
            print(f"     {RED}• TC {fc}{RESET}")
        print()

    return passed_count == total


if __name__ == "__main__":
    ok = run_tests()
    sys.exit(0 if ok else 1)
