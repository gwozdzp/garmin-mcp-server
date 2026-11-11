"""Einmal bei Garmin einloggen und die Tokens speichern (das Passwort wird nicht gespeichert)."""

import getpass
import os
from pathlib import Path

from garminconnect import Garmin, GarminConnectAuthenticationError

TOKENSTORE = os.environ.get("GARMIN_TOKENSTORE", str(Path.home() / ".garmin-mcp-server" / "tokens"))


def main():
    Path(TOKENSTORE).mkdir(parents=True, exist_ok=True)

    email = os.environ.get("GARMIN_EMAIL") or input("Garmin E-Mail: ").strip()
    password = os.environ.get("GARMIN_PASSWORD") or getpass.getpass("Passwort: ")

    client = Garmin(email=email, password=password, prompt_mfa=lambda: input("2FA-Code: ").strip())
    try:
        client.login(tokenstore=TOKENSTORE)
    except GarminConnectAuthenticationError as e:
        raise SystemExit(f"Login fehlgeschlagen: {e}")

    print(f"Eingeloggt als {client.display_name}, Tokens liegen in {TOKENSTORE}")


if __name__ == "__main__":
    main()
