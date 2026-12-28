# Slack App

This has most of everything that Slack needs to display the app. First, `slack-app-manifest.json` is the [app manifest](https://docs.slack.dev/reference/app-manifest/), which configures the app when setting it up. Then `slack-app-views/` has the views that are pushed to the app to display. And then lastly, `network-switches-available-in-slack.json` lists the closets, network switches, ports, and VLANs that the user of the app would have access to, so it must include only what actually exists in the network environment.

## Notes for Testing for Myself

This is more or less involved, so the testing instructions are just to get the whole app working. See the [root README](../README.md).
