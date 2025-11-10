import os
import streamlit as st
from html import escape
import subprocess
import shlex
import sys
from typing import Optional


OLLAMA_CMD = "ollama"


def call_ollama(prompt: str, timeout: int = 20) -> Optional[str]:
    """Try to call ollama chat with gemma3:4b. Return text output or None on failure."""
    try:
        # Build command. This assumes `ollama` is installed and on PATH.
        cmd = f"{OLLAMA_CMD} chat gemma3:4b --prompt {shlex.quote(prompt)}"
        proc = subprocess.run(cmd, shell=True, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
        out = proc.stdout.decode("utf-8").strip()
        if out:
            return out
    except Exception as e:
        # Could not call Ollama; return None to allow fallback
        return None
    return None


def generate_local_plan(age: int, health_issues: str, time_per_week: float, goal: str) -> str:
    """Generate a simple week-long exercise plan as fallback when Ollama isn't available."""
    minutes_per_week = int(time_per_week * 60)
    # Ensure at least some minutes are available
    if minutes_per_week <= 0:
        minutes_per_week = 90

    # Distribute minutes across 5 workout days (allowing 2 rest days)
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    schedule = []

    base = minutes_per_week // 5
    extras = minutes_per_week - base * 5

    # Simple templates
    lose_weight_ex = [
        "30-45 min brisk cardio (walk/jog/bike)",
        "30 min HIIT (low-impact if needed)",
        "45 min moderate cardio + core work",
        "30 min circuit training (bodyweight)",
        "45 min long walk or bike ride",
    ]

    gain_muscle_ex = [
        "Upper body strength (push/pull) + 10 min cardio warmup",
        "Lower body strength (squats, lunges) + mobility",
        "Full-body compound lifts (moderate) + core",
        "Hypertrophy session (isolation + compound)",
        "Light full-body or active recovery (mobility, walking)",
    ]

    # Adjust for health issues (very simple rules)
    low_impact = False
    hi_impact_restrictions = ["knee", "joint", "arthritis", "back", "hip"]
    text_lower = (health_issues or "").lower()
    for kw in hi_impact_restrictions:
        if kw in text_lower:
            low_impact = True
            break

    for i in range(7):
        if i < 5:
            minutes = base + (1 if i < extras else 0)
            if goal == "Lose weight":
                ex = lose_weight_ex[i % len(lose_weight_ex)]
                if low_impact:
                    ex = ex.replace("jog", "walk").replace("HIIT", "low-impact HIIT").replace("run", "brisk walk")
            else:
                ex = gain_muscle_ex[i % len(gain_muscle_ex)]
                if low_impact:
                    ex = ex.replace("squats", "sit-to-stand and band work").replace("lifts", "controlled kettlebell or band work")

            schedule.append(f"{days[i]}: ~{minutes} min — {ex}")
        else:
            schedule.append(f"{days[i]}: Rest or active recovery (walking, stretching)")

    plan_lines = [
        '[Hi! This is "UAB Sveikata".]',
        "",
        f"Age: {age}",
        f"Known health issues: {health_issues or 'None'}",
        f"Time available per week: {time_per_week} hours (~{minutes_per_week} minutes)",
        f"Goal: {goal}",
        "",
        "Recommended week-long exercise plan (repeat weekly):",
    ]
    plan_lines.extend(schedule)
    plan_lines.append("")
    plan_lines.append("Please note: \nThis is an AI-generated recommendation that should not be treated as an opinion offered by a professional doctor. ")

    return "\n".join(plan_lines)


def generate_plan(age: int, health_issues: str, time_per_week: float, goal: str) -> str:
    # Read local context file and include it in the prompt sent to the LLM.
    ctx_text = ""
    try:
        ctx_path = os.path.join(os.path.dirname(__file__), "context.txt")
        with open(ctx_path, "r", encoding="utf-8") as f:
            ctx_text = f.read().strip()
    except Exception:
        # If context.txt can't be read, continue without it
        ctx_text = ""

    # Build a clear prompt asking Ollama to produce a week-long plan.
    # The context file (if present) is prepended so the LLM sees it as higher-level instructions.
    prompt_parts = []
    if ctx_text:
        prompt_parts.append("---BEGIN CONTEXT.TXT---\n")
        prompt_parts.append(ctx_text)
        prompt_parts.append("\n---END CONTEXT.TXT---\n\n")

    prompt_parts.append(
        f"You are a helpful assistant. Generate a concise week-long exercise plan tailored to a user with the following inputs:\n"
        f"Age: {age}\nKnown health issues: {health_issues}\nTime available per week (hours): {time_per_week}\nGoal: {goal}\n"
        "Strictly start the plan with the exact text: [Hi! This is \"UAB Sveikata\".]\n"
        "Strictly end the plan with the exact disclaimer text: [Please note: \nThis is an AI-generated recommendation that should not be treated as an opinion offered by a professional doctor. ]\n"
        "Mention that the plan should be repeated weekly. Use short bullet points or daily lines. Keep the plan brief and actionable. Only return the plan content (no extra commentary)."
    )

    prompt = "\n".join(prompt_parts)

    # Send to Ollama and require a response before returning to the user.
    ollama_out = call_ollama(prompt)
    if ollama_out:
        # Ensure start and end tokens are present; if not, enforce them
        if not ollama_out.strip().startswith('[Hi! This is "UAB Sveikata".]'):
            ollama_out = '[Hi! This is "UAB Sveikata".]\n\n' + ollama_out
        if not ollama_out.strip().endswith(']'):
            ollama_out = ollama_out.strip() + "\n\nPlease note: \nThis is an AI-generated recommendation that should not be treated as an opinion offered by a professional doctor. "
        return ollama_out

    # Fallback to local plan generation
    return generate_local_plan(age, health_issues, time_per_week, goal)


def main():
    st.set_page_config(page_title='UAB Sveikata - Weekly Exercise Plan', layout='wide')

    # Load Bootstrap CSS
    st.markdown(
        """
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet" integrity="" crossorigin="anonymous">
        <style>
        .plan-card { padding: 1rem; border-radius: .5rem; background: #f8fafc; }
        .field-label { font-weight: 600; }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.title('UAB Sveikata — Personalized weekly exercise plan')

    col1, col2 = st.columns([1, 1])

    with col1:
        age = st.number_input('Your age', min_value=1, max_value=120, value=30, step=1)
        health_issues = st.text_area('Known health issues (describe here; e.g., knee pain, asthma)', height=80)

    with col2:
        time_per_week = st.number_input('Time available for exercise per week (hours)', min_value=0.0, max_value=168.0, value=3.0, step=0.5)
        goal = st.selectbox('My Goal', ['Lose weight', 'Gain muscles'])

    generate = st.button('Generate plan')

    if generate:
        with st.spinner('Generating your weekly plan…'):
            plan_text = generate_plan(int(age), health_issues.strip(), float(time_per_week), goal)

        # Display plan using Bootstrap card styling
        st.markdown('<div class="card plan-card">', unsafe_allow_html=True)
        st.markdown(f'<pre style="white-space: pre-wrap; font-size: 14px;">{escape(plan_text)}</pre>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)


if __name__ == '__main__':
    main()
