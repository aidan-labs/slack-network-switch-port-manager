# Mercurial to Network Switches

This applies the settings in Mercurial to the network switches. `Mercurial.fs` reads from Mercurial, `NetworkSwitches.fs` sends requests to the network switches, and `MercurialToNetworkSwitches.fs` connects the two.

When it starts, it applies the newest settings of every network switch.

After that it waits for requests. The hook in Mercurial sends one to `/apply-commit`, which applies just the network switches that one commit changed. Slack uses `/port-status`, `/vlans`, `/port-history`, and `/find-device` to view things.

## Pushing Changes to the Network Switches

Changes are pushed with [the `set` method of SR Linux's JSON-RPC interface](https://learn.srlinux.dev/tutorials/programmability/json-rpc/basics/#set).

I also used [`replace`](https://learn.srlinux.dev/tutorials/programmability/json-rpc/basics/#replace) instead of `update`, because it also removes what is not in the settings anymore.

If SR Linux refuses the change, the response says `Not applied to the network switch`, with [the error from SR Linux](https://learn.srlinux.dev/tutorials/programmability/json-rpc/basics/#error-handling) as it is.

## Reading From the Network Switches

I read the state of the ports and VLANs with [the `get` method of SR Linux's JSON-RPC interface](https://learn.srlinux.dev/tutorials/programmability/json-rpc/basics/#get).

## Finding a Device

A request to `/find-device` looks for a device on every network switch. Each one has a [MAC table](https://learn.srlinux.dev/cli/show-commands/network-instance/), which has the port that each MAC address was last seen on.

The MAC table does not have IP addresses, so I also turned on [proxy-ARP with dynamic learning](https://documentation.nokia.com/srlinux/24-10/books/vpn-services/evpn-vxlan-tunnels-layer-2.html). The network switch then learns the IP address of a device from the ARP messages that the device sends. A device that has not sent any yet can only be found by its MAC address.

## Port History

The port history is the 20 newest commits about a port, from [`hg log`](https://www.mercurial-scm.org/help/commands/log).

The date is written like [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339#section-5.6). I left out the seconds, and used a space instead of the `T` because it is easier to read in my opinion.

## Notes for Testing for Myself

This is more or less involved, so just to get the whole app working. See the [root README](../README.md).
