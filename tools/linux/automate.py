#!/usr/bin/env python

import sys
import os

if "1" == os.environ.get("OO_USE_SYSTEM_PYTHON", "0") and sys.version_info < (3, 6):
  print("OO_USE_SYSTEM_PYTHON=1 requires Python 3.6 or newer (Ubuntu 24.04 is recommended).")
  print("Install a newer Python, or unset OO_USE_SYSTEM_PYTHON to use the bundled build-tools Python.")
  sys.exit(2)

sys.path.append('../../scripts')
import base
import subprocess
import deps
import qt_binary_build

array_args = sys.argv[1:]
array_modules = []
params = []

config = {}
for arg in array_args:
  if (0 == arg.find("--")):
    indexEq = arg.find("=")
    if (-1 != indexEq):
      option_name = arg[2:indexEq]
      config[option_name] = arg[indexEq + 1:]
      if option_name not in ["core-only"]:
        params.append(arg[:indexEq])
        params.append(arg[indexEq + 1:])
  else:
    array_modules.append(arg)

def get_branch_name(directory):
  cur_dir = os.getcwd()
  os.chdir(directory)
  # detect build_tools branch
  #command = "git branch --show-current"
  command = "git symbolic-ref --short -q HEAD"
  current_branch = base.run_command(command)['stdout']
  os.chdir(cur_dir)
  return current_branch

def get_download_targets():
  platforms = config.get("platform", "native").split()
  if "all" in platforms or "linux" in platforms:
    return ["all"]

  targets = []
  if "native" in platforms:
    targets.append("arm64" if base.is_os_arm() else "amd64")
  if any(platform.startswith("linux") and "arm" not in platform for platform in platforms):
    targets.append("amd64")
  if "linux_arm64" in platforms:
    targets.append("arm64")

  # Preserve order while avoiding duplicate downloads.
  return list(dict.fromkeys(targets or ["amd64"]))

def validate_local_repositories(modules):
  if "1" == config.get("update", "0"):
    return

  core_only = "1" == os.environ.get("OO_BUILD_CORE_ONLY", "0")
  required = ["core"] if core_only else ["core", "sdkjs", "onlyoffice.github.io", "web-apps", "dictionaries", "core-fonts"]
  if not core_only:
    if "builder" in modules:
      required.append("document-templates")
    if "desktop" in modules:
      required.extend(["desktop-sdk", "desktop-apps", "document-templates"])
    if "server" in modules:
      required.extend(["server", "document-server-integration", "document-templates", "document-formats"])
  required = list(dict.fromkeys(required))

  source_root = os.path.abspath(os.path.join(os.getcwd(), "../../.."))
  missing = [repo for repo in required if not base.is_dir(os.path.join(source_root, repo))]
  if missing:
    print("Missing local repositories for --update=0: " + ", ".join(missing))
    print("Place them next to build_tools before starting the dependency downloads.")
    sys.exit(2)

  expected_branch = config.get("branch", get_branch_name("../.."))
  branch_repositories = ["core"] if core_only else ["core", "sdkjs", "web-apps"]
  if not core_only and "server" in modules:
    branch_repositories.append("server")
  mismatches = []
  for repo in branch_repositories:
    actual_branch = get_branch_name(os.path.join(source_root, repo))
    if actual_branch != expected_branch:
      mismatches.append(repo + "=" + (actual_branch or "DETACHED"))
  if mismatches and "1" != os.environ.get("OO_SKIP_BRANCH_CHECK", "0"):
    print("Repository branch mismatch; expected " + expected_branch + ": " + ", ".join(mismatches))
    print("Set OO_SKIP_BRANCH_CHECK=1 only when the checked-out commits are intentionally detached/pinned.")
    sys.exit(2)

modules = " ".join(array_modules)
if "" == modules:
  modules = "desktop builder server"

if "1" == config.get("core-only", "0"):
  modules = "core"
  os.environ["OO_BUILD_CORE_ONLY"] = "1"

validate_local_repositories(modules.split())

python_executable = sys.executable
if "1" != os.environ.get("OO_USE_SYSTEM_PYTHON", "0"):
  if not base.is_dir("./python3"):
    base.cmd("./python.sh")
  python_executable = "./python3/bin/python3"

packages_marker = "./packages_core_complete" if "1" == os.environ.get("OO_BUILD_CORE_ONLY", "0") else "./packages_complete"
if not base.is_file(packages_marker) and not base.is_file("./packages_complete"):
  base.cmd(python_executable, ["./deps.py"])
  base.cmd("sudo", ["-E", "./cmake.sh"])

for target in get_download_targets():
  qt_compiler = "gcc_arm64" if target == "arm64" else "gcc_64"
  if target == "all" or not base.is_dir("./qt_build/Qt-5.9.9/" + qt_compiler):
    base.cmd(python_executable, ["./qt_binary_fetch.py", target])

for target in get_download_targets():
  sysroot_name = "ubuntu16-arm64-sysroot" if target == "arm64" else "ubuntu16-amd64-sysroot"
  if target == "all" or not base.is_dir("./sysroot/" + sysroot_name):
    base.cmd_in_dir("./sysroot", os.path.abspath(python_executable), ["./fetch.py", target])

branch = get_branch_name("../..")

if ("branch" in config):
  branch = config["branch"]

print("---------------------------------------------")
print("build branch: " + branch)
print("---------------------------------------------")

print("---------------------------------------------")
print("build modules: " + modules)
print("---------------------------------------------")

build_tools_params = ["--branch", branch, 
                      "--module", modules,
                      "--sysroot", "1",
                      # Custom builds must not fetch/reset the sibling repositories.
                      # Pass --update=1 explicitly when an upstream refresh is wanted.
                      "--update", "0",
                      "--qt-dir", os.getcwd() + "/qt_build/Qt-5.9.9"] + params

base.cmd_in_dir("../..", os.path.abspath(python_executable), ["./configure.py"] + build_tools_params)
base.cmd_in_dir("../..", os.path.abspath(python_executable), ["./make.py"])
