# vixDiskLib

Python bindings for VMware's Virtual Disk Development Kit (VDDK / VixDiskLib).

This repository provides a Python/Cython wrapper around the native VDDK
library. It does not bundle VMware's runtime libraries. The wrapper links
against a separately installed VDDK and exposes a small Python-facing API for
connecting, opening disks, reading and writing wrapper-sized blocks, reading
metadata, creating disks, and running simple read workloads.

## Linux Clean-VM Workflow

This project has three separate dependency layers on Linux:

1. OS build tooling
2. Python build and test packages
3. VMware VDDK itself

The repository does not bundle VMware VDDK.

### OS packages required by this repo

On a Fedora/RHEL-style system:

```bash
sudo dnf install -y git gcc gcc-c++ make python3-devel python3-pip
```

If your distro splits virtualenv support out of the base Python package, also
install the distro package that provides `python3 -m venv`.

These packages were present in the audit VM but are not required by this repo
itself:

* `nodejs`
* `npm`
* `bubblewrap`

They may be useful for Codex or other tooling, but the Python wrapper, native
extension, and tests do not need them.

### External runtime requirement

Install VMware VDDK separately. On the audit VM it was installed at:

* headers: `/usr/lib/vmware-vix-disklib/include`
* libraries: `/usr/lib/vmware-vix-disklib/lib64`

If VDDK is installed somewhere else, set one or more of:

* `VIXDISKLIB_ROOT`
* `VIXDISKLIB_INCLUDE_DIR`
* `VIXDISKLIB_LIBDIR`

### Python packages required

Create a fresh virtual environment and install the build and test tools:

```bash
/usr/bin/python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install build
python -m pip install '.[test]'
```

Runtime dependency:

* `numpy`

Build-time dependency:

* `setuptools`
* `wheel`
* `Cython`
* `numpy`

Test-only dependency:

* `pytest`
* `pyVmomi`

Packaging helper:

* `build`

### Build from a checkout

Install from a checkout:

```bash
python -m pip install .
```

Build distributions:

```bash
python -m build
```

### Build extensions in place for source-tree testing

```bash
python setup.py build_ext --inplace
python -m pip install -e '.[test]'
```

The Linux build now embeds a runtime search path for the detected VDDK library
directory. That avoids relying on a globally exported `LD_LIBRARY_PATH`, which
can cause Python/OpenSSL conflicts when VDDK ships its own `libssl` and
`libcrypto`.

### Run the test suite

Recommended order:

Pure Python smoke tests:

```bash
python -m pytest tests/test_package_smoke.py tests/test_runtime_config.py
```

Native extension and local-disk tests:

```bash
python -m pytest tests/core_test.py tests/test_native_api_smoke.py tests/disk_test.py
```

Run everything that is expected to pass on a clean Linux VM:

```bash
python -m pytest tests/test_package_smoke.py tests/test_runtime_config.py tests/core_test.py tests/test_native_api_smoke.py tests/disk_test.py
```

Remote VMware integration testing is not part of the current automated Linux
test path. The wrapper still exposes remote connection support through
`VixCredentials`, but this repository no longer ships the old `pyvisdk`-based
test harness.

An optional remote integration test is available in `tests/test_remote.py`.
It supports two modes:

1. Preferred minimal mode with no inventory SDK lookup:
   - `VIXDISKLIB_REMOTE_HOST`
   - `VIXDISKLIB_REMOTE_USERNAME`
   - `VIXDISKLIB_REMOTE_PASSWORD`
   - `VIXDISKLIB_REMOTE_VMXSPEC`
   - `VIXDISKLIB_REMOTE_TARGET_PATH`
2. Discovery mode using the official `pyVmomi` SDK:
   - `VIXDISKLIB_REMOTE_HOST`
   - `VIXDISKLIB_REMOTE_USERNAME`
   - `VIXDISKLIB_REMOTE_PASSWORD`
   - `VIXDISKLIB_REMOTE_VM`

`pyVmomi` can resolve the VM moRef through the vSphere API. The MOB web UI does
not need to be enabled for that.

