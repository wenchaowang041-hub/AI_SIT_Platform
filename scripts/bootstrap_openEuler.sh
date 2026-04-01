#!/usr/bin/env sh
set -eu

ARCH=$(uname -m)
if [ "$ARCH" != "aarch64" ] && [ "$ARCH" != "arm64" ]; then
  echo "Warning: current architecture is $ARCH. The target environment is ARM64/openEuler."
fi

if command -v dnf >/dev/null 2>&1; then
  PKG_MGR="dnf"
elif command -v yum >/dev/null 2>&1; then
  PKG_MGR="yum"
else
  echo "dnf/yum not found. Please install dependencies manually."
  exit 1
fi

sudo "$PKG_MGR" makecache
sudo "$PKG_MGR" install -y \
  python3 \
  python3-pip \
  python3-devel \
  gcc \
  make \
  postgresql \
  postgresql-server \
  redis \
  fio \
  ipmitool

echo "Bootstrap completed. Review PostgreSQL and Redis service configuration before starting the app."
