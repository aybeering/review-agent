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
    # The input specification - contains a SUBTLE RULE GAP:
    # 1. Yes: "majority vote" (>50%)
    # 2. No: "less than 45%" 
    # GAP: What happens if exactly 45%, 46%, 47%, 48%, 49%, or 50%?
    # These values satisfy NEITHER Yes NOR No - the market cannot resolve!
    # This is easy to miss because both thresholds sound reasonable individually.
    input_spec = """This market measures whether Proposal XYZ passes the community governance vote [1].

Resolves Yes if Proposal XYZ receives a majority vote (more than 50% of participating votes in favor) in the official DAO governance snapshot by June 30, 2026 [2] [3].

Resolves No if Proposal XYZ receives less than 45% of participating votes in favor [4] or if the governance vote does not occur by June 30, 2026 [5]."""

    # Build input state
    input_data = {
        "final_spec_json": {
            "title": "Proposal XYZ passes DAO governance vote",
            "rules": input_spec,
        },
        "title": "Proposal XYZ passes DAO governance vote",
        "rules": input_spec,
        "EndDate": "2026-06-30T23:59:59+00:00",
        "tags": ["Crypto", "DAO", "Governance"],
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
