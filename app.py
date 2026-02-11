#!/usr/bin/env python3
"""
Workout Generator Web App
- Enter a workout description
- OpenAI generates the workout JSON
- Existing generator creates the audio
- Audio plays in browser / available for download
- Multi-week periodized workout plans
"""

from flask import Flask, render_template, request, jsonify, send_file, session, redirect, url_for
import openai
import subprocess
import os
import json

from plan_generator import (
    generate_plan_structure,
    generate_day_workout,
    save_plan,
    load_plan,
    update_plan_progress,
    get_plan_summary
)

from coach_generator import inject_coaching_into_workout

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'workout-generator-secret-key-change-in-prod')

# OpenAI API key from environment
openai.api_key = os.environ.get('OPENAI_API_KEY')

SYSTEM_PROMPT = """You generate workout JSON configs for an audio workout generator.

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
  "intro": {
    "duration_beats": 16,
    "elements": [
      {"beat": 0, "text": "Plank. Get into position."},
      {"beat": 8, "text": "Three"},
      {"beat": 10, "text": "Two"},
      {"beat": 12, "text": "One"},
      {"beat": 14, "text": "Hold"}
    ]
  },
  "time_calls": [
    {"at_beat": 22, "text": "Ten seconds"},
    {"at_beat": 44, "text": "Twenty seconds"},
    {"at_beat": 55, "text": "Almost there"}
  ],
  "outro": {
    "duration_beats": 8,
    "elements": [
      {"beat": 0, "text": "Release. Great job."}
    ]
  }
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

IMPORTANT:
- Always include 3-2-1 countdown in exercise intros
- Add form_cues at halfway and last rep for rep-based exercises
- Add time_calls every 10 seconds for hold exercises
- Include motivational cues throughout
- Output ONLY the JSON, no explanation or markdown"""


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/generate', methods=['POST'])
def generate():
    description = request.json.get('description', '')
    voice_provider = request.json.get('voice_provider', 'elevenlabs')

    if not openai.api_key:
        return jsonify({'error': 'OpenAI API key not set. Export OPENAI_API_KEY environment variable.'}), 500

    try:
        # Call OpenAI to generate workout JSON
        response = openai.chat.completions.create(
            model="gpt-5.2",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Create a workout: {description}"}
            ],
            temperature=0.7
        )

        workout_json = response.choices[0].message.content

        # Clean up JSON (remove markdown code blocks if present)
        workout_json = workout_json.strip()
        if workout_json.startswith('```'):
            workout_json = workout_json.split('\n', 1)[1]
        if workout_json.endswith('```'):
            workout_json = workout_json.rsplit('\n', 1)[0]
        workout_json = workout_json.strip()

        # Validate JSON
        workout_data = json.loads(workout_json)

        # Inject voice provider into audio settings
        if 'audio_settings' not in workout_data:
            workout_data['audio_settings'] = {}
        workout_data['audio_settings']['voice_provider'] = voice_provider

        # Inject coach-generated content (intro, intensity moments)
        workout_data = inject_coaching_into_workout(workout_data)

        # Save to workout.json
        with open('workout.json', 'w') as f:
            json.dump(workout_data, f, indent=2)

        # Run the generator
        result = subprocess.run(
            ['python3', 'generate.py'],
            capture_output=True,
            text=True,
            cwd=os.path.dirname(os.path.abspath(__file__))
        )

        if result.returncode != 0:
            return jsonify({'error': f'Generator failed: {result.stderr}'}), 500

        return jsonify({'success': True, 'workout': workout_data})

    except json.JSONDecodeError as e:
        return jsonify({'error': f'Invalid JSON from OpenAI: {str(e)}'}), 500
    except openai.OpenAIError as e:
        return jsonify({'error': f'OpenAI API error: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/audio')
def audio():
    audio_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output.mp3')
    if not os.path.exists(audio_path):
        return jsonify({'error': 'No audio file generated yet'}), 404
    return send_file(audio_path, mimetype='audio/mpeg')


@app.route('/download')
def download():
    audio_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output.mp3')
    if not os.path.exists(audio_path):
        return jsonify({'error': 'No audio file generated yet'}), 404
    return send_file(audio_path, mimetype='audio/mpeg', as_attachment=True, download_name='workout.mp3')


@app.route('/samples')
def samples_page():
    return render_template('samples.html')


@app.route('/samples/<filename>')
def serve_sample(filename):
    samples_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'samples')
    sample_path = os.path.join(samples_dir, filename)
    if not os.path.exists(sample_path):
        return jsonify({'error': 'Sample not found'}), 404
    return send_file(sample_path, mimetype='audio/wav')


