# Slack to Mercurial

This connects Slack to Mercurial. It uses [Bolt for Python](https://docs.slack.dev/tools/bolt-python/). The general flow is that `slack.py` fills in the views, `mercurial.py` reads and commits the settings of the network switches, and `slack_to_mercurial.py` connects the two.

I chose to follow [Google's Python style guide](https://google.github.io/styleguide/pyguide.html), except I start the text of each docstring on its own line because I think it looks better.

## Starting Settings

When it starts, it commits the settings of every network switch and port that is new in `slack-app/network-switches-available-in-slack.json`. It also creates the Mercurial repository the first time.

## Threading Lock

Bolt can answer several users at the same time, so I used a [lock](https://realpython.com/python-thread-lock/) to make each commit wait for the one before it. Otherwise one user could undo a change that another made at the same time.

## Messages From the Bot

After a change is committed, the bot sends a message like:

```
Committed changeset a1b2c3d4e5f6
switch-1 ethernet-1/3: disable
Applied to the network switch
```

I made the changeset [a link](https://docs.slack.dev/messaging/formatting-message-text/#linking-urls) to the commit in [`hgweb`](https://www.mercurial-scm.org/help/topics/hgweb). The last line is the response of `mercurial-to-network-switches`.

## Viewing the Network Switches

The port status, VLANs, and port history show `Loading...` first. Slack needs [an answer within three seconds](https://docs.slack.dev/interactivity/handling-user-interaction), and a network switch could take longer than that.

## Notes for Testing for Myself

This is more or less involved, so just to get the whole app working. See the [root README](../README.md).
