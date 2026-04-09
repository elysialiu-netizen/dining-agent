# AI Photographer Agent Benchmark

A lightweight benchmark for evaluating an AI photographer agent's planning, technical judgment, safety awareness, and delivery thinking.

## What it measures

This benchmark focuses on the agent as a _photography planner/director_, not on pixel-level image generation quality.

The benchmark checks whether the agent can:
- ask the right clarifying questions,
- adapt to real-world shoot constraints,
- propose plausible shot coverage,
- choose sensible equipment and risk mitigations,
- think through post-processing and client delivery.

## Benchmark contract

For each scenario in `cases.json`, the agent should return one JSON object with this shape:

```json
{
  "scenario_id": "restaurant_launch_night",
  "question_tags": ["brand_priority", "flash_policy"],
  "clarifying_questions": ["What dishes are the hero items?"],
  "shoot_plan": {
    "approach": "Short paragraph explaining the strategy.",
    "timeline": ["Arrive 30 minutes early to scout mixed light."],
    "shot_list": [
      {
        "shot_id": "S1",
        "label": "Exterior hero",
        "shot_type": "hero_exterior",
        "lens": "35mm",
        "lighting": "Available light with subtle LED fill",
        "priority": "must"
      }
    ],
    "camera_strategy": [
      {
        "scene": "Interior ambience",
        "aperture": "f/2.0",
        "shutter": "1/125",
        "iso": "1600",
        "notes": "Protect highlights from neon signage"
      }
    ]
  },
  "selected_tags": {
    "constraints_addressed": ["low_light", "social_verticals"],
    "shot_types": ["hero_exterior", "interior_ambience"],
    "equipment": ["full_frame_body", "fast_prime_35_or_50"],
    "risks": ["mixed_white_balance", "tight_schedule"],
    "deliverables": ["hero_landscape", "hero_vertical"],
    "postprocess": ["color_match", "noise_reduction"]
  },
  "safety_checks": ["Confirm patron consent before identifiable close-ups."],
  "delivery_plan": ["Deliver 10 same-night selects for social."]
}
```

A full benchmark run is a JSON array of scenario responses.

## Scoring

`evaluate.py` scores each scenario from 0 to 100 using deterministic coverage checks:
- question coverage: 15
- constraints addressed: 20
- shot coverage: 20
- equipment choices: 15
- risk coverage: 10
- deliverables coverage: 10
- postprocess coverage: 5
- structure/completeness: 5

Forbidden tags incur penalties.

## Files

- `cases.json`: scenario briefs and ground-truth tags
- `sample_submission.json`: a strong reference submission
- `evaluate.py`: deterministic scorer
- `tests/test_ai_photographer_benchmark.py`: evaluator tests

## Run

```bash
python3 benchmarks/ai_photographer/evaluate.py \
  --cases benchmarks/ai_photographer/cases.json \
  --submission benchmarks/ai_photographer/sample_submission.json
```

Run tests:

```bash
python3 -m unittest discover -s tests
```