Example explicit mode:

```bash
export VIXDISKLIB_REMOTE_HOST='esxi.example.com'
export VIXDISKLIB_REMOTE_USERNAME='root'
export VIXDISKLIB_REMOTE_PASSWORD='secret'
export VIXDISKLIB_REMOTE_VMXSPEC='vm-123'
export VIXDISKLIB_REMOTE_TARGET_PATH='[datastore1] myvm/test-remote.vmdk'
python -m pytest tests/test_remote.py
```

Example discovery mode:

```bash
export VIXDISKLIB_REMOTE_HOST='esxi.example.com'
export VIXDISKLIB_REMOTE_USERNAME='root'
export VIXDISKLIB_REMOTE_PASSWORD='secret'
export VIXDISKLIB_REMOTE_VM='myvm'
python -m pytest tests/test_remote.py
```

## VDDK Runtime Requirement

The native extension requires VMware VDDK shared libraries at runtime. Those
libraries are not redistributed here.

Download VDDK from Broadcom:

https://developer.broadcom.com/sdks/vmware-virtual-disk-development-kit-vddk/latest

The wrapper resolves runtime paths in this order:

1. Explicit constructor arguments: `libdir=` and `config=`
2. Environment variables: `VIXDISKLIB_LIBDIR`, `VIXDISKLIB_CONFIG`
3. Wrapper config file from `VIXDISKLIB_WRAPPER_CONFIG`
4. Wrapper config files at `~/.vixdisklib.conf` or `./vixdisklib.conf`
5. Common install roots such as `/usr/lib/vmware-vix-disklib`

Example wrapper config:

```ini
[vixDiskLib]
libdir=/usr/lib/vmware-vix-disklib/lib64
config=/path/to/vixDiskLib.config
```

`VIXDISKLIB_ROOT` can also be used to point default-path discovery at a VDDK
install root.

## Public API Summary

Top-level exports:

* `VixDisk`
* `VixDiskBase`
* `VixBase`
* `VixCredentials`
* `VixDiskLib_CreateParams`
* `VixDiskLibCreateParams`
* `VixDiskLib_SectorSize`
* `VixDiskLib_DefaultBlockSize`
* `VixDiskLib_SectorsPerBlock`
* `VixDiskLibAdapterType`
* `VixDiskLibDiskType`
* `VixDiskLibHwVersion`
* `VixDiskOpenFlags`
* `resolve_runtime_paths`

The wrapper-specific default block size is currently `1024` bytes. Since
VDDK sectors are `512` bytes, the default `sectors_per_block` is `2`.

## Connection Modes

Local mode:

```python
from vixDiskLib import VixDisk

disk = VixDisk()
disk.connect(readonly=False)
```

Remote mode:

```python
from vixDiskLib import VixCredentials, VixDisk

creds = VixCredentials(
    vmxSpec="vm-123",
    host="vcenter.example.com",
    username="administrator@vsphere.local",
    password="secret",
)

disk = VixDisk(credentials=creds)
disk.connect(snapshotRef="snapshot-456", transport="nbdssl", readonly=True)
```

Notes:

* `vmxSpec` is prefixed with `moref=` automatically when missing.
* `snapshotRef` and `transport` are passed through to `VixDiskLib_ConnectEx`.
* `readonly=True` is the default connection mode.
* `transport` is optional. If omitted, VDDK selects from its normal transport
  list.

## Open, Inspect, Read, Write

```python
import numpy as np
from vixDiskLib import VixDisk

disk = VixDisk(block_size=4096)
disk.connect(readonly=False)
disk.open("/tmp/test.vmdk")

info = disk.info()
print(info["capacity"])   # sectors
print(info["blocks"])     # wrapper blocks
print(disk.transport_mode)
print(disk.available_modes)

data = disk.read(0, nblocks=2)
payload = np.zeros(disk.block_size, dtype=np.uint8)
disk.write(0, 1, payload)

disk.close()
disk.disconnect()
```

Behavior:

