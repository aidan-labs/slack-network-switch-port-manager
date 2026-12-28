# Slack to Mercurial

This connects Slack to Mercurial. It uses [Bolt for Python](https://docs.slack.dev/tools/bolt-python/). First `slack.py` fills in the views, `mercurial.py` reads and commits the settings of the network switches, and `slack_to_mercurial.py` connects the two.

I chose to followw [Google's Python style guide](https://google.github.io/styleguide/pyguide.html), except I start the text of each docstring on its own line because I think it looks better.

## Starting Settings

When it starts, it commits the settings of every network switch and port that is new in `slack-app/network-switches-available-in-slack.json`. The first time, it also creates the Mercurial repository.

## Notes for Testing for Myself

This is more or less involved, so the testing instructions are just to get the whole app working. See the [root README](../README.md).
