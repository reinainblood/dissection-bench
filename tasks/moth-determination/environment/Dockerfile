FROM python:3.12.11-bookworm
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends ffmpeg tmux jq curl ca-certificates git ripgrep >/dev/null && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir numpy==2.2.6 scipy==1.16.2 pillow==11.3.0 opencv-python-headless==4.12.0.88 scikit-image==0.25.2
COPY rigclient/ /usr/local/lib/python3.12/site-packages/rig/
COPY workspace/ /app/
ENV RIG_URL=http://rig:8900
WORKDIR /app
