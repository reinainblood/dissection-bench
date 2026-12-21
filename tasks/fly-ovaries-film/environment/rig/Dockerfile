# The sidecar: tissue engine, bench, network face, specimen. The agent's container never sees this filesystem.
FROM python:3.12.11-slim-bookworm
RUN pip install --no-cache-dir numpy==2.2.6 scipy==1.16.2 pillow==11.3.0
ARG TARGETARCH
COPY engine/ /opt/rig/engine/
COPY rig/ /opt/rig/rig/
COPY specimen/ /opt/rig/specimen/
RUN A=$(uname -m); case "$A" in x86_64) cp /opt/rig/engine/rigcore-amd64 /opt/rig/rigcore;; *) cp /opt/rig/engine/rigcore-arm64 /opt/rig/rigcore;; esac; chmod 755 /opt/rig/rigcore; rm -r /opt/rig/engine
ENV RIGCORE=/opt/rig/rigcore PYTHONPATH=/opt/rig PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1 RIG_LOG=/rig/log
WORKDIR /opt/rig
CMD ["python","-m","rig.server","/opt/rig/specimen"]