@app.route('/demos')
def demos_page():
    return render_template('demos.html')


@app.route('/demos/<filename>')
def serve_demo(filename):
    demos_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'demos')
    demo_path = os.path.join(demos_dir, filename)
    if not os.path.exists(demo_path):
        return jsonify({'error': 'Demo not found'}), 404
    mimetype = 'audio/mpeg' if filename.endswith('.mp3') else 'audio/wav'
    return send_file(demo_path, mimetype=mimetype)


# =============================================================================
# Multi-Week Plan Routes
# =============================================================================

PLANS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'plans')


@app.route('/plan')
def plan_entry():
    """Entry point - shows onboarding or redirects to calendar if plan exists."""
    plan_id = session.get('active_plan_id')
    if plan_id:
        plan = load_plan(plan_id, PLANS_DIR)
        if plan:
            return redirect(url_for('plan_calendar'))

    return redirect(url_for('plan_onboarding'))


@app.route('/plan/new')
def plan_onboarding():
    """Show the onboarding questionnaire."""
    # Clear any existing plan from session
    session.pop('active_plan_id', None)
    return render_template('onboarding.html')


@app.route('/plan/generate', methods=['POST'])
def plan_generate():
    """Generate a new plan from questionnaire answers."""
    questionnaire = request.json

    # Validate required fields
    required = ['goal', 'experience', 'days_per_week', 'equipment', 'duration_weeks']
    for field in required:
        if field not in questionnaire:
            return jsonify({'error': f'Missing required field: {field}'}), 400

    try:
        # Generate the plan structure
        plan = generate_plan_structure(questionnaire)

        # Save to disk
        save_plan(plan, PLANS_DIR)

        # Store in session
        session['active_plan_id'] = plan['id']

        return jsonify({'success': True, 'plan_id': plan['id']})

    except json.JSONDecodeError as e:
        return jsonify({'error': f'Invalid JSON from AI: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/plan/calendar')
def plan_calendar():
    """Show the calendar view of the active plan."""
    plan_id = session.get('active_plan_id')
    if not plan_id:
        return redirect(url_for('plan_onboarding'))

    plan = load_plan(plan_id, PLANS_DIR)
    if not plan:
        session.pop('active_plan_id', None)
        return redirect(url_for('plan_onboarding'))

    # Calculate progress
    total_training_days = sum(
        1 for mc in plan['microcycles']
        for d in mc['days']
        if d['type'] == 'training'
    )
    completed_days = plan['progress']['completed_days']
    completed_count = len(completed_days)
    progress_percent = round(completed_count / total_training_days * 100) if total_training_days > 0 else 0
    current_week = plan['progress']['current_week']

    # Find current mesocycle
    current_mesocycle = plan['mesocycles'][0]
    for meso in plan['mesocycles']:
        if current_week in meso['weeks']:
            current_mesocycle = meso
            break

    # Find suggested next day (first incomplete training day in current week)
    suggested_day = None
    for mc in plan['microcycles']:
        if mc['week_number'] == current_week:
            for d in mc['days']:
                if d['type'] == 'training' and [current_week, d['day_number']] not in completed_days:
                    suggested_day = d['day_number']
                    break
            break

    return render_template('calendar.html',
        plan=plan,
        progress_percent=progress_percent,
        completed_count=completed_count,
        total_training_days=total_training_days,
        current_week=current_week,
        current_mesocycle=current_mesocycle,
        completed_days=completed_days,
        suggested_day=suggested_day
    )


@app.route('/plan/day/<int:week>/<int:day_num>')
def plan_day(week, day_num):
    """Show a specific workout day."""
    plan_id = session.get('active_plan_id')
    if not plan_id:
        return redirect(url_for('plan_onboarding'))

    plan = load_plan(plan_id, PLANS_DIR)
    if not plan:
        session.pop('active_plan_id', None)
        return redirect(url_for('plan_onboarding'))

    # Find the day
    day = None
    microcycle = None
    for mc in plan['microcycles']:
        if mc['week_number'] == week:
            microcycle = mc
            for d in mc['days']:
                if d['day_number'] == day_num:
                    day = d
                    break
            break

    if not day or not microcycle:
        return jsonify({'error': 'Day not found'}), 404

    if day['type'] == 'rest':
        return redirect(url_for('plan_calendar'))

    # Get mesocycle info
    mesocycle = plan['mesocycles'][microcycle['mesocycle_index']]

    # Check if completed
    is_completed = [week, day_num] in plan['progress']['completed_days']

    return render_template('workout_day.html',
        plan=plan,
        week=week,
        day_num=day_num,
        day=day,
        mesocycle=mesocycle,
        is_completed=is_completed
    )


@app.route('/plan/start/<int:week>/<int:day_num>', methods=['POST'])
def plan_start_workout(week, day_num):
    """Generate audio for a specific workout day."""
    plan_id = session.get('active_plan_id')
    if not plan_id:
        return jsonify({'error': 'No active plan'}), 400

    plan = load_plan(plan_id, PLANS_DIR)
    if not plan:
        return jsonify({'error': 'Plan not found'}), 404

    voice_provider = request.json.get('voice_provider', 'elevenlabs') if request.json else 'elevenlabs'

    try:
        # Generate workout JSON for this day
        workout_data = generate_day_workout(plan, week, day_num)

        # Inject voice provider
        if 'audio_settings' not in workout_data:
            workout_data['audio_settings'] = {}
        workout_data['audio_settings']['voice_provider'] = voice_provider

        # Get mesocycle phase for coaching context
        microcycle = None
        for mc in plan['microcycles']:
            if mc['week_number'] == week:
                microcycle = mc
                break
        phase_type = "accumulation"
        if microcycle:
            mesocycle = plan['mesocycles'][microcycle['mesocycle_index']]
            phase_type = mesocycle.get('phase_type', 'accumulation')

        # Inject coach-generated content
        workout_data = inject_coaching_into_workout(workout_data, phase_type)

        # Save to workout.json
        workout_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'workout.json')
        with open(workout_path, 'w') as f:
            json.dump(workout_data, f, indent=2)

        # Run the audio generator
        result = subprocess.run(
            ['python3', 'generate.py'],
            capture_output=True,
            text=True,
            cwd=os.path.dirname(os.path.abspath(__file__))
        )

        if result.returncode != 0:
            return jsonify({'error': f'Audio generator failed: {result.stderr}'}), 500

        return jsonify({'success': True, 'workout': workout_data})

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/plan/complete/<int:week>/<int:day_num>', methods=['POST'])
def plan_complete_workout(week, day_num):
    """Mark a workout day as complete."""
    plan_id = session.get('active_plan_id')
    if not plan_id:
        return jsonify({'error': 'No active plan'}), 400

    try:
        updated_plan = update_plan_progress(plan_id, week, day_num, PLANS_DIR)
        if not updated_plan:
            return jsonify({'error': 'Plan not found'}), 404

        return jsonify({'success': True})

    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, port=5050)
