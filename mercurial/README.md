# Mercurial

Here is just the set up for [Mercurial](https://www.mercurial-scm.org) which includes using `hg serve` to use [`hgweb`](https://www.mercurial-scm.org/help/topics/hgweb). The repository itself is in the `mercurial-repository` Docker volume.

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

Then open <http://localhost:8000> and check the commit is there to verify all is working.

### Delete the Testing Machine

Once done testing, leave the Linux machine and delete it:

```bash
exit
orb delete machine-for-testing
```