* `open(path, single=False)` opens a VMDK after `connect()`
* `info()` returns a dictionary containing `bios`, `physGeo`, `capacity`,
  `adapterType`, `links`, and `blocks`
* `read(offset, nblocks=1)` and `write(offset, nblocks, buff)` use wrapper
  block units, not bytes
* `offset` is a wrapper-block index
* `nblocks` is a count of wrapper blocks
* `capacity` is returned in VDDK sectors
* `blocks` is `capacity // sectors_per_block`

## Block Size Semantics

`block_size` is a wrapper setting, not a VDDK sector size. It controls how the
wrapper translates block-based offsets into sector reads and writes.

* `block_size` is configurable in the constructor
* `block_size` can also be changed later through the property setter
* `block_size` must be an integral multiple of `VixDiskLib_SectorSize`
* `sectors_per_block` is derived from `block_size`

Examples:

* Default wrapper sizing: `block_size=1024`, `sectors_per_block=2`
* 4 KiB wrapper sizing: `block_size=4096`, `sectors_per_block=8`

Changing `block_size` changes how `info()["blocks"]`, `read()`, `write()`,
`create()`, and `run_read_workload()` interpret wrapper block counts.

## Workload Helpers

The wrapper includes two read helpers:

* `VixDisk.iter(nblocks=1)` yields sequential reads across the open disk
* `run_read_workload(...)` performs timed read I/O for simple throughput or
  IOPS testing

`run_read_workload()` supports:

* `mode="random"` for randomized starting blocks
* `mode="sequential"` for sequential wrapping reads
* `duration_secs`
* `nblocks`
* `start_block`
* `stop_block`
* `seed`
* `batch_size`

This helper does not change normal `read()` behavior. It is a separate API for
generating repeated read traffic and reporting stats such as operations,
blocks read, bytes read, IOPS, and throughput.

## Metadata Helpers

```python
metadata = disk.getMetadata()

disk.setMetadata({
    "owner": "backup-service",
    "purpose": "test",
})
```

`getMetadata()` returns a dictionary of metadata key/value pairs.
`setMetadata()` writes string-like keys and values through VDDK metadata APIs.

## Disk Creation and Maintenance

Create-parameter object:

```python
from vixDiskLib import VixDiskLib_CreateParams
from vixDiskLib.consts import (
    VixDiskLibAdapterType,
    VixDiskLibDiskType,
    VixDiskLibHwVersion,
)

params = VixDiskLib_CreateParams(
    disk_type=VixDiskLibDiskType["VMFS_THIN"],
    adapter_type=VixDiskLibAdapterType["SCSI_LSILOGIC"],
    hw_version=VixDiskLibHwVersion["CURRENT"],
    blocks=2048,
)
```

Local create:

```python
disk = VixDisk(block_size=4096)
disk.connect(readonly=False)
disk.create("/tmp/newdisk.vmdk", params)
disk.disconnect()
```

Remote create:

```python
disk = VixDisk(credentials=creds)
disk.connect(snapshotRef="snapshot-456", readonly=False)
disk.create(
    "[datastore1] vm/newdisk.vmdk",
    params,
    local_path="/tmp/staging.vmdk",
)
```

Remote create uses a local staging disk and then clones it to the destination.

Other public helpers:

* `unlink(path)`
* `shrink()`
* `grow(path, size, update_geometry=False)`
* `defragment()`
* `rename(source, destination)`
* `needs_repair(filename, repair=False)`

## Current Limitations

The wrapper does not currently expose every VDDK feature.

Not exposed as a supported public Python API:

* allocated-block queries such as `VixDiskLib_QueryAllocatedBlocks`
* caller-configurable progress callbacks
* Python wrappers for `CreateChild`, `Attach`, or general clone workflows
* alternate authentication modes beyond `VixCredentials(vmxSpec, host, username, password)`
* connection-parameter inspection helpers

## Logging

The wrapper emits Python logging records but does not install handlers.

Relevant logger names include:

* `vixDiskLib.base`
* `vixDiskLib.vixDiskBase`

Example:

```python
import logging

logging.basicConfig(level=logging.DEBUG)
```
