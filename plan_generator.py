#!/usr/bin/env python3
"""
Workout Plan Generator
- Generates periodized multi-week workout plans
- Uses scientific periodization: Macrocycle > Mesocycle > Microcycle > Session
- Integrates with existing workout.json format for audio generation
"""

import openai
import json
import uuid
import os
from datetime import datetime

# OpenAI API key from environment
openai.api_key = os.environ.get('OPENAI_API_KEY')

# Periodization phase parameters
PHASE_PARAMS = {
    "accumulation": {
        "intensity_range": "65-75%",
        "rep_range": "8-12",
        "rest_seconds": "60-90",
        "volume": "High",
        "focus": "Hypertrophy"
    },
    "intensification": {
        "intensity_range": "75-85%",
        "rep_range": "5-8",
        "rest_seconds": "120-180",
        "volume": "Moderate",
        "focus": "Strength"
    },
    "realization": {
        "intensity_range": "85-95%",
        "rep_range": "3-5",
        "rest_seconds": "180-300",
        "volume": "Low",
        "focus": "Power/Peaking"
    },
    "deload": {
        "intensity_range": "50-60%",
        "rep_range": "8-12",
        "rest_seconds": "60",
        "volume": "Very low",
        "focus": "Recovery"
    }
}

PLAN_STRUCTURE_PROMPT = """You create periodized workout plans using scientific periodization principles.

Output ONLY valid JSON in this exact format:
{
  "macrocycle": {
    "name": "8-Week Strength Program",
    "duration_weeks": 8,
    "goal": "Build muscle and strength"
  },
  "mesocycles": [
    {
      "name": "Accumulation Phase",
      "phase_type": "accumulation",
      "focus": "Hypertrophy - Building muscle volume",
      "weeks": [1, 2, 3],
      "intensity_range": "65-75%",
      "rep_range": "8-12",
      "rest_seconds": "60-90",
      "description": "High volume training to build work capacity and muscle size"
    }
  ],
  "microcycles": [
    {
      "week_number": 1,
      "mesocycle_index": 0,
      "theme": "Foundation",
      "days": [
        {
          "day_number": 1,
          "type": "training",
          "name": "Upper Body Push",
          "focus": "Chest, shoulders, triceps",
          "exercises": [
            {"name": "Bench Press", "sets": 4, "reps": "10", "notes": "Control the negative"},
            {"name": "Overhead Press", "sets": 3, "reps": "12", "notes": "Full range of motion"}
          ],
          "estimated_duration_mins": 45
        },
        {
          "day_number": 2,
          "type": "rest",
          "name": "Rest Day",
          "focus": "Recovery",
          "exercises": [],
          "estimated_duration_mins": 0
        }
      ]
    }
  ]
}

PERIODIZATION RULES:
1. Mesocycles typically last 3-4 weeks
2. Include a deload week every 3-4 weeks
3. Phase progression: Accumulation → Intensification → Realization → Deload
4. Match exercise selection to equipment available
5. Training days should be spread throughout the week (not consecutive)
6. Include 7 days per week in the microcycle (training + rest days)

PHASE PARAMETERS:
- Accumulation: 65-75% 1RM, 8-12 reps, 60-90s rest, High volume
- Intensification: 75-85% 1RM, 5-8 reps, 2-3min rest, Moderate volume
- Realization: 85-95% 1RM, 3-5 reps, 3-5min rest, Low volume
- Deload: 50-60% 1RM, 8-12 reps, 60s rest, Very low volume

CRITICAL: Generate a microcycle object for EVERY week from 1 to duration_weeks.
The example above shows only week 1, but you MUST generate ALL weeks.
For a 12-week plan, the microcycles array must have 12 objects (week_number: 1 through 12).
Each week's exercises should reflect the phase it belongs to (check mesocycle.weeks arrays).

EQUIPMENT MAPPING:
- gym: Full equipment (barbells, dumbbells, cables, machines)
- home_dumbbells: Dumbbells only, adjustable bench optional
- bodyweight: No equipment, bodyweight movements only

Output ONLY the JSON, no explanation or markdown."""


