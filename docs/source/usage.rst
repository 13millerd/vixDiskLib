Usage Guide
===========

This guide describes the public API that is actually implemented by the
wrapper today.

Overview
--------

Primary public entry points:

* ``VixCredentials``
* ``VixDiskLib_CreateParams``
* ``VixDiskLibCreateParams``
* ``VixDisk``
* ``VixDiskBase``
* ``VixBase``
* ``resolve_runtime_paths``
* constants exported from ``vixDiskLib`` and ``vixDiskLib.consts``

Importing
---------

.. code-block:: python

   import vixDiskLib
   from vixDiskLib import (
       VixCredentials,
       VixDisk,
       VixDiskBase,
       VixDiskLib_CreateParams,
       VixDiskLib_DefaultBlockSize,
       VixDiskLib_SectorSize,
       VixDiskLib_SectorsPerBlock,
   )

   from vixDiskLib.consts import (
       VixDiskLibAdapterType,
       VixDiskLibDiskType,
       VixDiskLibHwVersion,
       VixDiskOpenFlags,
   )

Runtime Requirements
--------------------

The Python package depends on:

* ``numpy``

The native extension also requires VMware VDDK shared libraries at runtime.
They are not bundled by this project.

Runtime path resolution can come from:

* constructor arguments ``libdir=`` and ``config=``
* environment variables ``VIXDISKLIB_LIBDIR`` and ``VIXDISKLIB_CONFIG``
* wrapper config file selected by ``VIXDISKLIB_WRAPPER_CONFIG``
* ``~/.vixdisklib.conf``
* ``./vixdisklib.conf``
* common default VDDK install paths

``VIXDISKLIB_ROOT`` can be used to influence discovery of common VDDK install
roots.

Example wrapper config:

.. code-block:: ini

   [vixDiskLib]
   libdir=/usr/lib/vmware-vix-disklib/lib64
   config=/path/to/vixDiskLib.config

Credentials
-----------

``VixCredentials(vmxSpec, host, username, password)`` stores the currently
supported remote-authentication inputs.

Behavior:

* ``vmxSpec`` is stored on the object
* if ``vmxSpec`` does not start with ``moref=``, the wrapper prefixes it
  during ``VixBase`` initialization
* username/password authentication is the only Python-level credential mode
  currently exposed

Example:

.. code-block:: python

   creds = VixCredentials(
       vmxSpec="vm-123",
       host="vcenter.example.com",
       username="administrator@vsphere.local",
       password="secret",
   )

Create Params
-------------

``VixDiskLib_CreateParams(disk_type, adapter_type, hw_version, blocks)``
stores the fields passed to the wrapper's create APIs.

``blocks`` is expressed in wrapper block units, not sectors or bytes.

Connection Lifecycle
--------------------

Construct a local object:

.. code-block:: python

   disk = VixDisk()

Construct a remote object:

.. code-block:: python

   disk = VixDisk(credentials=creds)

Constructor parameters implemented by ``VixDiskBase``:

* ``credentials=None``
* ``libdir=None``
* ``config=None``
* ``block_size=1024``
* ``callback=None`` is accepted but not used by the current implementation

Connect
^^^^^^^

Use ``connect(snapshotRef=None, transport=None, readonly=True)``.

Supported behavior:

* local objects can call ``connect()`` without credentials
* remote objects can pass ``snapshotRef`` for snapshot access
* callers can select a transport hint with ``transport=``
* the wrapper passes both ``snapshotRef`` and ``transport`` to
  ``VixDiskLib_ConnectEx``
* ``readonly`` defaults to ``True``

Example:

.. code-block:: python

   disk.connect(snapshotRef="snapshot-456", transport="nbdssl", readonly=True)

Disconnect
^^^^^^^^^^

Use ``disconnect()`` after all open disks have been closed.

Other lifecycle helpers implemented on ``VixBase``:

* ``cleanup()``
* ``initialize()``
* ``finalize()``
* ``reset()``

Open and Close
--------------

Open a disk after connecting:

.. code-block:: python

   disk.open("[datastore1] vm/vm.vmdk")

Writable flow:

.. code-block:: python

   disk.connect(snapshotRef="snapshot-456", readonly=False)
   disk.open("[datastore1] vm/vm.vmdk")

Single-link mode:

.. code-block:: python

   disk.open("[datastore1] vm/vm.vmdk", single=True)

Implemented helpers:

* ``open(path, single=False)``
* ``close()``
* ``reopen()``

Transport inspection is only available after ``open()``:

* ``transport_mode`` returns the active transport mode for the open handle
* ``available_modes`` returns the list from ``VixDiskLib_ListTransportModes()``

Disk Information
----------------

Use ``info()`` after ``open()``:

.. code-block:: python

   info = disk.info()
   print(info["capacity"])
   print(info["blocks"])
   print(info["adapterType"])

The returned mapping contains:

* ``bios``
* ``physGeo``
* ``capacity``
* ``adapterType``
* ``links``
* ``blocks``

Units:

* ``capacity`` is in native VDDK sectors
* ``blocks`` is in wrapper blocks, computed as ``capacity // sectors_per_block``

Block Size Semantics
--------------------

The wrapper exposes a configurable block layer on top of VDDK sectors.

Current exported defaults:

* ``VixDiskLib_SectorSize == 512``
* ``VixDiskLib_DefaultBlockSize == 1024``
* ``VixDiskLib_SectorsPerBlock == 2``

``block_size`` behavior:

