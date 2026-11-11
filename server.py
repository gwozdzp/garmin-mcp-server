"""MCP-Server für meine Garmin-Connect-Daten.

Vorher einmal `python login.py` ausführen, danach reichen die gespeicherten Tokens.
"""

import functools
import json
import os
from datetime import date
from pathlib import Path

from garminconnect import (
    Garmin,
    GarminConnectAuthenticationError,
    GarminConnectConnectionError,
    GarminConnectTooManyRequestsError,
)
from mcp.server.mcpserver import MCPServer

TOKENSTORE = os.environ.get("GARMIN_TOKENSTORE", str(Path.home() / ".garmin-mcp-server" / "tokens"))

mcp = MCPServer(
    name="garmin-connect",
    instructions=(
        "Zugriff auf persönliche Garmin-Connect-Daten: Aktivitäten, Schlaf, Herzfrequenz, "
        "Body Battery, Körperkomposition, Trainingsstatus/-bereitschaft, Schritte, VO2max, "
        "Rennzeit-Prognosen, Stress und HRV. Datumsangaben als YYYY-MM-DD, "
        "ohne Angabe gilt heute."
    ),
)

_client = None


def get_client():
    global _client
    if _client:
        return _client

    # email/passwort nur als fallback, normalerweise reichen die tokens
    client = Garmin(email=os.environ.get("GARMIN_EMAIL"), password=os.environ.get("GARMIN_PASSWORD"))
    try:
        client.login(tokenstore=TOKENSTORE)
    except GarminConnectAuthenticationError as e:
        raise RuntimeError(f"Nicht eingeloggt, bitte `python login.py` ausführen ({e})") from e
    except GarminConnectTooManyRequestsError as e:
        raise RuntimeError(f"Zu viele Anfragen an Garmin, kurz warten ({e})") from e
    except GarminConnectConnectionError as e:
        raise RuntimeError(f"Keine Verbindung zu Garmin ({e})") from e

    _client = client
    return client


def today():
    return date.today().isoformat()


