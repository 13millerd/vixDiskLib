Usage Guide
===========

This guide covers the public Python API exposed by the wrapper and how the
pieces fit together in normal workflows.

Overview
--------

The package exposes these main entry points:

* ``VixCredentials`` for remote VMware authentication parameters
* ``VixDiskLib_CreateParams`` for disk creation inputs
* ``VixDisk`` as the high-level disk object
* ``VixDiskBase`` as the lower-level disk object that implements most methods
* constants in ``consts.py`` such as ``VixDiskLibDiskType`` and
  ``VixDiskLibAdapterType``

Importing
---------

Basic import:

.. code-block:: python

   import vixDiskLib
   from vixDiskLib import VixDisk, VixCredentials, VixDiskLib_CreateParams

Common constants:

.. code-block:: python

   from vixDiskLib import (
       VixDiskLibDiskType,
       VixDiskLibAdapterType,
       VixDiskLibHwVersion,
       VixDiskOpenFlags,
       VixDiskLib_SectorSize,
       VixDiskLib_DefaultBlockSize,
   )

Core Concepts
-------------

Connection model
^^^^^^^^^^^^^^^^

The wrapper uses two broad modes:

* local mode: instantiate ``VixDisk()`` without credentials
* remote mode: instantiate ``VixDisk(credentials=...)`` with ``VixCredentials``

Remote mode uses VMware connection parameters and can use optimized transport
paths via ``connect(snapshotRef=..., transport=...)``.

Block units
^^^^^^^^^^^

Read and write offsets are expressed in wrapper block units, not bytes. By
default:

* sector size is ``512`` bytes
* wrapper block size is ``1024`` sectors
* one wrapper block is ``524288`` bytes

The package also exports ``VixDiskLib_DefaultBlockSize = 1048576`` in Python,
but actual I/O methods in ``VixDiskBase`` default to ``block_size=1024``. When
using the API, trust the object's ``block_size`` and ``sectors_per_block``
properties for actual I/O sizing.

Runtime path resolution
^^^^^^^^^^^^^^^^^^^^^^^

The wrapper can resolve VDDK runtime paths from:

* constructor arguments ``libdir=`` and ``config=``
* environment variables such as ``VIXDISKLIB_LIBDIR``
* wrapper config files such as ``~/.vixdisklib.conf``
* common default VDDK install locations

Credentials
-----------

``VixCredentials(vmxSpec, host, username, password)`` stores the connection
inputs for remote access.

``vmxSpec`` may be a managed object reference. If it does not already start
with ``moref=``, the wrapper adds that prefix automatically.

Example:

.. code-block:: python

   creds = VixCredentials(
       vmxSpec="vm-123",
       host="vcenter.example.com",
       username="administrator@vsphere.local",
       password="secret",
   )

You can then create a disk object with:

.. code-block:: python

   disk = VixDisk(credentials=creds)

Connection Lifecycle
--------------------

Create an object
^^^^^^^^^^^^^^^^

Local mode:

.. code-block:: python

   disk = VixDisk()

Remote mode:

.. code-block:: python

   disk = VixDisk(credentials=creds, libdir="/usr/lib/vmware-vix-disklib/lib64")

Connect
^^^^^^^

Use ``connect(snapshotRef=None, transport=None, readonly=True)``.

Important parameters:

* ``snapshotRef``: managed object reference for the VM snapshot to access
* ``transport``: optional VDDK transport mode hint
* ``readonly``: whether the connection should be optimized for read-only access

Example:

.. code-block:: python

   disk.connect(snapshotRef="snapshot-456", transport="nbdssl", readonly=True)

Disconnect and cleanup
^^^^^^^^^^^^^^^^^^^^^^

Normal shutdown:

.. code-block:: python

   disk.disconnect()

Other lifecycle helpers:

* ``cleanup()`` performs VDDK cleanup after unclean shutdowns
* ``reset()`` finalizes and reconnects
* ``finalize()`` frees native resources and exits the library

Opening and Closing Disks
-------------------------

Open a VMDK:

.. code-block:: python

   disk.open("[datastore1] vm/vm.vmdk")

Writable opens require a non-read-only connection:

.. code-block:: python

   disk.connect(snapshotRef="snapshot-456", readonly=False)
   disk.open("[datastore1] vm/vm.vmdk")

Single-link open:

.. code-block:: python

   disk.open("[datastore1] vm/vm.vmdk", single=True)

Close and reopen:

.. code-block:: python

   disk.close()
   disk.reopen()

Disk Information
----------------

Use ``info()`` after ``open()``:

.. code-block:: python

   info = disk.info()
   print(info["capacity"])
   print(info["blocks"])
   print(info["adapterType"])

The returned mapping includes:

* ``bios``
* ``physGeo``
* ``capacity``
* ``adapterType``
* ``links``
* ``blocks``

Transport information:

* ``transport_mode`` property returns the active mode after ``open()``
* ``available_modes`` property lists transport modes after ``open()``

Reading Data
------------

Use ``read(offset, nblocks=1)``.

``offset`` is in wrapper blocks, not bytes.

Example:

.. code-block:: python

   block = disk.read(0)
   next_four = disk.read(1, nblocks=4)

