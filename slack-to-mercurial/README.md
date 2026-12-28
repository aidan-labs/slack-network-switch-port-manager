# Slack to Mercurial

This connects Slack to Mercurial. It uses [Bolt for Python](https://docs.slack.dev/tools/bolt-python/). First `slack.py` fills in the views, `mercurial.py` reads and commits the settings of the network switches, and `slack_to_mercurial.py` connects the two.

I chose to followw [Google's Python style guide](https://google.github.io/styleguide/pyguide.html), except I start the text of each docstring on its own line because I think it looks better.

## Starting Settings

When it starts, it commits the settings of every network switch and port that is new in `slack-app/network-switches-available-in-slack.json`. The first time, it also creates the Mercurial repository.

## Messages From the Bot

After a change is committed, the bot sends a message like:

```
Committed changeset a1b2c3d4e5f6
switch-1 ethernet-1/3: disable
Applied to the network switch
```

I made the changeset [a link](https://docs.slack.dev/messaging/formatting-message-text/#linking-urls) to the commit in [`hgweb`](https://www.mercurial-scm.org/help/topics/hgweb). The last line is the response of `mercurial-to-network-switches`.

## Notes for Testing for Myself

This is more or less involved, so the testing instructions are just to get the whole app working. See the [root README](../README.md).
