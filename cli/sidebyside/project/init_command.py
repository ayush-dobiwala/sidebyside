from pathlib import Path

from sidebyside.project.config import CONFIG_FILE_NAME

STARTER_SETTINGS = """\
# SideBySide settings. Change these to match your app.
# SideBySide starts your app twice (old and new version) and sends both the same requests.

# Command that builds your app. Delete this line if your app needs no build step.
# Java example: ./mvnw package -DskipTests
build: npm run build

# Command that starts your app.
# Java example: java -jar target/my-app.jar
start: npm start

# Environment variable your app reads its port from.
# Spring Boot uses SERVER_PORT. Many Node and Python apps use PORT.
portVariable: PORT

# A path that answers once your app is ready, for example /health.
healthCheck: /

# File with your saved requests. Leave it out to let the AI choose all of them.
# requests: sidebyside-requests.json

# Fields to ignore when comparing, such as times and random IDs.
ignore: []

ai:
  # Most requests the AI may send in one run.
  maxRequests: 20
"""


class InitError(Exception):
    pass


def write_starter_settings(folder: Path, force: bool = False) -> Path:
    path = folder / CONFIG_FILE_NAME
    if path.exists() and not force:
        raise InitError(f"{path} already exists. Use --force to replace it.")
    path.write_text(STARTER_SETTINGS, encoding="utf-8")
    return path