"""
Fills in the views from slack-app/slack-app-views.

https://docs.slack.dev/surfaces/modals
"""

import json


def build_options(names: list[str]) -> list[dict]:
    """
    Builds the options of one dropdown.

    https://docs.slack.dev/reference/block-kit/composition-objects/option-object/

    Args:
        names: What the user can choose.

    Returns:
        One option for each name.
    """
    options = []

    for name in names:
        text = {"type": "plain_text", "text": name}
        options.append({"text": text, "value": name})

    return options


def build_form() -> dict:
    """
    Builds the form with the closet field.

    Returns:
        The view to send to Slack.
    """
    # https://docs.python.org/3/library/json.html#json.load
    path = "slack-app/network-switches-available-in-slack.json"

    with open(path, encoding="utf-8") as file:
        available = json.load(file)

    closets = []

    for network_switch in available["network-switches"]:
        if network_switch["closet"] not in closets:
            closets.append(network_switch["closet"])

    path = "slack-app/slack-app-views/network-switch-form.json"

    with open(path, encoding="utf-8") as file:
        view = json.load(file)

    fields = ["closet"]
    blocks = []

    # Replace the placeholders in the JSON.
    for block in view["blocks"]:
        if block["block_id"] not in fields:
            continue

        if block["block_id"] == "closet":
            block["element"]["options"] = build_options(closets)

        blocks.append(block)

    view["blocks"] = blocks
    return view
