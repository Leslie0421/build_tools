#!/bin/bash

if command -v cmake >/dev/null 2>&1; then
  current_version=$(cmake --version | awk 'NR == 1 {print $3}')
  if dpkg --compare-versions "$current_version" ge "3.21"; then
    echo "Use system CMake ${current_version}"
    exit 0
  fi
fi

CMAKE_URL="${OO_CMAKE_URL:-https://github.com/Kitware/CMake/releases/download/v3.30.0/cmake-3.30.0-linux-x86_64.tar.gz}"
wget -O cmake-3.30.0-linux-x86_64.tar.gz "$CMAKE_URL"
tar -xzf cmake-3.30.0-linux-x86_64.tar.gz -C /opt
ln -sf /opt/cmake-3.30.0-linux-x86_64/bin/cmake /usr/local/bin/cmake
ln -sf /opt/cmake-3.30.0-linux-x86_64/bin/ctest /usr/local/bin/ctest
rm cmake-3.30.0-linux-x86_64.tar.gz
