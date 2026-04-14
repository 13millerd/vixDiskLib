#!/usr/bin/python

# Copyright (c) 2011 Eric Plaster http://ogremountain.com/
# All rights reserved.
#
# Permission is hereby granted, free of charge, to any person obtaining a
# copy of this software and associated documentation files (the
# "Software"), to deal in the Software without restriction, including
# without limitation the rights to use, copy, modify, merge, publish, dis-
# tribute, sublicense, and/or sell copies of the Software, and to permit
# persons to whom the Software is furnished to do so, subject to the fol-
# lowing conditions:
#
# The above copyright notice and this permission notice shall be included
# in all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS
# OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABIL-
# ITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT
# SHALL THE AUTHOR BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
# WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
# IN THE SOFTWARE.
'''
vixDiskLib - python wrapper for vixDiskLib (in C)
'''
import os, os.path
import platform
import re
import sys

from setuptools import Extension, setup
from Cython.Build import cythonize
import numpy

location = os.path.abspath(os.path.dirname(__file__))
os.chdir(location)

with open(os.path.join(location, "vixDiskLib", "__init__.py")) as fh:
    version_match = re.search(r'__version__\s*=\s*[\'"]([^\'"]+)[\'"]', fh.read())

if version_match is None:
    raise RuntimeError("Unable to determine package version")

version = version_match.group(1)

# Build-time requirements are declared in pyproject.toml. These are the
# runtime dependencies that downstream consumers need installed.
install_requires = ["numpy"]

with open(os.path.join(location, "README.md"), encoding="utf-8") as fh:
    long_description = fh.read()

def _candidate_vddk_roots():
    roots = []

    env_root = os.environ.get("VIXDISKLIB_ROOT")
    if env_root:
        roots.append(env_root)

    roots.extend([
        "/usr/lib/vmware-vix-disklib",
        "/opt/vmware-vix-disklib-distrib",
    ])
    return roots


def _detect_vddk_paths():
    bits, _ = platform.architecture()
    lib_suffixes = ["lib64", "bin64"] if sys.platform == "win32" else ["lib64", "lib32"]
    if bits == "32bit" and sys.platform != "win32":
        lib_suffixes = ["lib32", "lib64"]

    include_override = os.environ.get("VIXDISKLIB_INCLUDE_DIR")
    libdir_override = os.environ.get("VIXDISKLIB_LIBDIR")

    include_dir = include_override
    libdir = libdir_override

    for root in _candidate_vddk_roots():
        if include_dir is None:
            candidate = os.path.join(root, "include")
            if os.path.isdir(candidate):
                include_dir = candidate

        if libdir is None:
            for suffix in lib_suffixes:
                candidate = os.path.join(root, suffix)
                if os.path.isdir(candidate):
                    libdir = candidate
                    break

        if include_dir and libdir:
            break

    if include_dir is None:
        include_dir = "/usr/lib/vmware-vix-disklib/include"
    if libdir is None:
        libdir = "/usr/lib/vmware-vix-disklib/lib64"

    return include_dir, libdir


include_dir, libdir = _detect_vddk_paths()
extensions = [
    Extension(
        "vixDiskLib.vixBase",
        ["vixDiskLib/vixBase.pyx"],
        include_dirs=[numpy.get_include(), include_dir],
        library_dirs=[libdir],
        runtime_library_dirs=[libdir] if sys.platform.startswith("linux") else [],
    ),
    Extension(
        "vixDiskLib.vixDiskBase",
        ["vixDiskLib/vixDiskBase.pyx"],
        include_dirs=[numpy.get_include(), include_dir],
        library_dirs=[libdir],
        runtime_library_dirs=[libdir] if sys.platform.startswith("linux") else [],
    ),
]
    
setup( 
    name = 'vixDiskLib',
    version = version,
    description = "vixDiskLib wrapper in Python",
    author = "Eric Plaster",
    author_email = "plaster at gmail.com",
    long_description = long_description,
    long_description_content_type = "text/markdown",
    url = "https://github.com/xuru/vixDiskLib",
    platforms=["any"],
    license = "MIT",
    install_requires = install_requires,
    extras_require = {
        "test": ["build", "Cython", "pytest", "pyVmomi"],
    },
    ext_modules = cythonize(
        extensions,
        aliases={
            "VMWARE_LIBDIR": libdir,
            "VMWARE_INCLUDEDIR": include_dir,
        },
    ),
    packages = ["vixDiskLib"],
    classifiers = ['Development Status :: 4 - Beta',
                   'Framework :: VMWare',
                   'Intended Audience :: Developers',
                   'License :: OSI Approved :: MIT License',
                   'Operating System :: OS Independent',
                   'Programming Language :: Python',
                   'Topic :: Software Development :: Libraries :: Python Modules',
                   ],
)
