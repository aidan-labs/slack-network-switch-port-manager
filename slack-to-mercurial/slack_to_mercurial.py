"""
Connects Slack to Mercurial.

https://google.github.io/styleguide/pyguide.html
"""

import json

import mercurial


def main() -> None:
    """
    Commits the settings of every new network switch and port.
    """
    # https://docs.python.org/3/library/json.html#json.load
    path = "slack-app/network-switches-available-in-slack.json"

    with open(path, encoding="utf-8") as file:
        available = json.load(file)

    mercurial.commit_available_network_switches(available)


if __name__ == "__main__":
    main()
