# Mercurial to Network Switches

This applies the settings in Mercurial to the network switches. `Mercurial.fs` reads from Mercurial, `NetworkSwitches.fs` sends requests to the network switches, and `MercurialToNetworkSwitches.fs` conntects the two.

When it starts, it applies the newest settings of every network switch.

After that it waits for requests. A request to `/apply-commit` applies just the network switches that one commit changed.

## Pushing Changes to the Network Switches

Changes are pushed with [the `set` method of SR Linux's JSON-RPC interface](https://learn.srlinux.dev/tutorials/programmability/json-rpc/basics/#set).

I also used [`replace`](https://learn.srlinux.dev/tutorials/programmability/json-rpc/basics/#replace) instead of `update`.

If SR Linux refuses the change, the response says `Not applied to the network switch`, with [the error from SR Linux](https://learn.srlinux.dev/tutorials/programmability/json-rpc/basics/#error-handling) as it is.

## Reading From the Network Switches

I read the state of the ports and VLANs with [the `get` method of SR Linux's JSON-RPC interface](https://learn.srlinux.dev/tutorials/programmability/json-rpc/basics/#get).

## Port History

The port history is the 20 newest commits about a port, from [`hg log`](https://www.mercurial-scm.org/help/commands/log).

The date is written like [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339#section-5.6). I left out the seconds, and used a space instead of the `T` because it is easier to read in my opinion.

## Notes for Testing for Myself

This needs the files in `secrets/` from [Set Up](../README.md#set-up).

### Create the Testing Machine

All ran from the root folder of the project.

First create a Linux machine and open a shell in it:

```bash
orb create ubuntu:noble machine-for-testing
orb -m machine-for-testing
```

Then install Docker and containerlab using containerlab's [quick setup script](https://github.com/srl-labs/containerlab/blob/main/utils/quick-setup.sh):

```bash
curl -sL https://containerlab.dev/setup | sudo -E bash -s "all"
```

Then leave the Linux machine:

```bash
exit
```

Open it again:

```bash
orb -m machine-for-testing
```

Then deploy the network switches:

```bash
sudo containerlab deploy -t simulated-network-switches/simulated-network-switches.clab.yml
```

### Test the Settings

Save the [public default password](https://containerlab.dev/manual/kinds/srl/#credentials) of SR Linux:

```bash
mkdir -p secrets
echo 'NokiaSrl1!' > secrets/network-switch-password.txt
```

Commit the starting settings and start `hgweb`:

```bash
docker compose up --build --detach slack-to-mercurial hgweb
```

For testing turn off every port of `switch-1` and commit the change:

```bash
docker compose exec hgweb sed -i 's/true/false/' switch-1.json
docker compose exec hgweb hg commit --user test --message "switch-1: disable every port"
```

Start the program:

```bash
docker compose up --build --detach mercurial-to-network-switches
docker compose logs mercurial-to-network-switches
```

Should have `admin-state disable`:

```bash
docker exec switch-1 sr_cli info from running /interface ethernet-1/3
```

### Test a Request

Turn the ports back on, and commit it:

```bash
docker compose exec hgweb sed -i 's/false/true/' switch-1.json
docker compose exec hgweb hg commit --user test --message "switch-1: enable every port"
```

Ask the program to apply the newest commit:

```bash
docker compose exec mercurial-to-network-switches curl --silent "http://localhost:8080/apply-commit?commit=tip"
```

Should have `admin-state enable`:

```bash
docker exec switch-1 sr_cli info from running /interface ethernet-1/3
```

### Test the Port Status

```bash
docker compose exec mercurial-to-network-switches curl --silent "http://localhost:8080/port-status?network-switch=switch-1&port=ethernet-1/3"
```

### Delete the Testing Machine

Once done testing, leave the Linux machine and delete it:

```bash
exit
orb delete machine-for-testing
```
