# Copyright 2026 David Miller
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import configparser
import os
import platform


ENV_WRAPPER_CONFIG = "VIXDISKLIB_WRAPPER_CONFIG"
ENV_VDDK_ROOT = "VIXDISKLIB_ROOT"
ENV_VDDK_LIBDIR = "VIXDISKLIB_LIBDIR"
ENV_VDDK_CONFIG = "VIXDISKLIB_CONFIG"
DEFAULT_SECTION = "vixDiskLib"


def _default_wrapper_config_paths():
    return [
        os.environ.get(ENV_WRAPPER_CONFIG),
        os.path.expanduser("~/.vixdisklib.conf"),
        os.path.join(os.getcwd(), "vixdisklib.conf"),
    ]


def _load_wrapper_config():
    parser = configparser.ConfigParser()

    for candidate in _default_wrapper_config_paths():
        if candidate and os.path.exists(candidate):
            parser.read(candidate)
            return candidate, parser

    return None, None


def _common_vddk_roots():
    roots = []
    env_root = os.environ.get(ENV_VDDK_ROOT)
    if env_root:
        roots.append(env_root)

    system = platform.system()
    if system == "Linux":
        roots.extend([
            "/usr/lib/vmware-vix-disklib",
            "/opt/vmware-vix-disklib-distrib",
        ])
    elif system == "Windows":
        program_files = [
            os.environ.get("ProgramFiles"),
            os.environ.get("ProgramFiles(x86)"),
        ]
        for base in program_files:
            if base:
                roots.append(os.path.join(base, "VMware", "VMware Virtual Disk Development Kit"))

    return [path for path in roots if path]


def detect_default_libdir():
    system = platform.system()
    suffixes = ["lib64", "bin64"] if system == "Windows" else ["lib64", "lib32"]

    for root in _common_vddk_roots():
        for suffix in suffixes:
            candidate = os.path.join(root, suffix)
            if os.path.isdir(candidate):
                return candidate

    return None


def resolve_runtime_paths(libdir=None, config=None):
    config_path, parser = _load_wrapper_config()

    if libdir is None:
        libdir = os.environ.get(ENV_VDDK_LIBDIR)
    if config is None:
        config = os.environ.get(ENV_VDDK_CONFIG)

    if parser and parser.has_section(DEFAULT_SECTION):
        if libdir is None:
            libdir = parser.get(DEFAULT_SECTION, "libdir", fallback=None)
        if config is None:
            config = parser.get(DEFAULT_SECTION, "config", fallback=None)

    if libdir is None:
        libdir = detect_default_libdir()

    return {
        "libdir": libdir,
        "config": config,
        "wrapper_config": config_path,
    }
