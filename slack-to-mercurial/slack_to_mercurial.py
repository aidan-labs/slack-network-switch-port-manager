"""
Connects Slack to Mercurial.

https://docs.slack.dev/tools/bolt-python/concepts/socket-mode
https://docs.slack.dev/apis/events-api/using-socket-mode/
https://google.github.io/styleguide/pyguide.html
"""

import html
import json
import threading
import time
import urllib.parse
import urllib.request

import mercurial
import slack
import slack_bolt
from slack_bolt.adapter import socket_mode

# Only one user can commit at a time or else one could undo another change made at the same time
# Bolt can answer several users at the same time by using threads
# https://github.com/slackapi/python-slack-sdk/blob/main/slack_sdk/socket_mode/builtin/client.py
# https://realpython.com/python-thread-lock/
COMMIT_LOCK = threading.Lock()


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


def list_change_steps(form: dict, port: dict) -> list[dict]:
    """
    Lists the commits that a change needs.
    Only bouncing a port needs two.

    The descriptions follow the commit messages of Mercurial itself.
    https://wiki.mercurial-scm.org/ContributingChanges

    Args:
        form: What the user chose, from slack.read_form.
        port: The settings of the port now.

    Returns:
        The setting to change, its new value, and the description of each
        commit.
    """
    if form["action"] == "paint":
        old_vlan = port["vlan"]
        new_vlan = int(form["vlan"])
        description = f"change vlan from {old_vlan} to {new_vlan}"
        return [{"setting": "vlan", "value": new_vlan, "description": description}]

    if form["action"] == "label":
        label = form["label"]
        description = f'change label to "{label}"'

        if label == "":
            description = "remove label"

        return [{"setting": "label", "value": label, "description": description}]

    if form["action"] == "enable":
        return [{"setting": "enabled", "value": True, "description": "enable"}]

    if form["action"] == "disable":
        return [{"setting": "enabled", "value": False, "description": "disable"}]

    return [
        {
            "setting": "enabled",
            "value": False,
            "description": "disable for bounce",
        },
        {
            "setting": "enabled",
            "value": True,
            "description": "enable after bounce",
        },
    ]


def only_allow_some_users(
    context: slack_bolt.BoltContext, ack: slack_bolt.Ack, next
) -> slack_bolt.BoltResponse | None:
    """
    Stops everyone who is not in allowed-slack-user-ids.

    https://docs.slack.dev/tools/bolt-python/concepts/global-middleware

    Args:
        context: Has the ID of the user.
        ack: Answers Slack.
        next: The function that lets the user continue.

    Returns:
        The answer for a user who is not allowed, or None.
    """
    # This file is expected to have one ID on each line
    if context.user_id in read_secret("allowed-slack-user-ids").splitlines():
        return next()

    return ack(text="You do not have permission to use this app.")


def open_form(ack: slack_bolt.Ack, body: dict, client) -> None:
    """
    Opens the form with only the action field.

    https://docs.slack.dev/tools/bolt-python/concepts/commands
    https://docs.slack.dev/interactivity/implementing-slash-commands/
    https://docs.slack.dev/reference/methods/views.open/

    Args:
        ack: Answers Slack.
        body: What Slack sent.
        client: The slack_sdk.WebClient that calls the Slack API.
    """
    ack()
    empty_form = {"action": None, "closet": None, "network-switch": None}
    view = slack.build_form(empty_form)
    client.views_open(trigger_id=body["trigger_id"], view=view)


def show_next_field(ack: slack_bolt.Ack, body: dict, client) -> None:
    """
    Adds the next field after the user chooses something.

    https://docs.slack.dev/tools/bolt-python/concepts/actions
    https://docs.slack.dev/reference/methods/views.update/

    Args:
        ack: Answers Slack.
        body: What Slack sent.
        client: The slack_sdk.WebClient that calls the Slack API.
    """
    ack()
    form = slack.read_form(body["view"])
    view = slack.build_form(form)
    client.views_update(view_id=body["view"]["id"], view=view)


def answer_form(ack: slack_bolt.Ack, body: dict, view: dict, client) -> None:
    """
    Answers after Next is clicked.

    https://docs.slack.dev/reference/interaction-payloads/view-interactions-payload/

    Args:
        ack: Answers Slack.
        body: What Slack sent.
        view: The form as Slack sends it.
        client: The slack_sdk.WebClient that calls the Slack API.
    """
    form = slack.read_form(view)

    for field in slack.choose_fields_to_show(form):
        if form[field] is None:
            # Next was clicked too soon so show the form again
            ack(response_action="update", view=slack.build_form(form))
            return

    if form["action"] == "port-status":
        show_details(ack, body, client, form, "Port Status")
    elif form["action"] == "vlans":
        show_details(ack, body, client, form, "VLANs")
    elif form["action"] == "port-history":
        show_details(ack, body, client, form, "Port History")
    elif form["action"] == "find-device":
        show_details(ack, body, client, form, "Find a Device")
    else:
        show_confirmation(ack, form)


