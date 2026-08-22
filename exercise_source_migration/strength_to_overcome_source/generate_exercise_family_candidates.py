from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

WORKSPACE = Path(__file__).resolve().parent
SOURCE_PATH = WORKSPACE / "staging" / "exercise_records_clean.json"
JSON_OUTPUT_PATH = WORKSPACE / "staging" / "exercise_family_candidates.json"
MARKDOWN_OUTPUT_PATH = WORKSPACE / "staging" / "exercise_family_candidates.md"

# Rules identify the movement phrase, not the equipment or loading variation.
# Overlapping rules are deliberately retained so compound movements become review items.
FAMILY_RULES: list[tuple[str, str, str, str]] = [
    ("dead bug", r"\bdead[- ]?bug\b", "high", "All dead bug variations share the dead-bug anti-extension pattern."),
    ("bird dog", r"\bbird[- ]?dog\b", "high", "All bird-dog variations share the quadruped contralateral pattern."),
    ("v-up", r"\bv[- ]?ups?\b", "high", "All V-up variations share trunk-flexion mechanics."),
    ("heel tap", r"\bheel taps?\b", "high", "The canonical movement phrase is heel tap."),
    ("flutter kick", r"\bflutter kicks?\b", "high", "The canonical movement phrase is flutter kick."),
    ("knee tuck", r"\bknee tucks?\b", "high", "All knee-tuck variations share trunk-flexion mechanics."),
    ("pike", r"\bpikes?\b", "medium", "Pike variations share the pike trunk/hip-flexion pattern."),
    ("l-sit", r"\bl[- ]?sits?\b", "high", "The canonical movement phrase is L-sit."),
    ("pullover", r"\bpullovers?\b", "medium", "Pullover variants share shoulder-extension mechanics."),
    ("dead hang", r"\bdead hangs?\b", "high", "The canonical movement phrase is dead hang."),
    ("wall sit", r"\bwall sits?\b", "high", "The canonical movement phrase is wall sit."),
    ("reverse nordic", r"\breverse nordics?\b", "high", "The canonical movement phrase is reverse Nordic."),
    ("hamstring walkout", r"\bhamstring walkouts?\b", "high", "The canonical movement phrase is hamstring walkout."),
    ("prone cobra", r"\bprone cobras?\b", "high", "The canonical movement phrase is prone cobra."),
    ("stir the pot", r"\bstir the pots?\b", "high", "The canonical movement phrase is stir the pot."),
    ("glute bridge", r"\bglute bridge\b|\bhip bridge\b", "high", "The canonical movement phrase is glute bridge."),
    ("hip thrust", r"\bhip thrust\b", "high", "The canonical movement phrase is hip thrust."),
    ("plank", r"\bplank\b", "high", "All plank variations share the plank isometric family."),
    ("crunch", r"\bcrunch(?:es)?\b", "high", "All crunch variations share trunk-flexion mechanics."),
    ("sit-up", r"\bsit[- ]?ups?\b", "high", "All sit-up variations share the sit-up movement family."),
    ("leg raise", r"\b(?:leg|knee) raises?\b", "medium", "Leg and knee raise variants share the hip-flexion/trunk-control pattern."),
    ("back extension", r"\bback extensions?\b|\bhyperextensions?\b", "high", "The canonical movement phrase is back extension."),
    ("superman", r"\bsuperman\b", "high", "All superman variations share the prone spinal-extension pattern."),
    ("hollow body", r"\bhollow body\b", "high", "The canonical movement phrase is hollow body."),
    ("russian twist", r"\brussian twists?\b", "high", "All Russian twist variations share the seated trunk-rotation pattern."),
    ("wood chop", r"\bwood chops?\b|\bwoodchops?\b|\bchops?\b", "high", "All wood-chop variations share the diagonal rotational pattern."),
    ("pallof press", r"\bpallof press(?:es)?\b", "high", "Pallof press is a distinct anti-rotation family."),
    ("rotation", r"\brotations?\b|\bexternal rotations?\b|\bcuban rotations?\b", "medium", "Rotation variants share shoulder or trunk rotation; compound names remain reviewable."),
    ("fire hydrant", r"\bfire hydrants?\b", "high", "The canonical movement phrase is fire hydrant."),
    ("hip abduction", r"\bhip abductions?\b|\bside[- ]lying clamshells?\b|\bclamshells?\b", "high", "Hip-abduction and clamshell variants share lateral hip-abduction mechanics."),
    ("hip adduction", r"\bhip adductions?\b", "high", "The canonical movement phrase is hip adduction."),
    ("lateral walk", r"\blateral walks?\b|\blateral band walks?\b", "high", "Lateral-walk variants share frontal-plane hip-abductor locomotion."),
    ("frog pump", r"\bfrog pumps?\b", "high", "The canonical movement phrase is frog pump."),
    ("ab rollout", r"\b(?:ab|abdominal) rollouts?\b|\bwheel rollouts?\b", "high", "All rollout variants share anti-extension mechanics."),
    ("mountain climber", r"\bmountain climbers?\b", "high", "The canonical movement phrase is mountain climber."),
    ("bear crawl", r"\bbear crawls?\b", "high", "The canonical movement phrase is bear crawl."),
    ("push-up", r"\bpush[- ]?ups?\b", "high", "All push-up variations share the horizontal pressing family."),
    ("pull-up", r"\bpull[- ]?ups?\b", "high", "All pull-up variations share the vertical pulling family."),
    ("chin-up", r"\bchin[- ]?ups?\b", "high", "All chin-up variations share the supinated vertical pulling family."),
    ("dip", r"\bdips?\b", "medium", "Dip variants share the bodyweight pressing family."),
    ("row", r"\brows?\b", "high", "All row variations share horizontal pulling mechanics."),
    ("pulldown", r"\bpulldowns?\b|\bpull downs?\b", "high", "All pulldown variations share vertical pulling mechanics."),
    ("face pull", r"\bface pulls?\b", "high", "Face pull is a distinct scapular/rear-shoulder pulling family."),
    ("bench press", r"\bbench press(?:es)?\b", "high", "All bench press variations share horizontal pressing mechanics."),
    ("floor press", r"\bfloor press(?:es)?\b", "high", "Floor press is a distinct horizontal pressing variation family."),
    ("overhead press", r"\boverhead press(?:es)?\b|\bshoulder press(?:es)?\b", "medium", "Overhead and shoulder press variants share vertical pressing mechanics."),
    ("push press", r"\bpush press(?:es)?\b", "medium", "Push press is separated because it adds a lower-body drive to pressing."),
    ("chest press", r"\bchest press(?:es)?\b", "high", "Chest press variants share horizontal pressing mechanics."),
    ("z press", r"\bz press(?:es)?\b", "high", "The canonical movement phrase is Z press."),
    ("push jerk", r"\bpush jerks?\b", "high", "The canonical movement phrase is push jerk."),
    ("halo", r"\bhalos?\b", "high", "The canonical movement phrase is halo."),
    ("fly", r"\bflies\b|\bfly(?:es)?\b", "medium", "Fly variants share horizontal shoulder-adduction mechanics."),
    ("lateral raise", r"\blateral raises?\b|\bside raises?\b", "high", "Lateral and side raise variants share shoulder-abduction mechanics."),
    ("front raise", r"\bfront raises?\b", "high", "The canonical movement phrase is front raise."),
    ("rear delt raise", r"\brear (?:delt|deltoid) raises?\b|\breverse flies\b", "medium", "Rear-delt raise variants share posterior-shoulder emphasis."),
    ("upright row", r"\bupright rows?\b", "high", "The canonical movement phrase is upright row."),
    ("shrug", r"\bshrugs?\b", "high", "All shrug variants share scapular-elevation mechanics."),
    ("biceps curl", r"\b(?:bicep|biceps) curls?\b|\bhammer curls?\b|\bpreacher curls?\b|\bconcentration curls?\b|\bspider curls?\b|\bzottman curls?\b|\bpelican curls?\b", "medium", "Biceps-curl variants share elbow-flexion mechanics; compound names remain reviewable."),
    ("triceps extension", r"\btricep(?:s)? extensions?\b|\bskull crushers?\b", "high", "Triceps-extension and skull-crusher variants share elbow-extension mechanics."),
    ("triceps pushdown", r"\btricep(?:s)? pushdowns?\b|\btricep(?:s)? push downs?\b", "high", "Pushdown variants share cable elbow-extension mechanics."),
    ("triceps kickback", r"\btriceps kickbacks?\b|\bkickbacks?\b", "medium", "Kickback variants share triceps elbow-extension mechanics."),
    ("squat", r"\bsquats?\b", "high", "All squat variations share the squat movement family."),
    ("split squat", r"\bsplit squats?\b|\bbulgarian split squats?\b", "high", "Split-squat variants share the split-stance squat family."),
    ("lunge", r"\blunges?\b", "high", "All lunge variations share the lunge movement family."),
    ("step-up", r"\bstep[- ]?ups?\b", "high", "All step-up variations share unilateral knee/hip extension mechanics."),
    ("deadlift", r"\bdeadlifts?\b", "high", "All deadlift variations share the hip-hinge pulling family."),
    ("good morning", r"\bgood mornings?\b", "high", "The canonical movement phrase is good morning."),
    ("hamstring curl", r"\bhamstring curls?\b|\bleg curls?\b", "high", "Hamstring and leg-curl variants share knee-flexion mechanics."),
    ("leg extension", r"\bleg extensions?\b", "high", "The canonical movement phrase is leg extension."),
    ("calf raise", r"\bcalf raises?\b|\bheel raises?\b", "high", "Calf and heel raise variants share plantar-flexion mechanics."),
    ("kettlebell swing", r"\bkettlebell swings?\b|\bkb swings?\b", "high", "All kettlebell swing variants share ballistic hip-hinge mechanics."),
    ("clean", r"\bcleans?\b", "medium", "Clean variants share the Olympic lifting pull-to-catch pattern."),
    ("snatch", r"\bsnatch(?:es)?\b", "high", "All snatch variants share the Olympic lifting snatch pattern."),
    ("turkish get-up", r"\bturkish get[- ]?ups?\b", "high", "The canonical movement phrase is Turkish get-up."),
    ("thruster", r"\bthrusters?\b", "high", "Thruster variants combine a squat and press and are a distinct family."),
    ("farmer carry", r"\bfarmers? (?:carry|carries)\b|\bfarmer walks?\b", "high", "Farmer carry and walk variants share bilateral loaded-carry mechanics."),
    ("suitcase carry", r"\bsuitcase (?:carry|carries)\b|\bsuitcase walks?\b", "high", "Suitcase carry variants share unilateral loaded-carry mechanics."),
    ("overhead carry", r"\boverhead (?:carry|carries)\b|\boverhead walks?\b", "high", "Overhead carry variants share loaded overhead locomotion."),
    ("windmill", r"\bwindmills?\b", "high", "The canonical movement phrase is windmill."),
    ("burpee", r"\bburpees?\b", "high", "All burpee variants share the burpee conditioning pattern."),
    ("jump", r"\bjumps?\b|\bjumping\b", "medium", "Jump variants share explosive lower-body propulsion; compound names remain reviewable."),
]


