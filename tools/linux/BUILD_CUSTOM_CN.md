# Ubuntu 上编译自定义 Document Server

## 1. 目录与分支

`build_tools` 按固定的同级目录名查找源码。建议在 Ubuntu 的 ext4 文件系统中使用以下结构（不要放在 Windows 共享盘或 `/mnt/c` 下）：

```text
onlyoffice-build/
├── build_tools/
├── core/
├── sdkjs/
├── web-apps/
├── server/
├── dictionaries/
├── core-fonts/
├── document-formats/
├── document-server-integration/
├── document-templates/
└── onlyoffice.github.io/
```

如果配置了 `--sdkjs-addon` 或其他商业/自定义 addon，还要放入对应的同级仓库；未配置 addon 时，`sdkjs-forms` 不是社区版 server 构建的硬依赖。

普通 `core` 构建还会构建并部署公共 JS，因此需要 `core`、`sdkjs`、`web-apps`、`onlyoffice.github.io`、`dictionaries`、`core-fonts`。使用下面的 `--core-only=1` 时只需要 `build_tools` 和 `core`；完整 `server` 构建再需要 `server`、`document-server-integration`、`document-templates`、`document-formats`。

用于本次功能的 `build_tools`、`core`、`sdkjs` 和 `web-apps` 必须来自同一版本线；只有完整 server 构建才要求 `server` 也一致。编译前检查：

```bash
for repo in build_tools core sdkjs web-apps; do
  printf '%-12s ' "$repo"
  git -C "$repo" branch --show-current
done
```

完整 server 构建时，再对 `server` 执行同样检查。目标分支应为 `rel/v9.4.0.131/custom`。如果本地目录叫 `onlyoffice-core`，请将它改名为 `core`，或建立同级符号链接：

```bash
ln -s onlyoffice-core core
```

## 2. 推荐编译命令

如果 sdkjs 和 web-apps 已在其他机器编译，只在 Ubuntu 编译 Core/x2t，使用转换器专用模式：

```bash
cd build_tools/tools/linux
export OO_USE_SYSTEM_PYTHON=1
export OO_NPM_REGISTRY=https://registry.npmmirror.com
export NPM_CONFIG_REGISTRY="$OO_NPM_REGISTRY"
python3 ./automate.py core \
  --core-only=1 \
  --branch=rel/v9.4.0.131/custom \
  --platform=linux_64 \
  --update=0 \
  --config=no_tests
```

Ubuntu 24.04 可以直接使用系统 Python，因此上面的命令不会下载 build-tools 自带的 Python 压缩包。`core-only` 会在链接 Core 后立即结束，不执行前端、Node server、字典、字体和部署树构建，也不会安装仅前端/server 需要的 Node、npm、Java 和 `pkg`。`no_tests` 会同时跳过 Core 测试项目及 googletest 下载。

如果虚拟机的 `python3 --version` 低于 3.6（例如 Ubuntu 16.04 默认的 Python 3.5），不要设置 `OO_USE_SYSTEM_PYTHON=1`，让脚本先下载并切换到 build-tools 自带 Python。更推荐直接使用 Ubuntu 24.04。

这种模式的顶层源码只需要同级的 `build_tools/` 和 `core/`。Qt 5.9.9、Ubuntu sysroot，以及 Core 使用的 Boost、ICU、OpenSSL、V8、Harfbuzz、HEIF 等第三方依赖仍由脚本自动下载和编译。如果 `core/` 本身也不存在，可以把 `--update=0` 改成 `--update=1`，此模式只会拉取 `core`；前提是 build-tools 所使用的 Git 服务上确实存在目标分支。目标 custom 分支不存在时脚本会停止，不会回退到 master。官方仓库没有你的 custom 分支时，仍应复制本地 custom Core。已经存在的自定义 Core 必须保持 `--update=0`，否则会被强制切换/更新。

只有需要生成完整 `documentserver/` 发布树时才改用：

```bash
python3 ./automate.py server \
  --branch=rel/v9.4.0.131/custom \
  --platform=linux_64 \
  --update=0 \
  --config=no_tests
```

本自定义分支的 `automate.py` 默认使用 `--update=0`，不会执行 `git checkout -f` 覆盖本地修改。只有明确需要从远端刷新全部仓库时才传 `--update=1`。

