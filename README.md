# vixDiskLib

Python bindings for VMware's Virtual Disk Development Kit (VDDK).

This package exposes the `vixDiskLib` module so another Python program can
install it and import it directly:

```python
import vixDiskLib
from vixDiskLib import VixDisk, VixCredentials
```

## What Gets Installed

Installing the package installs the Python runtime dependency needed by the
compiled extension:

* `numpy`

Build requirements such as `setuptools`, `wheel`, and `Cython` are handled by
`pyproject.toml` during wheel or source builds.

## External Runtime Requirement

This wrapper also depends on VMware VDDK shared libraries at runtime. Those
libraries are not bundled in this repository or wheel.

VDDK licensing prevents this project from redistributing those libraries. Users
must acquire VMware Virtual Disk Development Kit (VDDK) themselves from
Broadcom:

https://developer.broadcom.com/sdks/vmware-virtual-disk-development-kit-vddk/latest

The wrapper will look for the VDDK runtime in these ways:

* `VIXDISKLIB_LIBDIR`
* `VIXDISKLIB_ROOT`
* `VIXDISKLIB_CONFIG`
* `VIXDISKLIB_WRAPPER_CONFIG`
* common default install paths such as `/usr/lib/vmware-vix-disklib`

You can also place wrapper configuration in `~/.vixdisklib.conf` or
`./vixdisklib.conf`:

```ini
[vixDiskLib]
libdir=/usr/lib/vmware-vix-disklib/lib64
config=/path/to/vixDiskLib.config
```

## Installation

Install from a local checkout:

```bash
python -m pip install .
```

Install from a built wheel:

```bash
python -m pip install dist/vixdisklib-0.3.0-cp310-cp310-linux_x86_64.whl
```

Build distributions:

```bash
python -m build
```

After install, another program can import the package normally:

```python
import vixDiskLib

print(vixDiskLib.__version__)
```

## Basic Usage

```python
from vixDiskLib import VixCredentials, VixDisk

creds = VixCredentials(
    vmxSpec="moref=vm-123",
    host="vcenter.example.com",
    username="myusername",
    password="mysecretpassword",
)

disk = VixDisk(credentials=creds)
disk.connect(snapshotRef="snapshot-456", readonly=True)
disk.open("[datastore1] vm/vm.vmdk")

info = disk.info()
data = disk.read(0)

disk.close()
disk.disconnect()
```

## Logging

The package emits Python `logging` records but does not configure any handlers
or log files by default. A consuming script must configure logging if it wants
to capture the wrapper's output.

Example:

```python
import logging

logging.basicConfig(level=logging.DEBUG)

from vixDiskLib import VixDisk
```

The wrapper uses logger names including:

* `vixDiskLib.base`
* `vixDiskLib.vixDiskBase`

## Notes

* The built wheel in `dist/` is platform-specific.
* Importing top-level metadata works without touching the native extension.
* Using `VixDisk` or `VixDiskBase` requires both `numpy` and the VMware VDDK
  runtime libraries to be available.

## Licensing

This repository contains mixed-license material.

Inherited upstream code remains under the MIT license and original notices are
preserved.

New contributions authored for this fork by David Miller are licensed under
Apache License 2.0.

See `MIT-LICENSE.txt`, `APACHE-2.0.txt`, `LICENSES.md`, and `NOTICE` for the
licensing split.
