# This was all adapted from the example Microsoft has for a console app
# https://learn.microsoft.com/en-us/dotnet/core/docker/build-container

# Builds the program
# https://github.com/dotnet/core/blob/main/release-notes/10.0/10.0.16/10.0.16.md
FROM mcr.microsoft.com/dotnet/sdk:10.0.405-noble AS build
# The folder inside the image that the next commands run in
WORKDIR /mercurial-to-network-switches
COPY mercurial-to-network-switches/ ./
RUN dotnet restore
RUN dotnet publish -o out

# The image that runs
# I chose to use the runtime that matches the SDK I used
# https://github.com/dotnet/core/blob/main/release-notes/10.0/10.0.16/10.0.16.md
FROM mcr.microsoft.com/dotnet/runtime:10.0.16-noble

# https://docs.docker.com/build/building/best-practices/#apt-get
RUN apt-get update && apt-get install -y --no-install-recommends python3-pip

# I used pip because the version of Mercurial from Ubuntu is older
# https://www.mercurial-scm.org/install
# https://pip.pypa.io/en/stable/cli/pip_install/#cmdoption-break-system-packages
RUN pip install --break-system-packages --no-cache-dir mercurial==7.2.6

# Sends requests to mercurial-to-network-switches
RUN apt-get update && apt-get install -y --no-install-recommends curl

COPY slack-to-mercurial/requirements.txt ./
RUN pip install --break-system-packages --no-cache-dir -r requirements.txt

# https://www.mercurial-scm.org/doc/hg.1.html#environment-variables
ENV HGENCODING=UTF-8
# https://www.mercurial-scm.org/doc/hgrc.5.html#files
COPY mercurial/hgrc /etc/mercurial/hgrc

# This is the folder that the programs run in
WORKDIR /slack-network-switch-port-manager
COPY --from=build /mercurial-to-network-switches/out ./mercurial-to-network-switches/
COPY slack-to-mercurial/ ./slack-to-mercurial/
COPY slack-app/ ./slack-app/
