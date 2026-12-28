"""
Reads and commits the settings of the network switches with Mercurial.

https://www.mercurial-scm.org/doc/hg.1.html
"""

import json
import os
import subprocess


def run_hg(arguments: list[str]) -> str:
    """
    Runs one hg command in the repository.

    https://docs.python.org/3/library/subprocess.html#subprocess.run

    Args:
        arguments: The command and its flags.

    Returns:
        What the command printed.

    Raises:
        RuntimeError: Mercurial refused the command.
    """
    result = subprocess.run(
        ["hg"] + arguments,
        cwd="/mercurial-repository",
        capture_output=True,
        text=True,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr)

    return result.stdout


def read_network_switch(network_switch_name: str) -> dict:
    """
    Reads the newest committed settings of one network switch.

    Args:
        network_switch_name: The name of the network switch.

    Returns:
        The settings of the network switch.
    """
    text = run_hg(["cat", "--rev", "tip", f"{network_switch_name}.json"])
    return json.loads(text)


def write_network_switch(network_switch: dict) -> None:
    """
    Writes the settings of one network switch without committing them.

    https://docs.python.org/3/library/json.html#json.dump

    Args:
        network_switch: The settings of the network switch.
    """
    name = network_switch["name"]
    path = f"/mercurial-repository/{name}.json"

    with open(path, "w", encoding="utf-8") as file:
        json.dump(network_switch, file, indent=2, ensure_ascii=False)
        file.write("\n")


def find_port(network_switch: dict, port_name: str) -> dict:
    """
    Finds the settings of one port.

    Args:
        network_switch: The settings of the network switch.
        port_name: The name of the port, such as ethernet-1/1.

    Returns:
        The settings of the port.

    Raises:
        RuntimeError: The network switch does not have the port.
    """
    for port in network_switch["ports"]:
        if port["name"] == port_name:
            return port

    raise RuntimeError(f"There is no port named {port_name}")


def commit(user_name: str, message: str) -> str:
    """
    Commits every changed file.

    https://www.mercurial-scm.org/help/commands/commit

    Args:
        user_name: Who made the change.
        message: The commit message.

    Returns:
        What Mercurial printed.

    Raises:
        RuntimeError: Mercurial refused the commit.
    """
    try:
        return run_hg(
            ["commit", "--addremove", "--user", user_name, "--message", message]
        )
    except RuntimeError:
        # Undo the change so the next commit does not include it
        # https://www.mercurial-scm.org/help/commands/revert
        run_hg(["revert", "--all", "--no-backup"])
        raise


def commit_available_network_switches(available: dict) -> None:
    """
    Gives each new network switch and port its first settings.

    The settings that were already present stay the same.

    Args:
        available: What is in slack-app/network-switches-available-in-slack.json.
    """
    # There is no repository the first time
    # https://www.mercurial-scm.org/help/commands/init
    if not os.path.exists("/mercurial-repository/.hg"):
        run_hg(["init"])

    for available_network_switch in available["network-switches"]:
        name = available_network_switch["name"]
        old_ports = []
        ports = []

        if os.path.exists(f"/mercurial-repository/{name}.json"):
            old_ports = read_network_switch(name)["ports"]

        for port_name in available_network_switch["ports"]:
            port = {
                "name": port_name,
                "vlan": available["vlans"][0],
                "label": "",
                "enabled": True,
            }

            # Keep the settings of a port that is already in the repository
            for old_port in old_ports:
                if old_port["name"] == port_name:
                    port = old_port

            ports.append(port)

        write_network_switch(
            {
                "name": name,
                "vlans": available["vlans"],
                "ports": ports,
            }
        )

    # Mercurial prints nothing if no file changed
    # https://www.mercurial-scm.org/help/commands/status
    if run_hg(["status"]) != "":
        commit(
            "slack-to-mercurial",
            "network-switches: update available network switches",
        )