def show_confirmation(ack: slack_bolt.Ack, form: dict) -> None:
    """
    Shows the change and asks the user to confirm it.

    Args:
        ack: Answers Slack.
        form: What the user chose, from slack.read_form.
    """
    network_switch_name = form["network-switch"]
    port_name = form["port"]
    network_switch = mercurial.read_network_switch(network_switch_name)
    port = mercurial.find_port(network_switch, port_name)
    steps = list_change_steps(form, port)

    if port[steps[0]["setting"]] == steps[0]["value"]:
        # Slack shows this under the port field and keeps the form open
        # https://docs.slack.dev/tools/bolt-python/concepts/view-submissions
        # https://developers.google.com/tech-writing/error-messages
        error = "Port already has this configuration"
        block_id = f"port-on-{network_switch_name}"
        ack(response_action="errors", errors={block_id: error})
        return

    descriptions = []

    for step in steps:
        descriptions.append(step["description"])

    description = f"{network_switch_name} {port_name}: "
    description += ", ".join(descriptions)
    view = slack.build_confirmation(form, description)
    ack(response_action="push", view=view)


def show_details(
    ack: slack_bolt.Ack, body: dict, client, form: dict, title: str
) -> None:
    """
    Shows the response of mercurial-to-network-switches.

    It shows loading first and then replaces it, because Slack wants an answer
    within three seconds.
    https://docs.slack.dev/interactivity/handling-user-interaction
    https://docs.slack.dev/surfaces/modals

    Args:
        ack: Answers Slack.
        body: What Slack sent.
        client: The slack_sdk.WebClient that calls the Slack API.
        form: What the user chose, from slack.read_form.
        title: The title of the view.
    """
    # Slack uses this ID to find the view again
    # The trigger ID is different each time, so it can be the ID of the view too
    # https://docs.slack.dev/reference/methods/views.update/
    external_id = body["trigger_id"]
    view = slack.build_details(title, "Loading...", external_id)
    ack(response_action="push", view=view)

    action = form["action"]
    # https://docs.python.org/3/library/urllib.parse.html#urllib.parse.urlencode
    query = urllib.parse.urlencode(
        {
            "network-switch": form["network-switch"],
            "port": form["port"],
            "address": form["address"],
        }
    )
    address = f"http://mercurial-to-network-switches:8080/{action}?{query}"

    # https://docs.python.org/3/library/urllib.request.html#urllib.request.urlopen
    try:
        with urllib.request.urlopen(address) as response:
            text = response.read().decode()
    except OSError as error:
        # https://docs.slack.dev/messaging/formatting-message-text/#escaping
        text = html.escape(str(error), quote=False)

    # Slack cannot find the view until it has opened
    # https://docs.python.org/3/library/time.html#time.sleep
    time.sleep(1)
    view = slack.build_details(title, text, external_id)
    client.views_update(external_id=external_id, view=view)


def commit_change(ack: slack_bolt.Ack, body: dict, view: dict, client) -> None:
    """
    Commits the change after Confirm is clicked.

    The user gets a message about each commit.
    https://docs.slack.dev/reference/methods/chat.postMessage/

    Args:
        ack: Answers Slack.
        body: What Slack sent.
        view: The confirmation as Slack sends it.
        client: The slack_sdk.WebClient that calls the Slack API.
    """
    ack(response_action="clear")
    form = json.loads(view["private_metadata"])
    user_id = body["user"]["id"]
    # https://docs.slack.dev/reference/methods/users.info/
    user = client.users_info(user=user_id)["user"]
    user_name = user["real_name"]
    network_switch_name = form["network-switch"]
    port_name = form["port"]

    with COMMIT_LOCK:
        network_switch = mercurial.read_network_switch(network_switch_name)
        port = mercurial.find_port(network_switch, port_name)

        for step in list_change_steps(form, port):
            port[step["setting"]] = step["value"]
            mercurial.write_network_switch(network_switch)
            message = f"{network_switch_name} {port_name}: "
            message += step["description"]

            # The hook in Mercurial prints the response of the switch
            try:
                response = mercurial.commit(f"{user_name} {user_id}", message)
            except RuntimeError as error:
                # https://docs.slack.dev/messaging/formatting-message-text/#escaping
                text = "Not committed\n"
                text += html.escape(str(error), quote=False)
                client.chat_postMessage(channel=user_id, text=text)
                return

            # Opens the page of the commit in hgweb
            # https://docs.slack.dev/messaging/formatting-message-text/#linking-urls
            link = "<http://localhost:8000/rev/{node|short}|{node|short}>"
            link = mercurial.run_hg(["log", "--rev", "tip", "--template", link])
            text = f"Committed changeset {link}\n"
            text += html.escape(f"{message}\n{response}", quote=False)
            # A user ID as the channel sends a direct message
            client.chat_postMessage(channel=user_id, text=text)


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
    app.middleware(only_allow_some_users)
    app.command("/network-switch-port-manager")(open_form)
    app.action("closet")(show_next_field)
    app.action("network-switch")(show_next_field)
    app.action("action")(show_next_field)
    app.view("network-switch-form")(answer_form)
    app.view("network-switch-change-confirmation")(commit_change)
    socket_mode.SocketModeHandler(app, read_secret("slack-app-token")).start()


if __name__ == "__main__":
    main()
