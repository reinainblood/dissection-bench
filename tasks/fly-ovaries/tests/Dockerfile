FROM python:3.12.11-slim-bookworm
RUN pip install --no-cache-dir numpy==2.2.6 scipy==1.16.2 pillow==11.3.0 opencv-python-headless==4.12.0.88 scikit-image==0.25.2 && useradd -m solver
COPY . /tests/
RUN A=$(uname -m); case "$A" in x86_64) cp /tests/engine/rigcore-amd64 /tests/rigcore;; *) cp /tests/engine/rigcore-arm64 /tests/rigcore;; esac; chmod 755 /tests/rigcore; rm -r /tests/engine; chmod 700 /tests; mkdir -p /usr/local/lib/python3.12/site-packages/rig && cp /tests/rig/client.py /usr/local/lib/python3.12/site-packages/rig/client.py && cp /tests/rig/__init__.py /usr/local/lib/python3.12/site-packages/rig/
ENV OMP_NUM_THREADS=1
WORKDIR /tests