Returned values are NumPy arrays of ``uint8``.

Sequential iteration
^^^^^^^^^^^^^^^^^^^^

``VixDisk.iter(nblocks=1)`` yields blocks across the open disk:

.. code-block:: python

   for chunk in disk.iter(nblocks=8):
       consume(chunk)

Timed read workloads
^^^^^^^^^^^^^^^^^^^^

``run_read_workload(...)`` executes repeated reads for performance testing.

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

The returned mapping includes fields such as:

* ``operations``
* ``blocks_read``
* ``bytes_read``
* ``elapsed_secs``
* ``iops``
* ``throughput_mib_per_sec``

Writing Data
------------

Use ``write(offset, nblocks, buff)``.

Requirements:

* the connection must have been opened with ``readonly=False``
* a disk must already be open
* ``buff`` must be a NumPy ``uint8`` array
* the buffer must contain enough bytes for ``nblocks``

Example:

.. code-block:: python

   import numpy as np

   disk.connect(snapshotRef="snapshot-456", readonly=False)
   disk.open("[datastore1] vm/vm.vmdk")

   payload = np.zeros(disk.block_size * 2, dtype=np.uint8)
   disk.write(0, 2, payload)

Metadata
--------

Read metadata:

.. code-block:: python

   metadata = disk.getMetadata()
   print(metadata)

Write metadata:

.. code-block:: python

   disk.setMetadata({
       "owner": "backup-service",
       "purpose": "test",
   })

Creating Disks
--------------

Create parameters are passed with ``VixDiskLib_CreateParams``:

.. code-block:: python

   params = VixDiskLib_CreateParams(
       disk_type=VixDiskLibDiskType["VMFS_THIN"],
       adapter_type=VixDiskLibAdapterType["SCSI_LSILOGIC"],
       hw_version=VixDiskLibHwVersion["CURRENT"],
       blocks=2048,
   )

Local creation:

.. code-block:: python

   disk = VixDisk()
   disk.connect(readonly=False)
   disk.create("/tmp/newdisk.vmdk", params)

Remote creation:

.. code-block:: python

   disk = VixDisk(credentials=creds)
   disk.connect(snapshotRef="snapshot-456", readonly=False)
   disk.create(
       "[datastore1] vm/newdisk.vmdk",
       params,
       local_path="/tmp/staging.vmdk",
   )

The remote create path stages a local temporary disk and clones it to the
destination.

Disk Maintenance and Management
-------------------------------

The wrapper also exposes:

* ``unlink(path)`` to delete disk extents
* ``shrink()`` to shrink an open disk
* ``grow(path, size, update_geometry=False)`` to grow a disk
* ``defragment()`` to defragment an open disk
* ``rename(source, destination)`` to rename a virtual disk
* ``needs_repair(filename, repair=False)`` to check or attempt repair

Examples:

.. code-block:: python

   disk.grow("/tmp/newdisk.vmdk", size=1024 * 1024 * 1024)
   disk.rename("/tmp/old.vmdk", "/tmp/new.vmdk")
   disk.unlink("/tmp/new.vmdk")

Properties
----------

``VixBase`` exposes:

* ``config``
* ``libdir``
* ``readonly``

``VixDiskBase`` exposes:

* ``block_size``
* ``transport_mode``
* ``available_modes``

Logging
-------

The wrapper emits Python ``logging`` records but does not configure handlers or
files by default.

Example:

.. code-block:: python

   import logging

   logging.basicConfig(level=logging.DEBUG)

   logging.getLogger("vixDiskLib.base").setLevel(logging.DEBUG)
   logging.getLogger("vixDiskLib.vixDiskBase").setLevel(logging.DEBUG)

Common Workflow Examples
------------------------

Read-only remote workflow
^^^^^^^^^^^^^^^^^^^^^^^^^

.. code-block:: python

   from vixDiskLib import VixCredentials, VixDisk

   creds = VixCredentials("vm-123", "vcenter.example.com", "user", "pass")
   disk = VixDisk(credentials=creds)
   disk.connect(snapshotRef="snapshot-456", readonly=True)
   disk.open("[datastore1] vm/vm.vmdk")

   info = disk.info()
   first_block = disk.read(0)

   disk.close()
   disk.disconnect()

Writable workflow
^^^^^^^^^^^^^^^^^

.. code-block:: python

   import numpy as np
   from vixDiskLib import VixDisk

   disk = VixDisk()
   disk.connect(readonly=False)
   disk.open("/tmp/test.vmdk")

   data = np.ones(disk.block_size, dtype=np.uint8)
   disk.write(0, 1, data)

   disk.close()
   disk.disconnect()

Troubleshooting
---------------

Import works, but ``VixDisk`` fails to load
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

This usually means Python can import the package, but the VMware VDDK shared
libraries are not installed or not discoverable on the target system.

Logging is enabled but nothing is printed
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

The wrapper only emits log records. The consuming application must configure
handlers, levels, and destinations.

Read or write offsets look wrong
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

The API uses wrapper blocks, not bytes. Confirm ``block_size`` and
``sectors_per_block`` before constructing offsets and NumPy buffers.