* default constructor value is ``1024`` bytes
* callers may override it in the constructor
* callers may change it later through the property setter
* the value must be an integral multiple of ``VixDiskLib_SectorSize``
* ``sectors_per_block`` is derived from the current ``block_size``

Examples:

* default wrapper sizing: ``block_size=1024``, ``sectors_per_block=2``
* 4 KiB wrapper sizing: ``block_size=4096``, ``sectors_per_block=8``

Changing ``block_size`` changes how these public APIs interpret wrapper blocks:

* ``info()``
* ``read()``
* ``write()``
* ``create()``
* ``run_read_workload()``

Reading
-------

Use ``read(offset, nblocks=1)``.

``offset`` and ``nblocks`` are expressed in wrapper block units, not bytes.

Example:

.. code-block:: python

   first_block = disk.read(0)
   next_two = disk.read(1, nblocks=2)

The return value is a NumPy ``uint8`` array sized to
``nblocks * block_size`` bytes.

Sequential iteration
^^^^^^^^^^^^^^^^^^^^

``VixDisk.iter(nblocks=1)`` yields sequential reads across the open disk:

.. code-block:: python

   for chunk in disk.iter(nblocks=8):
       consume(chunk)

Writing
-------

Use ``write(offset, nblocks, buff)``.

Requirements:

* the connection must have been established with ``readonly=False``
* a disk must already be open
* ``buff`` must be a NumPy ``uint8`` array
* the buffer must be large enough for ``nblocks * block_size`` bytes

Example:

.. code-block:: python

   import numpy as np

   payload = np.zeros(disk.block_size * 2, dtype=np.uint8)
   disk.write(0, 2, payload)

Read Workload Helpers
---------------------

The wrapper exposes a helper method for timed read workloads:

``run_read_workload(mode="random", duration_secs=300.0, nblocks=1,
start_block=0, stop_block=None, seed=None, batch_size=256)``

Implemented modes:

* ``"random"``
* ``"sequential"``

Example:

.. code-block:: python

   stats = disk.run_read_workload(
       mode="random",
       duration_secs=60.0,
       nblocks=4,
       start_block=0,
       stop_block=10000,
       seed=1234,
       batch_size=128,
   )

This helper is separate from normal ``read()`` behavior. It does not make
ordinary ``read()`` calls random. It is only a workload-generation and stats
API.

Returned fields include:

* ``mode``
* ``duration_secs``
* ``elapsed_secs``
* ``operations``
* ``blocks_read``
* ``bytes_read``
* ``iops``
* ``throughput_mib_per_sec``
* ``start_block``
* ``stop_block``
* ``nblocks``
* ``batch_size``
* ``seed``

Metadata Helpers
----------------

Use ``getMetadata()`` and ``setMetadata(metadata)`` on an open disk handle.

Example:

.. code-block:: python

   metadata = disk.getMetadata()

   disk.setMetadata({
       "owner": "backup-service",
       "purpose": "test",
   })

``getMetadata()`` returns a dictionary whose values are byte strings.

Disk Creation
-------------

Create parameters are passed through ``VixDiskLib_CreateParams``.

Example:

.. code-block:: python

   params = VixDiskLib_CreateParams(
       disk_type=VixDiskLibDiskType["VMFS_THIN"],
       adapter_type=VixDiskLibAdapterType["SCSI_LSILOGIC"],
       hw_version=VixDiskLibHwVersion["CURRENT"],
       blocks=2048,
   )

Local create:

.. code-block:: python

   disk = VixDisk(block_size=4096)
   disk.connect(readonly=False)
   disk.create("/tmp/newdisk.vmdk", params)

Remote create:

.. code-block:: python

   disk = VixDisk(credentials=creds)
   disk.connect(snapshotRef="snapshot-456", readonly=False)
   disk.create(
       "[datastore1] vm/newdisk.vmdk",
       params,
       local_path="/tmp/staging.vmdk",
   )

For remote creation, the current wrapper creates a local staging disk and then
clones it to the remote destination.

Maintenance Helpers
-------------------

Implemented public helpers:

* ``unlink(path)``
* ``shrink()``
* ``grow(path, size, update_geometry=False)``
* ``defragment()``
* ``rename(source, destination)``
* ``needs_repair(filename, repair=False)``

Unimplemented public methods:

* ``createChild()``
* ``clone(...)``
* ``attach()``

Limitations and Non-Exposed Features
------------------------------------

The wrapper does not currently expose every VDDK capability.

Not exposed as public Python APIs:

* allocated-block query APIs such as ``VixDiskLib_QueryAllocatedBlocks``
* allocated-block chunk-size selection
* alternate VDDK credential modes such as session or ticket credentials
* caller-supplied progress callbacks
* connection-parameter inspection helpers

Logging
-------

The wrapper emits Python ``logging`` records but does not install handlers.

Useful logger names:

* ``vixDiskLib.base``
* ``vixDiskLib.vixDiskBase``

Troubleshooting
---------------

Import works but ``VixDisk`` cannot perform native operations
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

This usually means Python can import the package, but the VMware VDDK runtime
libraries are missing or not discoverable.

On Linux, prefer the built extension's embedded runtime search path or the
wrapper's explicit runtime-path settings over a global ``LD_LIBRARY_PATH``.
VDDK ships its own OpenSSL-related libraries, and exporting them globally can
interfere with Python's own OpenSSL usage.

Offsets or buffer sizes seem wrong
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

The wrapper API uses wrapper block units, not bytes. Confirm the current
``block_size`` and ``sectors_per_block`` before constructing offsets, block
counts, and NumPy buffers.