在下载系统依赖之前，脚本会检查必需的同级仓库和相关源码分支（完整 server 构建才检查 `server`）；缺目录或分支不一致会立即退出。只有明确使用 detached/pinned commit 时，才设置 `OO_SKIP_BRANCH_CHECK=1` 跳过分支名校验。

首次成功后，增量重编译可以增加 `--clean=0`。涉及公共头文件或二进制序列化协议变更时，至少执行一次干净的 Core 编译。

主要产物：

```text
core/build/bin/linux_64/x2t
build_tools/out/js/onlyoffice/builder/sdkjs/
build_tools/out/js/onlyoffice/builder/web-apps/
build_tools/out/linux_64/onlyoffice/core/                 # core 构建
build_tools/out/linux_64/onlyoffice/documentserver/       # server 构建
```

部署时应同时替换同一次编译产生的 `x2t`、`sdkjs` 和 `web-apps`，不要将支持分散对齐的新 sdkjs 与旧 x2t 混用。

## 3. 国内网络与离线缓存

优先使用本地源码并保持 `--update=0`，这样主仓库不会访问 GitHub。npm 可在编译前设置可用的国内 registry：

```bash
npm config set registry https://registry.npmmirror.com
npm config get registry
```

同时导出 `OO_NPM_REGISTRY`，可以让 `deps.py` 在通过 `sudo` 安装 `grunt-cli` 和 `@yao-pkg/pkg` 时也使用同一 registry。`pkg` 打包 Node 服务时还需要 Node 20 运行时；若虚拟机不能访问它的上游下载地址，请提前在联网机器运行一次相同构建，并复制 `PKG_CACHE_PATH`（未设置时通常位于用户主目录的 `.pkg-cache`）。

`build_tools_data` 中的 Qt 5.9.9 和 Ubuntu 16 sysroot 默认来自 GitHub。可以把该仓库的 `python/`、`qt/`、`sysroot/` 目录同步到内网 HTTP 服务，并设置：

```bash
export OO_BUILD_TOOLS_DATA_URL=http://your-lan-mirror/build_tools_data
```

系统 CMake 低于 3.21 时才会下载 CMake 3.30（Core 的 HEIF 依赖要求至少 3.21）；可通过内网文件地址覆盖：

```bash
export OO_CMAKE_URL=http://your-lan-mirror/cmake-3.30.0-linux-x86_64.tar.gz
```

部署阶段优先复用同级 `onlyoffice.github.io/sdkjs-plugins/v1/` 中的旧版插件兼容文件，不再重复联网下载。没有该目录时，可把三个文件放到内网 HTTP 目录并设置：

```bash
export OO_SDKJS_PLUGINS_V1_URL=http://your-lan-mirror/sdkjs-plugins/v1
```

完整的首次 Core 编译仍会拉取 Boost、ICU、OpenSSL、V8、Harfbuzz、HEIF 等第三方源码。最稳定的无代理方案是在一台网络可用的 Linux 机器完成一次依赖准备，然后连同 `core/Common/3dParty`、`build_tools/tools/linux/qt_build`、`build_tools/tools/linux/sysroot` 和各项目的 npm cache 一并复制到虚拟机。V8 使用 `chromium.googlesource.com`，仅修改 npm 或 apt 源无法解决它的下载问题。

Ubuntu apt 镜像应在运行 `automate.py` 前配置。Ubuntu 24.04 起使用 DEB822 格式的 `/etc/apt/sources.list.d/ubuntu.sources`，不要照搬旧版 `/etc/apt/sources.list`；可参考 [TUNA 的 Ubuntu 镜像说明](https://mirrors.tuna.tsinghua.edu.cn/help/ubuntu/)，并保留官方安全更新源。脚本会执行 `apt-get update`，但不会修改系统 apt 源，也不会内置公共代理地址。

## 4. 虚拟机建议

- Ubuntu 24.04 amd64；CPU 至少 4 核，内存至少 8 GB，建议 16 GB，并配置 4–8 GB swap。
- 预留至少 100 GB，完整首次编译和依赖缓存建议 150 GB。
- 源码放在虚拟机的 ext4 磁盘中；Windows 共享目录会显著拖慢 npm、Git 和 C++ 小文件编译，并可能破坏符号链接或大小写行为。
- 虚拟机时间必须正确，否则 TLS 下载和 npm 安装可能失败。