def garmin_tool(func):
    """Registriert das Tool und gibt Fehler als JSON zurück statt abzustürzen."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            result = func(*args, **kwargs)
        except Exception as e:
            result = {"error": str(e)}
        return json.dumps(result, ensure_ascii=False, default=str, indent=2)

    return mcp.tool()(wrapper)


# --- Aktivitäten ---

@garmin_tool
def list_activities(limit: int = 10, activity_type: str | None = None):
    """Letzte Aktivitäten. activity_type z.B. "running", "cycling", "swimming"."""
    activities = get_client().get_activities(0, limit, activitytype=activity_type)
    return [
        {
            "activityId": a.get("activityId"),
            "name": a.get("activityName"),
            "type": (a.get("activityType") or {}).get("typeKey"),
            "startTimeLocal": a.get("startTimeLocal"),
            "durationSeconds": a.get("duration"),
            "distanceMeters": a.get("distance"),
            "averageSpeedMps": a.get("averageSpeed"),
            "averageHR": a.get("averageHR"),
            "maxHR": a.get("maxHR"),
            "calories": a.get("calories"),
            "elevationGainMeters": a.get("elevationGain"),
            "trainingLoad": a.get("activityTrainingLoad"),
            "aerobicTrainingEffect": a.get("aerobicTrainingEffect"),
            "anaerobicTrainingEffect": a.get("anaerobicTrainingEffect"),
        }
        for a in activities
    ]


@garmin_tool
def get_activity_details(activity_id: str, include_charts: bool = False):
    """Details zu einer Aktivität. include_charts lädt die Zeitreihen mit (wird groß)."""
    if include_charts:
        return get_client().get_activity_details(activity_id, maxchart=2000, maxpoly=4000)
    return get_client().get_activity_details(activity_id, maxchart=0, maxpoly=0)


LAP_KEYS = [
    "lapIndex", "startTimeGMT", "distance", "duration", "movingDuration",
    "averageSpeed", "maxSpeed", "averageHR", "maxHR", "calories",
    "averageSWOLF", "averageStrokes", "totalNumberOfStrokes",
    "numberOfActiveLengths", "swimStroke", "intensityType",
    "averageRunCadence", "elevationGain",
]


@garmin_tool
def get_activity_splits(activity_id: str):
    """Runden/Intervalle einer Aktivität, beim Schwimmen auch die einzelnen Bahnen (Züge, SWOLF)."""
    splits = get_client().get_activity_splits(activity_id)
    laps = splits.get("lapDTOs") or []
    if not laps:
        return splits

    result = {
        "activityId": splits.get("activityId") or activity_id,
        "laps": [{k: lap[k] for k in LAP_KEYS if lap.get(k) is not None} for lap in laps],
    }

    lengths = []
    for lap in laps:
        for ln in lap.get("lengthDTOs") or []:
            lengths.append({
                "lap": lap.get("lapIndex"),
                "lengthIndex": ln.get("lengthIndex"),
                "distance": ln.get("distance"),
                "duration": ln.get("duration"),
                "strokes": ln.get("totalNumberOfStrokes"),
                "swolf": ln.get("averageSWOLF"),
                "stroke": ln.get("swimStroke"),
            })
    if lengths:
        result["lengths"] = lengths
    return result


@garmin_tool
def get_race_predictions():
    """Prognostizierte Zeiten für 5k, 10k, Halbmarathon und Marathon."""
    return get_client().get_race_predictions()


# --- Schlaf, Herz, Stress ---

@garmin_tool
def get_sleep(date_: str | None = None):
    """Schlaf der Nacht, die an diesem Tag endet (Dauer, Phasen, Score)."""
    return get_client().get_sleep_data(date_ or today())


@garmin_tool
def get_heart_rate(date_: str | None = None):
    """Herzfrequenz über den Tag inkl. Ruhepuls."""
    return get_client().get_heart_rates(date_ or today())


@garmin_tool
def get_stress(date_: str | None = None):
    """Stresslevel über den Tag."""
    return get_client().get_stress_data(date_ or today())


@garmin_tool
def get_hrv(date_: str | None = None):
    """HRV eines Tages."""
    return get_client().get_hrv_data(date_ or today()) or {"info": "Keine HRV-Daten für diesen Tag."}


# --- Body Battery, Gewicht, Schritte ---

@garmin_tool
def get_body_battery(start_date: str | None = None, end_date: str | None = None):
    """Body Battery für einen Zeitraum (ohne end_date nur ein Tag)."""
    start = start_date or today()
    return get_client().get_body_battery(start, end_date or start)


@garmin_tool
def get_body_composition(start_date: str | None = None, end_date: str | None = None):
    """Gewicht, Körperfett, Muskelmasse usw. für einen Zeitraum."""
    start = start_date or today()
    return get_client().get_body_composition(start, end_date or start)


@garmin_tool
def get_steps(date_: str | None = None):
    """Schritte über den Tag."""
    return get_client().get_steps_data(date_ or today())


@garmin_tool
def get_daily_summary(date_: str | None = None):
    """Tageswerte: Kalorien, Distanz, Etagen, Intensitätsminuten, Ruhepuls usw."""
    return get_client().get_stats(date_ or today())


# --- Training ---

@garmin_tool
def get_training_status(date_: str | None = None):
    """Trainingsstatus (produktiv, überlastet, Erholung, ...)."""
    return get_client().get_training_status(date_ or today())


@garmin_tool
def get_training_readiness(date_: str | None = None):
    """Training Readiness Score."""
    return get_client().get_training_readiness(date_ or today())


@garmin_tool
def get_max_metrics(date_: str | None = None):
    """VO2max und ähnliche Fitnesswerte."""
    return get_client().get_max_metrics(date_ or today())


if __name__ == "__main__":
    mcp.run(transport="stdio")
