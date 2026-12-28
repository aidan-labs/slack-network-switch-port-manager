"""
Connects Slack to Mercurial.

https://docs.slack.dev/tools/bolt-python/concepts/socket-mode
https://docs.slack.dev/apis/events-api/using-socket-mode/
https://google.github.io/styleguide/pyguide.html
"""

import json

import mercurial
import slack_bolt
from slack_bolt.adapter import socket_mode


def read_secret(secret_name: str) -> str:
    """
    Reads one Docker secret.

    https://docs.docker.com/compose/how-tos/use-secrets/

    Args:
        secret_name: The name of the secret in compose.yaml.

    Returns:
        What is in the secret.
    """
    with open(f"/run/secrets/{secret_name}", encoding="utf-8") as file:
        return file.read().strip()


def main() -> None:
    """
    Prepares the Mercurial repository and then stays connected to Slack.
    """
    # https://docs.python.org/3/library/json.html#json.load
    path = "slack-app/network-switches-available-in-slack.json"

    with open(path, encoding="utf-8") as file:
        available = json.load(file)

    mercurial.commit_available_network_switches(available)

    app = slack_bolt.App(token=read_secret("slack-bot-token"))
    socket_mode.SocketModeHandler(app, read_secret("slack-app-token")).start()


if __name__ == "__main__":
    main()
