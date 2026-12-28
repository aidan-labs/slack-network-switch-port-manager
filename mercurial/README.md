# Mercurial

Here is just the set up for [Mercurial](https://www.mercurial-scm.org) which includes using `hg serve` to use [`hgweb`](https://www.mercurial-scm.org/help/topics/hgweb). The repository itself is in the `mercurial-repository` Docker volume.

## Hook

The `hgrc` file is the settings file for [Mercurial](https://www.mercurial-scm.org/doc/hgrc.5.html). I made a [hook](https://www.mercurial-scm.org/doc/hgrc.5.html#hooks) so that after each commit, it tells `mercurial-to-network-switches` about the commit and prints the response. It is adapted from [this example](https://book.mercurial-scm.org/read/hook.html#a-short-tutorial-on-using-hooks).

## Commit Messages

I chose to make a _rule_ to follow the way [Mercurial writes its own commit messages](https://wiki.mercurial-scm.org/ContributingChanges), which is `topic: description`, in lowercase and without a period at the end. A future goal is to make this a hood too, so a bad commit can be denied. Also anything in quotes in the commit message can be left as is. Mercurial also seems to [allow capital letters in a quoted value](https://repo.mercurial-scm.org/hg/rev/811f772b44aa).

## Notes for Testing for Myself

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

### Make a Commit

Create the repository, start `hgweb`, and make a commit:

```bash
# https://docs.docker.com/reference/cli/docker/compose/run/
docker compose run --build --rm hgweb hg init
docker compose up --detach hgweb

# https://stackoverflow.com/a/71428853
docker compose exec hgweb hg commit --config ui.allowemptycommit=1 --user test --message "hello world"
```

Then open <http://localhost:8000> and check the commit.

### Test the Hook

This needs the files in `secrets/` from [Set Up](../README.md#set-up).

Save the [public default password](https://containerlab.dev/manual/kinds/srl/#credentials) of SR Linux:

```bash
mkdir -p secrets
echo 'NokiaSrl1!' > secrets/network-switch-password.txt
```

Deploy the network switches and start everything:

```bash
sudo containerlab deploy -t simulated-network-switches/simulated-network-switches.clab.yml
docker compose up --build --detach
```

Turn off every port of `switch-1` and commit the change:

```bash
docker compose exec hgweb sed -i 's/true/false/' switch-1.json
docker compose exec hgweb hg commit --user test --message "switch-1: disable every port"
```

Should say `Applied to the network switch`. The port should have `admin-state disable`:

```bash
docker exec switch-1 sr_cli info from running /interface ethernet-1/3
```

### Delete the Testing Machine

Once done testing, leave the Linux machine and delete it:

```bash
exit
orb delete machine-for-testing
```
