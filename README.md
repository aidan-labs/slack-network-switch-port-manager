# Slack Network Switch Manager

This was an idea I had a while ago and I originally made it so the bot just used direct SSH. Scary! It was more of a proof-of-concept. This one still isn't perfect, but I made it using infrastructure-as-code practices, making the network switches version controlled. I also used Docker, just for ease of setting up and also for my own practice. I used Mercurial because it had the features I was looking for, like ease of setting up a local repository and having a web view of it all and hooks.

## How It Works

First, [`slack-app/`](slack-app/README.md) has the views and configuration of the Slack app. Then [`slack-to-mercurial/`](slack-to-mercurial/README.md) shows those views and commits each change to Mercurial. After each commit, the hook in [`mercurial/`](mercurial/README.md) tells [`mercurial-to-network-switches/`](mercurial-to-network-switches/README.md), which applies the change to the network switches. And then lastly, [`simulated-network-switches/`](simulated-network-switches/README.md) has four virtual network switches to use it all with.

## What It Can Do Right Now

Just `/network-switch-manager` needs to be invoked in Slack to use it.

So far here is what can be done:

For a port:

- **Paint**
- **Enable**
- **Disable**
- **Label**
- **Bounce**

View things:

- **View port status**
- **View VLANs**
- **View port history**
- **Find a device**

## Set Up

I made this on my MacBook with [OrbStack](https://docs.orbstack.dev/).

### Clone the Project and Make the Secrets Folder

```bash
git clone https://github.com/aidan-labs/slack-network-switch-manager
cd slack-network-switch-manager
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

First get the app token. Click **Basic Information**, then under **App-Level Tokens**, generate a token with the `connections:write` scope. Name it something like **Network Switch Manager**. Copy it, then run:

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

Then save the network switch password. Every SR Linux container has the same [public default password](https://containerlab.dev/manual/kinds/srl/#credentials), so this is just for the simulated ones:

```bash
echo 'NokiaSrl1!' > secrets/network-switch-password.txt
chmod 600 secrets/*.txt
```

### Create the Linux Machine

```bash
orb create ubuntu:noble slack-network-switch-manager
orb -m slack-network-switch-manager
```

Then, in the Linux machine, install Docker and containerlab using containerlab's [quick setup script](https://github.com/srl-labs/containerlab/blob/main/utils/quick-setup.sh):

```bash
curl -sL https://containerlab.dev/setup | sudo -E bash -s "all"
```

Then leave the Linux machine:

```bash
exit
```

Open it again:

```bash
orb -m slack-network-switch-manager
```

### Start Everything

In the Linux machine, deploy the network switches:

```bash
sudo containerlab deploy -t simulated-network-switches/simulated-network-switches.clab.yml
```

Then start the programs:

```bash
docker compose up --build --detach
docker compose logs slack-to-mercurial
docker compose logs mercurial-to-network-switches
```

### Try

1. In Slack, type `/network-switch-manager`
2. Choose **Paint**, a closet, a network switch, a port, and a new VLAN
3. Click **Next**, then **Confirm**
4. Open <http://localhost:8000> to see the commit in [`hgweb`](https://www.mercurial-scm.org/help/topics/hgweb)

The message from the bot also has a link to the commit.