def find_matches(name: str) -> list[dict[str, str]]:
    matches = []
    for family_name, pattern, confidence, reason in FAMILY_RULES:
        if re.search(pattern, name, flags=re.IGNORECASE):
            matches.append(
                {
                    "family_name": family_name,
                    "confidence": confidence,
                    "reason": reason,
                }
            )
    return matches


def build_catalog(records: list[dict[str, Any]]) -> dict[str, Any]:
    proposed: dict[str, dict[str, Any]] = {}
    ambiguous: list[dict[str, Any]] = []
    unresolved: list[dict[str, Any]] = []

    for record in records:
        matches = find_matches(record["canonical_name"])
        member = {
            "source_exercise_id": record["exercise_id"],
            "canonical_name": record["canonical_name"],
        }
        if len(matches) == 1:
            match = matches[0]
            family = proposed.setdefault(
                match["family_name"],
                {
                    "proposed_family_name": match["family_name"],
                    "reason": match["reason"],
                    "confidence": match["confidence"],
                    "members": [],
                },
            )
            family["members"].append(member)
        elif matches:
            ambiguous.append(
                {
                    **member,
                    "candidate_families": [match["family_name"] for match in matches],
                    "reasons": [match["reason"] for match in matches],
                }
            )
        else:
            unresolved.append(member)

    return {
        "source": str(SOURCE_PATH.relative_to(WORKSPACE)),
        "rule_count": len(FAMILY_RULES),
        "proposed_families": sorted(proposed.values(), key=lambda item: item["proposed_family_name"]),
        "ambiguous_exercises": sorted(ambiguous, key=lambda item: item["source_exercise_id"]),
        "unresolved_exercises": sorted(unresolved, key=lambda item: item["source_exercise_id"]),
    }


