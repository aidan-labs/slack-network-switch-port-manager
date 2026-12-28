# Mercurial

Here is just the set up for [Mercurial](https://www.mercurial-scm.org) which includes using `hg serve` to use [`hgweb`](https://www.mercurial-scm.org/help/topics/hgweb). The repository itself is in the `mercurial-repository` Docker volume. It has one JSON file for each network switch, with the settings of its ports.

## Hook

The `hgrc` file is the [settings file for Mercurial](https://www.mercurial-scm.org/doc/hgrc.5.html) and I made a [hook](https://www.mercurial-scm.org/doc/hgrc.5.html#hooks) so that after each commit, it tells `mercurial-to-network-switches` about the commit and prints the response. It is adapted from [this example](https://book.mercurial-scm.org/read/hook.html#a-short-tutorial-on-using-hooks).

## Commit Messages

I chose to make a _rule_ to follow the way [Mercurial writes its own commit messages](https://wiki.mercurial-scm.org/ContributingChanges), which is `topic: description`, in lowercase and without a period at the end. A future goal is to make this a hook too, so a bad commit can be denied. Also anything in quotes in the commit message can be left as is. Mercurial also seems to [allow capital letters in a quoted value](https://repo.mercurial-scm.org/hg/rev/811f772b44aa).

The user of each commit is the Slack name and member ID of who made the change.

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

Then leave the Linux machine using `exit` and then open it again:

```bash
orb -m slack-network-switch-port-manager
```

### Make a Commit

Create the repository, start `hgweb`, and make a commit:

```bash
docker compose run --build --rm hgweb hg init
docker compose up --detach hgweb

# https://stackoverflow.com/a/71428853
docker compose exec hgweb hg commit --config ui.allowemptycommit=1 --user test --message "hello world"
```

Set up the whole app test the hook with the network switches. See the [root README](../README.md).

### Delete the Testing Machine

Once done testing, leave the Linux machine and delete it:

```bash
exit
orb delete machine-for-testing
```
