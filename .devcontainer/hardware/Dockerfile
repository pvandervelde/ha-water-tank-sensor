# Hardware toolchain for the tank sensor boards: KiCad CLI + pcbnew Python,
# the KiCad symbol/footprint/3D libraries, and Freerouting.
#
# Used by .devcontainer/hardware/devcontainer.json and tools/pcb/kicad-container.sh.

# Official KiCad image (Debian 13). "-full" includes the 3D models needed for renders.
FROM docker.io/kicad/kicad:10.0.8-full@sha256:59ed20325831221e480f11cd3a198be4aa58ac98bc3db6060d9383134cfe25fa

USER root

# OpenSCAD builds the enclosure plate (xvfb/xauth let it render previews headless).
# Freerouting 2.6 is built for Java 25. git/git-lfs/make are for working in the devcontainer.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        openjdk-25-jre-headless \
        ca-certificates curl git git-lfs make \
        openscad xvfb xauth \
    && rm -rf /var/lib/apt/lists/*

# The release only publishes checksums for the CLI archives, not for the jar, so the
# hash below was recorded when the jar was first downloaded (2026-12-10).
ARG FREEROUTING_VERSION=2.6.0
ARG FREEROUTING_SHA256=a2929fe37767a71d119f52ac99a1615a9aa2b0538742fa514ddafd72a7785729
RUN mkdir -p /opt/freerouting \
    && curl -fsSL -o /opt/freerouting/freerouting.jar \
        "https://github.com/freerouting/freerouting/releases/download/v${FREEROUTING_VERSION}/freerouting-${FREEROUTING_VERSION}.jar" \
    && echo "${FREEROUTING_SHA256}  /opt/freerouting/freerouting.jar" | sha256sum -c - \
    && printf '#!/bin/sh\n# Headless, no usage analytics (Freerouting 2.x sends them by default)\nexec java -Djava.awt.headless=true -jar /opt/freerouting/freerouting.jar --gui.enabled=false --usage_and_diagnostic_data.disable_analytics=true "$@"\n' \
        > /usr/local/bin/freerouting \
    && chmod 755 /usr/local/bin/freerouting

USER kicad
WORKDIR /work
