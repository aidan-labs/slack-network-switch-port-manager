"""
Fills in the views from slack-app/slack-app-views.

https://docs.slack.dev/surfaces/modals
"""

import json


def read_dropdown(fields: dict, block_id: str, action_id: str) -> str | None:
    """
    Reads what is chosen in one dropdown.

    Args:
        fields: The fields of the form as Slack sends them.
        block_id: The ID of the block that has the dropdown.
        action_id: The ID of the dropdown.

    Returns:
        The value that is chosen, or None if the dropdown is not on the form
        yet or if nothing is chosen.
    """
    if block_id not in fields:
        return None

    selected_option = fields[block_id][action_id]["selected_option"]

    if selected_option is None:
        return None

    return selected_option["value"]


def read_form(view: dict) -> dict:
    """
    Reads what the user chose in the form.

    https://docs.slack.dev/reference/interaction-payloads/view-interactions-payload/

    Args:
        view: The form as Slack sends it.

    Returns:
        The value of each field, or None if it is not on the form yet or if
        nothing is chosen.
    """
    fields = view["state"]["values"]
    closet = read_dropdown(fields, "closet", "closet")
    network_switch = read_dropdown(
        fields, f"network-switch-in-{closet}", "network-switch"
    )
    action = read_dropdown(fields, "action", "action")
    port = read_dropdown(fields, f"port-on-{network_switch}", "port")
    vlan = read_dropdown(fields, "vlan", "vlan")
    label = None

    if "label" in fields:
        label = fields["label"]["label"]["value"]

        # An empty label is null
        if label is None:
            label = ""

    address = None

    if "address" in fields:
        address = fields["address"]["address"]["value"]

    return {
        "closet": closet,
        "network-switch": network_switch,
        "action": action,
        "port": port,
        "vlan": vlan,
        "label": label,
        "address": address,
    }


def choose_fields_to_show(form: dict) -> list[str]:
    """
    Chooses the fields that the form needs for what is chosen so far.

    Args:
        form: What the user chose, from read_form.

    Returns:
        The names of the fields, in order.
    """
    if form["action"] is None:
        return ["action"]

    if form["action"] == "find-device":
        return ["action", "address"]

    if form["closet"] is None:
        return ["action", "closet"]

    if form["network-switch"] is None:
        return ["action", "closet", "network-switch"]

    if form["action"] == "vlans":
        return ["action", "closet", "network-switch"]

    if form["action"] == "paint":
        return ["action", "closet", "network-switch", "port", "vlan"]

    if form["action"] == "label":
        return ["action", "closet", "network-switch", "port", "label"]

    return ["action", "closet", "network-switch", "port"]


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


def build_form(form: dict) -> dict:
    """
    Builds the form with the fields for what is chosen so far.

    Args:
        form: What the user chose, from read_form.

    Returns:
        The view to send to Slack.
    """
    # https://docs.python.org/3/library/json.html#json.load
    path = "slack-app/network-switches-available-in-slack.json"

    with open(path, encoding="utf-8") as file:
        available = json.load(file)

    closet = form["closet"]
    network_switch_name = form["network-switch"]
    closets = []
    network_switches = []
    ports = []
    vlans = []

    for network_switch in available["network-switches"]:
        if network_switch["closet"] not in closets:
            closets.append(network_switch["closet"])

        if network_switch["closet"] == closet:
            network_switches.append(network_switch["name"])

        if network_switch["name"] == network_switch_name:
            ports = network_switch["ports"]

    for vlan in available["vlans"]:
        vlans.append(str(vlan))

    path = "slack-app/slack-app-views/network-switch-form.json"

    with open(path, encoding="utf-8") as file:
        view = json.load(file)

    fields = choose_fields_to_show(form)
    blocks = []

    # Replace the placeholders in the JSON
    # Slack keeps the old choice in a field unless its block ID changes
    # https://docs.slack.dev/reference/block-kit/blocks/input-block/
    for block in view["blocks"]:
        if block["block_id"] not in fields:
            continue

        if block["block_id"] == "closet":
            block["element"]["options"] = build_options(closets)
        elif block["block_id"] == "network-switch":
            block["block_id"] = f"network-switch-in-{closet}"
            block["element"]["options"] = build_options(network_switches)
        elif block["block_id"] == "port":
            block["block_id"] = f"port-on-{network_switch_name}"
            block["element"]["options"] = build_options(ports)
        elif block["block_id"] == "vlan":
            block["element"]["options"] = build_options(vlans)

        blocks.append(block)

    view["blocks"] = blocks
    return view


def build_confirmation(form: dict, description: str) -> dict:
    """
    Builds the view that asks the user to confirm the change.

    Args:
        form: What the user chose, from read_form.
        description: The change, in words.

    Returns:
        The view to send to Slack.
    """
    path = "slack-app/slack-app-views/network-switch-change-confirmation.json"

    with open(path, encoding="utf-8") as file:
        view = json.load(file)

    view["blocks"][0]["text"]["text"] = description
    # Sent back when Confirm is clicked
    view["private_metadata"] = json.dumps(form)
    return view


def build_details(title: str, text: str, external_id: str) -> dict:
    """
    Builds the view that shows text.

    Args:
        title: The title of the view.
        text: The text to show. Each paragraph becomes its own block.
        external_id: The ID to find the view again with.

    Returns:
        The view to send to Slack.
    """
    path = "slack-app/slack-app-views/network-switch-details.json"

    with open(path, encoding="utf-8") as file:
        view = json.load(file)

    view["title"]["text"] = title
    view["external_id"] = external_id
    view["blocks"] = []

    for paragraph in text.split("\n\n"):
        block_text = {"type": "mrkdwn", "text": paragraph}
        view["blocks"].append({"type": "section", "text": block_text})

    return view
