#!/bin/sh
# Installs each package in a clean container of its distribution and checks that the program
# works there: files in place, the command runs and the demo server answers in the session's
# language. Usage: packaging/test_packages.sh [deb|rpm|suse|arch|wheel|uv ...]   (needs Docker or
# Podman, uv for the "uv" check, and the packages in dist/, see `make packages pyz dist`).
set -eu
cd "$(dirname "$0")/.."
ENGINE=${CONTAINER:-$(command -v podman >/dev/null 2>&1 && echo podman || echo docker)}
VERSION=$(sed -n 's/^__version__ = "\(.*\)"/\1/p' src/ngenuity_for_linux/__init__.py)

CHECK=$(cat <<'EOF'
set -e
ngenuity-for-linux --version
if [ "${SYSTEM_PACKAGE:-1}" = 1 ]; then
  for file in /usr/lib/udev/rules.d/70-ngenuity-for-linux.rules \
      /usr/share/applications/io.github.danielfreitasdev.NgenuityForLinux.desktop \
      /usr/share/icons/hicolor/scalable/apps/io.github.danielfreitasdev.NgenuityForLinux.svg \
      /usr/share/metainfo/io.github.danielfreitasdev.NgenuityForLinux.metainfo.xml; do
    test -f "$file" || { echo "missing $file"; exit 1; }
  done
fi
export HOME=/tmp/home LANG=pt_BR.UTF-8
ngenuity-for-linux --demo --no-browser --port 18765 > /tmp/server.log 2>&1 &
python3 - <<'PY'
import json, time, urllib.request
for _ in range(100):
    try:
        urllib.request.urlopen("http://127.0.0.1:18765/healthz")
        break
    except OSError:
        time.sleep(0.1)
token = open("/tmp/home/.config/ngenuity-for-linux/session-token").read().strip()
request = urllib.request.Request("http://127.0.0.1:18765/api/state", headers={"Authorization": "Bearer " + token})
state = json.load(urllib.request.urlopen(request))
assert state["settings"]["locale"] == "pt-BR", state["settings"]["locale"]
assert len(state["keys"]) > 100
assert b"NGENUITY for Linux" in urllib.request.urlopen("http://127.0.0.1:18765/").read()
print("demo server OK, version", state["app"]["version"], "language", state["settings"]["locale"])
PY
EOF
)

# Without pipelining, with timeouts and retries: some proxies stall pipelined apt downloads, and a
# mirror caught in the middle of a sync serves indexes that fail their checksum for a while.
APT_PREPARE="echo 'Acquire::http::Pipeline-Depth \"0\"; Acquire::http::Timeout \"60\"; Acquire::Retries \"3\";' \
  > /etc/apt/apt.conf.d/90test && for attempt in 1 2 3; do apt-get update -qq && break; sleep 10; done"

run() {  # run IMAGE SCRIPT [MORE ENGINE OPTIONS...]
  image=$1 script=$2
  shift 2
  echo "=== $image"
  # --init makes the container stop when `timeout` ends a stalled run (a shell as PID 1 ignores SIGTERM).
  timeout 1200 "$ENGINE" run --rm --init --network host -e http_proxy -e https_proxy -e no_proxy \
    -e HTTP_PROXY -e HTTPS_PROXY -e NO_PROXY \
    -v "$PWD/dist:/dist:ro,Z" "$@" "$image" sh -ec "$script"  # -e: stop at the first failing step
}

for kind in ${*:-deb rpm suse arch wheel uv}; do
  case $kind in
    deb)
      for image in docker.io/library/ubuntu:24.04 docker.io/library/debian:12; do
        run "$image" "$APT_PREPARE && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
          /dist/ngenuity-for-linux_${VERSION}-1_all.deb appstream desktop-file-utils >/dev/null && \
          appstreamcli validate --no-net --pedantic /usr/share/metainfo/*.metainfo.xml && \
          desktop-file-validate /usr/share/applications/*.desktop && $CHECK"
      done ;;
    rpm)
      run docker.io/library/fedora:latest "dnf install -y -q /dist/ngenuity-for-linux-${VERSION}-1.noarch.rpm >/dev/null && $CHECK" ;;
    suse)
      run docker.io/opensuse/tumbleweed:latest "zypper --non-interactive --quiet install --allow-unsigned-rpm \
        /dist/ngenuity-for-linux-${VERSION}-1.noarch.rpm >/dev/null && $CHECK" ;;
    uv)
      # A distribution whose Python is too old for the .deb (Ubuntu 22.04 has 3.10): uv brings its own
      # Python, as the README tells users of such systems; building the source archive checks it too.
      run docker.io/library/ubuntu:22.04 "$APT_PREPARE && \
        DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3-minimal >/dev/null && \
        uv tool install --quiet --python 3.12 /dist/ngenuity_for_linux-${VERSION}.tar.gz && \
        PATH=/root/.local/bin:\$PATH SYSTEM_PACKAGE=0 && export PATH SYSTEM_PACKAGE && $CHECK" \
        -v "$(command -v uv):/usr/local/bin/uv:ro"
      ;;
    arch)
      run docker.io/library/archlinux:latest "pacman -Sy --noconfirm --needed archlinux-keyring >/dev/null && \
        pacman -U --noconfirm /dist/ngenuity-for-linux-${VERSION}-1-any.pkg.tar.zst >/dev/null && $CHECK" ;;
    wheel)
      run docker.io/library/python:3.11-slim "pip install -q /dist/ngenuity_for_linux-${VERSION}-py3-none-any.whl && \
        SYSTEM_PACKAGE=0 && export SYSTEM_PACKAGE && $CHECK" ;;
    *) echo "unknown package kind: $kind"; exit 2 ;;
  esac
done
echo "all package checks passed"
