# vixDiskLib

Python bindings for VMware's Virtual Disk Development Kit (VDDK / VixDiskLib).

This repository provides a Python/Cython wrapper around the native VDDK
library. It does not bundle VMware's runtime libraries. The wrapper links
against a separately installed VDDK and exposes a small Python-facing API for
connecting, opening disks, reading and writing wrapper-sized blocks, reading
metadata, creating disks, and running simple read workloads.

## Installation

Install from a checkout:

```bash
python -m pip install .
```

Build distributions:

```bash
python -m build
```

The package installs the Python runtime dependency `numpy`. Build-time
requirements such as `setuptools`, `wheel`, and `Cython` are declared in
`pyproject.toml`.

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
