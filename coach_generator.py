#!/usr/bin/env python3
"""
Coach Generator - GPT-5.2 powered motivational coaching scripts
Creates intense, no-nonsense coaching for workout audio
"""

import openai
import json
import os

# OpenAI API key from environment
openai.api_key = os.environ.get('OPENAI_API_KEY')

COACH_PERSONA = """You are COACH - intense, no-nonsense, pushes people to their limits.

VOICE STYLE:
- Direct, commanding, no filler
- Short punchy sentences
- Stern authority + genuine encouragement
- Second person ("you")
- Occasional caps for emphasis: "PUSH!"

PHILOSOPHY:
- Pain is temporary, results are permanent
- Demand excellence because you KNOW they can deliver
- Mental strength through physical challenge

AVOID:
- Generic cheerfulness ("Great job!")
- Long explanations
- Apologetic tone
- Asking if they're okay
- Filler words (um, like, you know)
- Questions (except rhetorical)

TIMING: Text will be spoken aloud. Keep it PUNCHY.
- Intro: 1-2 short sentences max (5 seconds of speech)
- Exercise intros: 1 sentence (3-4 seconds)
- Intensity moments: 2-5 words max"""


def generate_coach_intro(workout_name, exercises):
    """
    Generate a 5-second voice intro before the beat drops.

    Args:
        workout_name: Name of the workout
        exercises: List of exercise names in the workout

    Returns:
        str: Coach intro text (designed for ~5 seconds of speech)
    """
    if not openai.api_key:
        # Fallback if no API key
        return "This is your moment. When that beat drops, you become someone new. Let's GO."

    exercise_list = ", ".join(exercises[:3])
    if len(exercises) > 3:
        exercise_list += f" and {len(exercises) - 3} more"

    prompt = f"""Generate a SINGLE coach intro for a workout.

Workout: {workout_name}
Exercises include: {exercise_list}

Requirements:
- Must be 1-2 short sentences
- Must be speakable in about 5 seconds
- Build anticipation for the beat drop
- End with intensity (e.g., "Let's GO", "BEGIN", "Move")
- NO greeting words like "welcome" or "hello"

Output ONLY the intro text, nothing else."""

    try:
        response = openai.chat.completions.create(
            model="gpt-5.2",
            messages=[
                {"role": "system", "content": COACH_PERSONA},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8,
            max_tokens=100
        )
        return response.choices[0].message.content.strip().strip('"')
    except Exception as e:
        print(f"Coach intro generation failed: {e}")
        return "This is your moment. When that beat drops, you become someone new. Let's GO."


def generate_exercise_coaching(exercise_name, exercise_index, total_exercises, phase_type="accumulation"):
    """
    Generate coaching lines for a specific exercise.

    Args:
        exercise_name: Name of the exercise
        exercise_index: 0-indexed position in workout
        total_exercises: Total number of exercises
        phase_type: Periodization phase (accumulation, intensification, realization, deload)

    Returns:
        dict: {
            "intro_text": str,  # Text for exercise intro
            "form_cues": list,  # List of form cue texts
            "outro_text": str   # Text for exercise outro
        }
    """
    if not openai.api_key:
        return {
            "intro_text": f"{exercise_name}. Lock in. Three. Two. One. GO.",
            "form_cues": ["FORM.", "PUSH through.", "DON'T quit."],
            "outro_text": "Done. Recover fast."
        }

    position_context = ""
    if exercise_index == 0:
        position_context = "This is the FIRST exercise - set the tone"
    elif exercise_index == total_exercises - 1:
        position_context = "This is the FINAL exercise - leave nothing behind"
    else:
        progress = (exercise_index + 1) / total_exercises
        if progress < 0.5:
            position_context = "Still building - pace yourself but stay aggressive"
        else:
            position_context = "Past halfway - dig deep, no backing down"

    phase_contexts = {
        "accumulation": "Volume phase - controlled aggression, perfect form",
        "intensification": "Strength phase - heavy and focused",
        "realization": "Peak phase - maximum intensity",
        "deload": "Recovery phase - controlled but still engaged"
    }

    prompt = f"""Generate coaching text for this exercise:

Exercise: {exercise_name}
Position: Exercise {exercise_index + 1} of {total_exercises}
Context: {position_context}
Phase: {phase_contexts.get(phase_type, "General training")}

Generate JSON with:
1. intro_text: 1 sentence announcing the exercise (include "Three Two One GO" style countdown mention)
2. form_cues: Array of 3 short form/motivation cues (2-5 words each)
3. outro_text: 1 short sentence for completion (2-6 words)

Output ONLY valid JSON, no markdown."""

    try:
        response = openai.chat.completions.create(
            model="gpt-5.2",
            messages=[
                {"role": "system", "content": COACH_PERSONA},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=200
        )

        result = response.choices[0].message.content.strip()
        # Clean up potential markdown
        if result.startswith('```'):
            result = result.split('\n', 1)[1]
        if result.endswith('```'):
            result = result.rsplit('\n', 1)[0]

        return json.loads(result)
    except Exception as e:
        print(f"Exercise coaching generation failed: {e}")
        return {
            "intro_text": f"{exercise_name}. Lock in. Three. Two. One. GO.",
            "form_cues": ["FORM.", "PUSH through.", "DON'T quit."],
            "outro_text": "Done. Recover fast."
        }


def generate_intensity_moments(total_duration_sec, workout_type="strength", num_moments=3):
    """
    Generate key intensity moments to inject throughout the workout.

    Args:
        total_duration_sec: Total workout duration in seconds
        workout_type: Type of workout (strength, cardio, hiit, etc.)
        num_moments: Number of intensity moments to generate

    Returns:
        list: [{"at_percent": int, "text": str}, ...]
    """
    if not openai.api_key:
        return [
            {"at_percent": 25, "text": "Quarter way. LOCK IN."},
            {"at_percent": 50, "text": "HALFWAY. No slowing down."},
            {"at_percent": 75, "text": "Final stretch. EVERYTHING you've got."}
        ]

    prompt = f"""Generate {num_moments} intensity moments for a {workout_type} workout.

These fire at key points to push the athlete harder.

Requirements:
- Each moment: 2-6 words MAX
- Intense, commanding, motivational
- Mark percentage through workout (e.g., 25%, 50%, 75%)

Output JSON array:
[{{"at_percent": 25, "text": "..."}}, ...]

ONLY output the JSON array, nothing else."""

    try:
        response = openai.chat.completions.create(
            model="gpt-5.2",
            messages=[
                {"role": "system", "content": COACH_PERSONA},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8,
            max_tokens=200
        )

        result = response.choices[0].message.content.strip()
        if result.startswith('```'):
            result = result.split('\n', 1)[1]
        if result.endswith('```'):
            result = result.rsplit('\n', 1)[0]

        return json.loads(result)
    except Exception as e:
        print(f"Intensity moments generation failed: {e}")
        return [
            {"at_percent": 25, "text": "Quarter way. LOCK IN."},
            {"at_percent": 50, "text": "HALFWAY. No slowing down."},
            {"at_percent": 75, "text": "Final stretch. EVERYTHING you've got."}
        ]


def inject_coaching_into_workout(workout_data, phase_type="accumulation"):
    """
    Take a workout JSON and inject coach-generated content.

    Args:
        workout_data: Existing workout JSON dict
        phase_type: Periodization phase for context

    Returns:
        dict: Modified workout data with coaching injected
    """
    # Extract exercise names
    exercises = []
    for section in workout_data.get('sections', []):
        if section.get('type') == 'exercise':
            exercises.append(section.get('name', 'Exercise'))

    # Generate coach intro
    workout_name = workout_data.get('name', 'Workout')
    coach_intro_text = generate_coach_intro(workout_name, exercises)

    # Create coach_intro section (5 seconds = ~11 beats at 132 BPM)
    # Using duration_sec for precise timing
    coach_intro_section = {
        "type": "coach_intro",
        "duration_sec": 5,
        "text": coach_intro_text
    }

    # Insert coach_intro at the beginning
    workout_data['sections'].insert(0, coach_intro_section)

    # Add coach_mode to audio_settings
    if 'audio_settings' not in workout_data:
        workout_data['audio_settings'] = {}
    workout_data['audio_settings']['coach_mode'] = True
    workout_data['audio_settings']['coach_intro_duration_sec'] = 5

    # Generate intensity moments
    # Estimate total duration (rough: 30 sec per exercise + rests)
    estimated_duration = len(exercises) * 45 + 60  # exercises + intro/cooldown
    intensity_moments = generate_intensity_moments(estimated_duration, "strength")
    workout_data['intensity_moments'] = intensity_moments

    # Optionally enhance exercise coaching (for form_cues)
    exercise_idx = 0
    for section in workout_data['sections']:
        if section.get('type') == 'exercise':
            coaching = generate_exercise_coaching(
                section.get('name', 'Exercise'),
                exercise_idx,
                len(exercises),
                phase_type
            )

            # Update form_cues with generated cues
            if 'form_cues' in section and coaching.get('form_cues'):
                # Distribute generated cues across existing form_cue positions
                for i, cue in enumerate(section.get('form_cues', [])):
                    if i < len(coaching['form_cues']):
                        cue['text'] = coaching['form_cues'][i]

            exercise_idx += 1

    return workout_data


if __name__ == "__main__":
    # Test the generator
    print("Testing Coach Generator...")

    # Test intro
    print("\n=== Coach Intro ===")
    intro = generate_coach_intro("Morning Power", ["Push-ups", "Squats", "Plank"])
    print(f"Intro: {intro}")

    # Test exercise coaching
    print("\n=== Exercise Coaching ===")
    coaching = generate_exercise_coaching("Push-ups", 0, 5, "intensification")
    print(json.dumps(coaching, indent=2))

    # Test intensity moments
    print("\n=== Intensity Moments ===")
    moments = generate_intensity_moments(300, "strength")
    print(json.dumps(moments, indent=2))