DAY_WORKOUT_PROMPT = """You generate detailed workout JSON configs for an audio workout generator.

Given a day's workout plan, expand it into the full audio workout format.

Output ONLY valid JSON in this exact format:
{
  "name": "Workout Name",
  "bpm": 132,
  "audio_settings": {
    "voice": "Samantha",
    "voice_rate": 155,
    "beat_volume": 0.45,
    "tone_volume": 0.5
  },
  "sections": [
    // intro, exercises, rests, cooldown
  ]
}

Section types:

1. INTRO - Welcome and warmup
{
  "type": "intro",
  "duration_beats": 32,
  "elements": [
    {"beat": 0, "text": "Welcome to your workout"},
    {"beat": 8, "text": "Let's get started"}
  ]
}

2. EXERCISE (rep-based like push-ups, squats)
{
  "type": "exercise",
  "name": "Push-ups",
  "reps": 10,
  "phases": [
    {"name": "down", "beats": 4, "tone_freq": 200, "voice_cue": "Down"},
    {"name": "up", "beats": 2, "tone_freq": 400, "voice_cue": "Up"},
    {"name": "hold", "beats": 2, "tone_freq": 0, "voice_cue": ""}
  ],
  "intro": {
    "duration_beats": 16,
    "elements": [
      {"beat": 0, "text": "Push-ups. Get in position."},
      {"beat": 8, "text": "Three"},
      {"beat": 10, "text": "Two"},
      {"beat": 12, "text": "One"},
      {"beat": 14, "text": "Go"}
    ]
  },
  "form_cues": [
    {"at_rep": 5, "text": "Halfway there"},
    {"at_rep": 10, "text": "Last one"}
  ],
  "outro": {
    "duration_beats": 8,
    "elements": [
      {"beat": 0, "text": "Great work"}
    ]
  }
}

3. EXERCISE (hold-based like plank)
{
  "type": "exercise",
  "name": "Plank",
  "hold_beats": 66,
  "intro": {...},
  "time_calls": [
    {"at_beat": 22, "text": "Ten seconds"},
    {"at_beat": 44, "text": "Twenty seconds"}
  ],
  "outro": {...}
}

4. REST - Between exercises
{
  "type": "rest",
  "duration_beats": 32,
  "elements": [
    {"beat": 0, "text": "Take a breather"},
    {"beat": 16, "text": "Get ready for the next exercise"}
  ]
}

5. COOLDOWN - Stretching and wrap-up
{
  "type": "cooldown",
  "duration_beats": 32,
  "elements": [
    {"beat": 0, "text": "Great workout. Time to cool down."},
    {"beat": 16, "text": "You crushed it today"}
  ]
}

TIMING REFERENCE (at 132 BPM):
- 22 beats ≈ 10 seconds
- 44 beats ≈ 20 seconds
- 66 beats ≈ 30 seconds
- 132 beats ≈ 60 seconds

REST TIMING BY PHASE:
- Accumulation: 32 beats (15s) between exercises
- Intensification: 66 beats (30s) between exercises
- Realization: 88-110 beats (40-50s) between exercises
- Deload: 32 beats (15s) between exercises

IMPORTANT:
- Always include 3-2-1 countdown in exercise intros
- Add form_cues at halfway and last rep for rep-based exercises
- Add time_calls every 10 seconds for hold exercises
- Include motivational cues throughout
- Mention the current phase focus in the intro
- Output ONLY the JSON, no explanation or markdown"""


