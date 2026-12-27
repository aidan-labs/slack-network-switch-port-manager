# Slack to Mercurial

This connects Slack to Mercurial. First `mercurial.py` reads and commits the settings of the network switches, and `slack_to_mercurial.py` connects the two.

I chose to followw [Google's Python style guide](https://google.github.io/styleguide/pyguide.html), except I start the text of each docstring on its own line because I think it looks better.

## Starting Settings

When it starts, it commits the settings of every network switch and port that is new in `slack-app/network-switches-available-in-slack.json`. The first time, it also creates the Mercurial repository.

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

### Start Everything

```bash
docker compose up --build --detach
```

Go to <http://localhost:8000> to see the `network-switches: update available network switches` commit which should add a file for each of the four network switches.

### Delete the Testing Machine

Once done testing, leave the Linux machine and delete it:

```bash
exit
orb delete machine-for-testing
```