def render_markdown(catalog: dict[str, Any]) -> str:
    lines = [
        "# Proposed Exercise Family Catalog",
        "",
        "This is a Stage 2 proposal only. It does not write to PostgreSQL.",
        "",
        f"- Source: `{catalog['source']}`",
        f"- Deterministic rules: {catalog['rule_count']}",
        f"- Proposed families: {len(catalog['proposed_families'])}",
        f"- Unambiguous proposed members: {sum(len(item['members']) for item in catalog['proposed_families'])}",
        f"- Ambiguous exercises requiring review: {len(catalog['ambiguous_exercises'])}",
        f"- Unresolved exercises: {len(catalog['unresolved_exercises'])}",
        "",
        "## Proposed Families",
        "",
    ]
    for family in catalog["proposed_families"]:
        lines.extend(
            [
                f"### {family['proposed_family_name']}",
                f"- Confidence: **{family['confidence']}**",
                f"- Reason: {family['reason']}",
                "- Members:",
            ]
        )
        lines.extend(
            f"  - `{member['source_exercise_id']}` — {member['canonical_name']}"
            for member in family["members"]
        )
        lines.append("")

    lines.extend(["## Ambiguous Exercises", ""])
    if catalog["ambiguous_exercises"]:
        for item in catalog["ambiguous_exercises"]:
            lines.append(
                f"- `{item['source_exercise_id']}` — {item['canonical_name']} — candidates: {', '.join(item['candidate_families'])}"
            )
    else:
        lines.append("None.")

    lines.extend(["", "## Unresolved Exercises", ""])
    if catalog["unresolved_exercises"]:
        for item in catalog["unresolved_exercises"]:
            lines.append(f"- `{item['source_exercise_id']}` — {item['canonical_name']}")
    else:
        lines.append("None.")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    records = json.loads(SOURCE_PATH.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise TypeError("Staged JSON must contain a list")

    catalog = build_catalog(records)
    JSON_OUTPUT_PATH.write_text(json.dumps(catalog, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    MARKDOWN_OUTPUT_PATH.write_text(render_markdown(catalog), encoding="utf-8")

    family_sizes = Counter(len(family["members"]) for family in catalog["proposed_families"])
    print(f"SOURCE_RECORDS={len(records)}")
    print(f"PROPOSED_FAMILIES={len(catalog['proposed_families'])}")
    print(f"UNAMBIGUOUS_MEMBERS={sum(family_sizes.elements())}")
    print(f"AMBIGUOUS_EXERCISES={len(catalog['ambiguous_exercises'])}")
    print(f"UNRESOLVED_EXERCISES={len(catalog['unresolved_exercises'])}")
    print(f"JSON_OUTPUT={JSON_OUTPUT_PATH}")
    print(f"MARKDOWN_OUTPUT={MARKDOWN_OUTPUT_PATH}")


if __name__ == "__main__":
    main()
