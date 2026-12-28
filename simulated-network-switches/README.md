# Simulated Network Switches

I don't have any physical network switches so I decided to use Nokia SR Linux to run virtual ones. Each network switch runs Nokia SR Linux inside a container, and [containerlab](https://containerlab.dev) deploys them using `simulated-network-switches.clab.yml`.

## Starting Configuration

The `network-switch-starting-configuration.cfg` file is just the starting configuration for the network switches. I did this just so something existed on them so I could test. Specifically, all ports are enabled and on VLAN 10.

The settings are based on [Nokia's example for VLANs](https://github.com/srl-labs/srlinux-vlan-handling-lab/blob/main/configs/srl.cfg).

SR Linux supports both a [flat syntax](https://containerlab.dev/manual/kinds/srl/#__tabbed_2_2) and a [bracketed syntax](https://containerlab.dev/manual/kinds/srl/#__tabbed_2_1). I chose the bracketed one because I thought it looked nicer. These are the examples I followed too:

- [The bracketed test file of Nokia's language server](https://github.com/srl-labs/srpls/blob/main/tests/configs/srlinux/valid-brace.srl.cfg)
- [A bracketed SR Linux config in a containerlab example](https://github.com/srl-labs/containerlab/blob/main/lab-examples/srlvjunos01/srl.cli)

I did not use it, but I came across the [Nokia SR Linux & SR OS Language Server Visual Studio Code extension](https://marketplace.visualstudio.com/items?itemName=srl-labs.sr-vscode) which can be used for formatting.

## Simulated Devices

Each network switch also has one simulated device plugged into `ethernet-1/1`. They are just small Linux containers.

## Notes for Testing for Myself

### Create the Testing Machine

All ran from the root folder of the project.

First create a Linux machine and open a shell in it:

```bash
# https://docs.orbstack.dev/machines/
# https://docs.orbstack.dev/machines/distros#distro-versions
orb create ubuntu:noble machine-for-testing
orb -m machine-for-testing
```

Then install Docker and containerlab using containerlab's [quick setup script](https://github.com/srl-labs/containerlab/blob/main/utils/quick-setup.sh):

```bash
# https://containerlab.dev/install/#quick-setup
curl -sL https://containerlab.dev/setup | sudo -E bash -s "all"
```

Then leave the Linux machine:

```bash
# https://docs.docker.com/engine/install/linux-postinstall/#access-the-docker-group-on-demand
exit
```

Open it again:

```bash
orb -m machine-for-testing
```

Then deploy the network switches:

```bash
# https://containerlab.dev/cmd/deploy/
sudo containerlab deploy -t simulated-network-switches/simulated-network-switches.clab.yml
```

### Test a Network Switch

[Show a port](https://learn.srlinux.dev/tutorials/programmability/json-rpc/basics/#__tabbed_19_4):

```bash
docker exec switch-1 sr_cli info from running /interface ethernet-1/1
```

Show a VLAN:

```bash
docker exec switch-1 sr_cli info from running /network-instance vlan-10
```

[Show the devices plugged into a network switch](https://learn.srlinux.dev/cli/show-commands/network-instance/#mac-table):

```bash
docker exec switch-1 sr_cli show network-instance vlan-10 bridge-table mac-table all
```

### Delete the Testing Machine

Once done testing, leave the Linux machine and delete it:

```bash
exit
orb delete machine-for-testing
```
