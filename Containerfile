# NGENUITY for Linux in a container (Docker or Podman).
# The keyboard must be passed in with --device; see "Docker / Podman" in the README.
FROM python:3.13-slim AS build
WORKDIR /src
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip wheel --no-deps --no-cache-dir --wheel-dir /dist .

FROM python:3.13-slim
LABEL org.opencontainers.image.title="NGENUITY for Linux" \
      org.opencontainers.image.description="Unofficial NGENUITY alternative for the HyperX Alloy Origins keyboard: lighting effects, key remapping and macros." \
      org.opencontainers.image.source="https://github.com/DanielFreitasDev/ngenuity-for-linux" \
      org.opencontainers.image.url="https://danielfreitasdev.github.io/ngenuity-for-linux/" \
      org.opencontainers.image.licenses="GPL-3.0-or-later"
COPY --from=build /dist/*.whl /tmp/
RUN pip install --no-cache-dir /tmp/*.whl && rm /tmp/*.whl
# Settings and imported assets live in volumes; the interface listens on every interface of the
# container, so publish it only on the host's loopback: -p 127.0.0.1:8765:8765.
ENV XDG_CONFIG_HOME=/config XDG_DATA_HOME=/data PYTHONUNBUFFERED=1
VOLUME ["/config", "/data"]
EXPOSE 8765
ENTRYPOINT ["ngenuity-for-linux", "--host", "0.0.0.0", "--no-browser"]
