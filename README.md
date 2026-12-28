# Slack Network Switch Port Manager

This was an idea I had a while ago and I originally made it so the bot just used direct SSH. Scary! It was more of a proof-of-concept. This one still isn't perfect or meant for production use. The stack was just for my own learning, specifically Docker and I used Mercurial because it had the features I was looking for, like ease of setting up a local repository and having a web view of it all and hooks. I wanted to adopt IaC practices.

## How the App Works

First, [`slack-app/`](slack-app/README.md) holds the views and configuration of the Slack app. Then [`slack-to-mercurial/`](slack-to-mercurial/README.md) shows those views and commits each change to Mercurial. After each commit, the hook in [`mercurial/`](mercurial/README.md) tells [`mercurial-to-network-switches/`](mercurial-to-network-switches/README.md), which applies the change to the network switches. And then lastly, [`simulated-network-switches-and-devices/`](simulated-network-switches-and-devices/README.md) has four virtual network switches and devices to use it all with just cause I needed something to get this project working. The switches and devices could be swapped for some other image, but the app has been more or less built around SR Linux, so it would be toilsome.

## What the App Does

The goal of the app was to streamline basic network switch related IT tasks that usually come across day-to-day in a support role. In Slack just invoke the app via the slash command: `/network-switch-port-manager` and go from there.

Current capabilities:

- **Paint**
- **Enable**
- **Disable**
- **Label**
- **Bounce**
- **View port status**
- **View VLANs**
- **View port history**
- **Find a device**

## Set Up

I used a MacBook and [OrbStack](https://docs.orbstack.dev/) to create a Linux machine. So, all the instructions assume that same stack.

### Clone the Project and Make the Secrets Folder

First, clone the repository. Then inside the root of the repository, make the `secrets` folder. All the steps are ran from the root of the repository.

```bash
mkdir -p secrets
```

### Create the Slack App

```bash
pbcopy < slack-app/slack-app-manifest.json
open "https://api.slack.com/apps?new_app=1"
```

1. Choose **Paste a manifest**
2. Replace everything there with the copied manifest and select the workspace
3. Click **Next**, then **Create**

### Save the Secrets

First get the app token. Click **Basic Information**, then under **App-Level Tokens**, generate a token with the `connections:write` scope. Name it something like **Network Switch Port Manager**. Copy it, then run:

```bash
pbpaste > secrets/slack-app-token.txt
```

Then get the bot token. Click **Install App**, install the app to the workspace, and click **Allow**. Copy the **Bot User OAuth Token**, then run:

```bash
pbpaste > secrets/slack-bot-token.txt
```

Then get the member ID for a user who should be able to use the app. In Slack, open the profile, click the three dots, and click **Copy member ID**. Then run:

```bash
pbpaste > secrets/allowed-slack-user-ids.txt
```

Then save the network switch password. Every SR Linux container has the same [public default password](https://containerlab.dev/manual/kinds/srl/#credentials), so this is just for the simulated ones I used to get the app working:

```bash
echo 'NokiaSrl1!' > secrets/network-switch-password.txt
chmod 600 secrets/*.txt
```

### Create the Linux Machine

```bash
orb create ubuntu:noble slack-network-switch-port-manager
orb -m slack-network-switch-port-manager
```

Then, in the Linux machine, install Docker and containerlab using containerlab's [quick setup script](https://github.com/srl-labs/containerlab/blob/main/utils/quick-setup.sh):

```bash
curl -sL https://containerlab.dev/setup | sudo -E bash -s "all"
```

Then leave the Linux machine using `exit` and then open it again:

```bash
orb -m slack-network-switch-port-manager
```

### Start Everything

In the Linux machine, deploy the network switches and devices:

```bash
sudo containerlab deploy -t simulated-network-switches-and-devices/simulated-network-switches-and-devices.clab.yml
```

Then start the program:

```bash
docker compose up --build --detach
docker compose logs slack-to-mercurial
docker compose logs mercurial-to-network-switches
```

### Try the App

1. In Slack invoke the app via the slash command: `/network-switch-port-manager`
2. Choose any action and go from there
3. Open <http://localhost:8000> to see the commit in [`hgweb`](https://www.mercurial-scm.org/help/topics/hgweb)

The message from the bot also has a link to the commit.

## Formatting Code

I used a few tools to auto-format stuff. For Python I used [Black](https://black.readthedocs.io/en/stable/). For F# I used [Fantomas](https://fsprojects.github.io/fantomas/). For anything else like JSON and Markdown I used [Prettier](https://prettier.io).
