# garmin-mcp-server

Ein lokaler MCP-Server, der Garmin-Connect-Daten (Aktivitäten, Schlaf,
Herzfrequenz, Body Battery, Körperkomposition, Trainingsstatus, Schritte,
VO2max, Rennzeit-Prognosen, Stress, HRV) als Tools für Claude bereitstellt.

Läuft komplett lokal auf deinem Mac. Deine Garmin-Zugangsdaten werden nur
einmalig beim Login abgefragt und **nicht** gespeichert – gespeichert werden
nur die daraus resultierenden Session-Tokens (unter `~/.garmin-mcp-server/`).

## 1. Setup (einmalig, im Terminal)

```bash
git clone https://github.com/gwozdzp/garmin-mcp-server.git
cd garmin-mcp-server

# Virtuelle Umgebung anlegen
python3 -m venv .venv
source .venv/bin/activate

# Abhängigkeiten installieren
pip install -r requirements.txt
```

> Hinweis: Falls du mehrere Python-Versionen hast, stelle sicher, dass
> `python3 --version` mindestens 3.10 anzeigt.

## 2. Bei Garmin Connect anmelden

```bash
source .venv/bin/activate   # falls noch nicht aktiv
python login.py
```

Du wirst nach E-Mail, Passwort und ggf. einem 2FA-Code gefragt. Danach ist
der Login als Datei unter `~/.garmin-mcp-server/tokens` zwischengespeichert.
Diesen Schritt musst du normalerweise nur alle paar Monate wiederholen
(wenn der Token abläuft oder Garmin dich ausloggt).

## 3. In Claude Desktop einbinden

1. Öffne die Claude-Desktop-App.
2. Menüleiste → **Claude** → **Settings…** → Tab **Developer** → **Edit Config**.
   (Das öffnet/erstellt `~/Library/Application Support/Claude/claude_desktop_config.json`.)
3. Trage folgenden Eintrag unter `"mcpServers"` ein (Datei ggf. zusammenführen,
   falls dort schon andere Server stehen):

```json
{
  "mcpServers": {
    "garmin-connect": {
      "command": "/ABSOLUTER/PFAD/ZU/garmin-mcp-server/.venv/bin/python3",
      "args": [
        "/ABSOLUTER/PFAD/ZU/garmin-mcp-server/server.py"
      ]
    }
  }
}
```

4. Claude Desktop komplett beenden und neu starten.
5. Im Chat unten links auf das "Hinzufügen"-Symbol → **Connectors** →
   **Manage connectors** klicken. Dort sollte **garmin-connect** mit seinen
   Tools auftauchen.

## Verfügbare Tools

| Tool | Beschreibung |
|---|---|
| `list_activities` | Letzte Aktivitäten (Laufen, Rad, Schwimmen, ...) |
| `get_activity_details` | Zeitreihen (HF, Distanz) einer einzelnen Aktivität |
| `get_activity_splits` | Runden/Abschnitte, bei Schwimmen Bahnen mit Zügen und SWOLF |
| `get_race_predictions` | Prognostizierte Rennzeiten (5k/10k/HM/Marathon) |
| `get_sleep` | Schlafdaten eines Tages |
| `get_heart_rate` | Herzfrequenzdaten eines Tages |
| `get_stress` | Stresslevel-Verlauf eines Tages |
| `get_hrv` | Herzfrequenzvariabilität eines Tages |
| `get_body_battery` | Body-Battery-Verlauf über einen Zeitraum |
| `get_body_composition` | Gewicht/Körperfett/Muskelmasse über einen Zeitraum |
| `get_steps` | Schritte eines Tages |
| `get_daily_summary` | Tageszusammenfassung (Kalorien, Distanz, Etagen, ...) |
| `get_training_status` | Trainingsstatus eines Tages |
| `get_training_readiness` | Trainingsbereitschaft eines Tages |
| `get_max_metrics` | VO2max & Fitness-Kennzahlen eines Tages |

Alle Datums-Parameter verwenden das Format `YYYY-MM-DD`; ohne Angabe wird
der heutige Tag verwendet.

## Fehlersuche

- **Server taucht nicht auf**: Claude Desktop komplett neu starten, JSON auf
  Syntaxfehler prüfen, Logs unter `~/Library/Logs/Claude/mcp*.log` ansehen.
- **"Kein gültiger Garmin-Login gefunden"**: `python login.py` erneut
  ausführen (im aktivierten venv).
- **`GarminConnectTooManyRequestsError`**: Garmin blockt kurzzeitig zu viele
  Login-/API-Versuche – ein paar Minuten warten.
- Manuell testen, ob der Server überhaupt startet:
  ```bash
  source .venv/bin/activate
  python server.py
  ```
  (Der Prozess hängt dann einfach in stdio – mit Strg+C beenden. Wenn hier
  schon ein Fehler kommt, liegt es nicht an Claude Desktop.)

## Sicherheitshinweis

Dieser Server nutzt die inoffizielle Garmin-Connect-API (`garminconnect`
Bibliothek) über deinen normalen Garmin-Connect-Account – es gibt keine
offizielle, öffentliche Consumer-API von Garmin dafür. Nutzung auf eigenes
Risiko; bei Garmin-seitigen Änderungen kann die Bibliothek zeitweise nicht
funktionieren.
