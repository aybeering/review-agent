#!/usr/bin/env python3
"""Test script to run the review-agent workflow with a real input."""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

# Load environment variables from .env file
from dotenv import load_dotenv

load_dotenv()

from src.graph import run


def main():
    # The input specification about XAU/USD gold price
    input_spec = """This market measures whether the XAU/USD [1] spot gold price touches or exceeds USD 6000 per troy ounce by Mar 1, 2026 (UTC+8) [2] [3].

Resolves Yes if the LBMA Gold Price [4] shows XAU/USD at or above USD 6000 per troy ounce at any time by Mar 1, 2026 (UTC+8) [5] [6].

Resolves No if the threshold is not reached by Mar 1, 2026 (UTC+8) or only appears in non spot instruments [7] or authoritative verification is unavailable [8]."""

    # Build input state
    input_data = {
        "final_spec_json": {
            "title": "XAU/USD spot gold price touches or exceeds USD 6000 by Mar 1, 2026",
            "rules": input_spec,
        },
        "title": "XAU/USD spot gold price touches or exceeds USD 6000 by Mar 1, 2026",
        "rules": input_spec,
        "EndDate": "2026-03-01T00:00:00+08:00",
        "tags": ["Finance", "Commodities", "Gold"],
        "current_time": datetime.now().isoformat(),
    }

    print("=" * 80)
    print("Running Review Agent Workflow")
    print("=" * 80)
    print(f"\nInput Title: {input_data['title']}")
    print(f"\nInput Rules:\n{input_spec}")
    print("\n" + "=" * 80)
    print("Processing...\n")

    try:
        result = run(input_data)

        print("\n" + "=" * 80)
        print("WORKFLOW OUTPUT")
        print("=" * 80)

        # Print key results
        print(f"\n🔍 Domain: {result.get('domain', 'N/A')}")
        print(f"📊 Domain Confidence: {result.get('domain_confidence', 'N/A')}")

        if result.get("expert_profiles"):
            print(f"\n👥 Expert Profiles Generated:")
            for name, profile in result.get("expert_profiles", {}).items():
                print(f"  - {name}: {profile.get('specialty', 'N/A')}")

        if result.get("rule_classes"):
            print(f"\n📋 Rule Classifications:")
            for rule_class in result.get("rule_classes", []):
                print(f"  - {rule_class}")

        print(f"\n✅ Professor A OK: {result.get('A_ok', 'N/A')}")
        if result.get("A_reason"):
            print(f"   Reasons: {result.get('A_reason')}")

        print(f"\n✅ Professor B OK: {result.get('B_ok', 'N/A')}")
        if result.get("B_reason"):
            print(f"   Reasons: {result.get('B_reason')}")

        print(f"\n🚨 Has Commonsense Error: {result.get('final_has_commonsense_error', 'N/A')}")

        if result.get("error_types"):
            print(f"\n❌ Error Types: {result.get('error_types')}")

        if result.get("patch_suggestions"):
            print(f"\n💡 Patch Suggestions:")
            for suggestion in result.get("patch_suggestions", []):
                print(f"  - {suggestion}")

        if result.get("report"):
            print(f"\n📝 Final Report:\n{result.get('report')}")

        # Save full result to file
        output_file = Path("test_output.json")
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False, default=str)
        print(f"\n💾 Full result saved to: {output_file}")

    except Exception as e:
        print(f"\n❌ Error running workflow: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
