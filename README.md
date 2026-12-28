# Slack Network Switch Manager

## Set Up

I made this on my MacBook with [OrbStack](https://docs.orbstack.dev/). I also set up my own Slack workspace just for this.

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

Then save the network switch password. Every SR Linux container has the same [public default password](https://containerlab.dev/manual/kinds/srl/#credentials). Change it! This is just here so something is here:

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

### Try It

1. In Slack, type `/network-switch-manager`
2. Choose a closet, a network switch, and an action, and fill in the rest
3. Click **Next**, then **Confirm**
4. Open <http://localhost:8000> to see the commit in [`hgweb`](https://www.mercurial-scm.org/help/topics/hgweb)

The message from the bot also has a link to the commit.
