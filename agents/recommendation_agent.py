import os

import requests
from dotenv import load_dotenv


load_dotenv()

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")


def _activity_lines(activities, limit=8):
    if not isinstance(activities, list):
        return "None listed."

    lines = []
    for item in activities:
        if isinstance(item, dict):
            name = str(item.get("name") or "").strip()
            kind = str(item.get("kind") or "").split(",")[0].strip()
            if not name:
                continue
            lines.append(f"- {name}" + (f" ({kind})" if kind else ""))
        elif item:
            lines.append(f"- {item}")

        if len(lines) >= limit:
            break

    return "\n".join(lines) or "None listed."


def _weather_line(weather):
    if not isinstance(weather, dict):
        return "Unavailable."

    return (
        f"{weather.get('temperature')} C, "
        f"humidity {weather.get('humidity')}%, "
        f"wind {weather.get('wind_speed')} km/h"
    )


def _budget_line(budget):
    if not isinstance(budget, dict):
        return "Unavailable."

    total = budget.get("total_estimated_cost")
    currency = budget.get("currency") or ""
    return f"{total} {currency}".strip()


class RecommendationAgent:

    def run(
        self,
        destination,
        days,
        weather,
        activities,
        budget
    ):

        prompt = f"""
You are a travel planner. Write a short itinerary.

Destination: {destination}
Days: {days}
Weather: {_weather_line(weather)}
Budget: {_budget_line(budget)}
Attractions:
{_activity_lines(activities)}

Include the best activities, one plan per day, the budget, and two practical tips.
Use at most 220 words.
"""

        try:
            response = requests.post(
                f"{OLLAMA_HOST}/api/chat",
                json={
                    "model": OLLAMA_MODEL,
                    "messages": [
                        {"role": "user", "content": prompt}
                    ],
                    "stream": False,
                    "options": {
                        "num_predict": 280,
                        "temperature": 0.4,
                        "num_ctx": 2048,
                    },
                },
                timeout=120,
            )
            response.raise_for_status()
        except requests.Timeout as exc:
            raise RuntimeError(
                f"{OLLAMA_MODEL} took too long to write the itinerary. "
                "Try again in a moment."
            ) from exc
        except requests.ConnectionError as exc:
            raise RuntimeError(
                "Could not reach Ollama at "
                f"{OLLAMA_HOST}. Install Ollama, start it, "
                f"and run: ollama pull {OLLAMA_MODEL}"
            ) from exc
        except requests.HTTPError as exc:
            raise RuntimeError(
                f"Ollama request for {OLLAMA_MODEL} failed "
                f"({response.status_code}): {response.text}"
            ) from exc

        text = (
            (response.json().get("message") or {})
            .get("content", "")
            .strip()
        )

        if not text:
            raise RuntimeError(
                f"{OLLAMA_MODEL} returned an empty itinerary."
            )

        return text