def generate_plan_structure(questionnaire):
    """
    Generate a periodized workout plan structure based on questionnaire answers.

    Args:
        questionnaire: dict with keys:
            - goal: "build_muscle" | "get_stronger" | "lose_fat" | "general_fitness"
            - experience: "beginner" | "intermediate" | "advanced"
            - days_per_week: int (2-6)
            - equipment: "gym" | "home_dumbbells" | "bodyweight"
            - duration_weeks: int (4-12)

    Returns:
        dict: Full plan structure with macrocycle, mesocycles, and microcycles
    """
    if not openai.api_key:
        raise Exception("OpenAI API key not set")

    goal_descriptions = {
        "build_muscle": "Build muscle size and improve aesthetics",
        "get_stronger": "Increase strength and power",
        "lose_fat": "Lose fat while maintaining muscle",
        "general_fitness": "Improve overall fitness and health"
    }

    user_prompt = f"""Create a periodized {questionnaire['duration_weeks']}-week workout plan for:
- Goal: {goal_descriptions.get(questionnaire['goal'], questionnaire['goal'])}
- Experience level: {questionnaire['experience']}
- Training days per week: {questionnaire['days_per_week']}
- Available equipment: {questionnaire['equipment']}

Design the plan with appropriate mesocycle phases based on the goal and experience level.
For beginners, use longer accumulation phases. For advanced, include more intensification.
Ensure the training days are spread throughout the week with rest days between.

IMPORTANT: Generate ALL {questionnaire['duration_weeks']} weeks in the microcycles array."""

    if questionnaire.get('notes'):
        user_prompt += f"\n\nAdditional notes from user: {questionnaire['notes']}"

    response = openai.chat.completions.create(
        model="gpt-5.2",
        messages=[
            {"role": "system", "content": PLAN_STRUCTURE_PROMPT},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.7
    )

    plan_json = response.choices[0].message.content

    # Clean up JSON
    plan_json = plan_json.strip()
    if plan_json.startswith('```'):
        plan_json = plan_json.split('\n', 1)[1]
    if plan_json.endswith('```'):
        plan_json = plan_json.rsplit('\n', 1)[0]
    plan_json = plan_json.strip()

    plan_data = json.loads(plan_json)

    # Add metadata
    plan_id = str(uuid.uuid4())[:8]
    plan = {
        "id": plan_id,
        "created_at": datetime.now().isoformat(),
        "questionnaire": questionnaire,
        "macrocycle": plan_data["macrocycle"],
        "mesocycles": plan_data["mesocycles"],
        "microcycles": plan_data["microcycles"],
        "progress": {
            "completed_days": [],
            "current_week": 1,
            "started_at": None
        }
    }

    return plan


def generate_day_workout(plan, week, day):
    """
    Generate full workout.json for a specific day in the plan.

    Args:
        plan: The full plan structure
        week: Week number (1-indexed)
        day: Day number (1-indexed, 1-7)

    Returns:
        dict: Full workout.json structure for audio generation
    """
    if not openai.api_key:
        raise Exception("OpenAI API key not set")

    # Find the microcycle for this week
    microcycle = None
    for mc in plan["microcycles"]:
        if mc["week_number"] == week:
            microcycle = mc
            break

    if not microcycle:
        raise Exception(f"Week {week} not found in plan")

    # Find the day in this microcycle
    day_data = None
    for d in microcycle["days"]:
        if d["day_number"] == day:
            day_data = d
            break

    if not day_data:
        raise Exception(f"Day {day} not found in week {week}")

    if day_data["type"] == "rest":
        raise Exception("Cannot generate workout for rest day")

    # Get mesocycle context
    mesocycle = plan["mesocycles"][microcycle["mesocycle_index"]]

    # Build the prompt
    exercises_str = "\n".join([
        f"- {ex['name']}: {ex['sets']} sets x {ex['reps']} reps" +
        (f" ({ex['notes']})" if ex.get('notes') else "")
        for ex in day_data.get("exercises", [])
    ])

    user_prompt = f"""Create a workout audio config for Week {week}, Day {day}:

PHASE CONTEXT:
- Mesocycle: {mesocycle['name']} ({mesocycle['focus']})
- Phase type: {mesocycle['phase_type']}
- Intensity: {mesocycle['intensity_range']} 1RM
- Rep range: {mesocycle['rep_range']}
- Rest between sets: {mesocycle['rest_seconds']} seconds

WORKOUT DETAILS:
- Name: {day_data['name']}
- Focus: {day_data['focus']}
- Exercises:
{exercises_str}

Equipment available: {plan['questionnaire']['equipment']}

Generate the full workout JSON with all exercises, appropriate rest periods for the phase, and motivational cues. Include phase-appropriate rest times between exercises."""

    response = openai.chat.completions.create(
        model="gpt-5.2",
        messages=[
            {"role": "system", "content": DAY_WORKOUT_PROMPT},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.7
    )

    workout_json = response.choices[0].message.content

    # Clean up JSON
    workout_json = workout_json.strip()
    if workout_json.startswith('```'):
        workout_json = workout_json.split('\n', 1)[1]
    if workout_json.endswith('```'):
        workout_json = workout_json.rsplit('\n', 1)[0]
    workout_json = workout_json.strip()

    workout_data = json.loads(workout_json)

    return workout_data


def save_plan(plan, plans_dir="plans"):
    """Save plan to JSON file."""
    os.makedirs(plans_dir, exist_ok=True)
    filepath = os.path.join(plans_dir, f"{plan['id']}.json")
    with open(filepath, 'w') as f:
        json.dump(plan, f, indent=2)
    return filepath


def load_plan(plan_id, plans_dir="plans"):
    """Load plan from JSON file."""
    filepath = os.path.join(plans_dir, f"{plan_id}.json")
    if not os.path.exists(filepath):
        return None
    with open(filepath, 'r') as f:
        return json.load(f)


def update_plan_progress(plan_id, week, day, plans_dir="plans"):
    """Mark a day as completed in the plan."""
    plan = load_plan(plan_id, plans_dir)
    if not plan:
        return None

    completed = plan["progress"]["completed_days"]
    if [week, day] not in completed:
        completed.append([week, day])

    # Update current week if needed
    if week > plan["progress"]["current_week"]:
        plan["progress"]["current_week"] = week

    # Set started_at if this is first completion
    if not plan["progress"]["started_at"]:
        plan["progress"]["started_at"] = datetime.now().isoformat()

    save_plan(plan, plans_dir)
    return plan


def get_plan_summary(plan):
    """Get a summary of the plan for display."""
    total_training_days = sum(
        1 for mc in plan["microcycles"]
        for d in mc["days"]
        if d["type"] == "training"
    )

    completed_count = len(plan["progress"]["completed_days"])

    return {
        "id": plan["id"],
        "name": plan["macrocycle"]["name"],
        "duration_weeks": plan["macrocycle"]["duration_weeks"],
        "goal": plan["macrocycle"]["goal"],
        "total_training_days": total_training_days,
        "completed_days": completed_count,
        "progress_percent": round(completed_count / total_training_days * 100) if total_training_days > 0 else 0,
        "current_week": plan["progress"]["current_week"],
        "mesocycles": [
            {
                "name": m["name"],
                "phase_type": m["phase_type"],
                "weeks": m["weeks"],
                "focus": m["focus"]
            }
            for m in plan["mesocycles"]
        ]
    }


if __name__ == "__main__":
    # Test plan generation
    test_questionnaire = {
        "goal": "build_muscle",
        "experience": "intermediate",
        "days_per_week": 4,
        "equipment": "gym",
        "duration_weeks": 8
    }

    print("Generating plan structure...")
    plan = generate_plan_structure(test_questionnaire)
    print(json.dumps(plan, indent=2))
