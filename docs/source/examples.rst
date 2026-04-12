Examples
========

Import the package from another program:

.. code-block:: python

   import vixDiskLib

   print(vixDiskLib.__version__)

Use the VDDK-backed disk wrapper:

.. code-block:: python

   from vixDiskLib import VixCredentials, VixDisk

   creds = VixCredentials(
       vmxSpec="moref=vm-123",
       host="vcenter.example.com",
       username="myusername",
       password="mysecretpassword",
   )

   disk = VixDisk(credentials=creds, block_size=4096)
   disk.connect(snapshotRef="snapshot-456", transport="nbdssl", readonly=True)
   disk.open("[datastore1] vm/vm.vmdk")

   info = disk.info()
   first_block = disk.read(0)
   stats = disk.run_read_workload(mode="random", duration_secs=5.0, nblocks=1)

   disk.close()
   disk.disconnect()

Use the wrapper in local writable mode:

.. code-block:: python

   import numpy as np
   from vixDiskLib import VixDisk

   disk = VixDisk(block_size=1024)
   disk.connect(readonly=False)
   disk.open("/tmp/test.vmdk")

   payload = np.zeros(disk.block_size, dtype=np.uint8)
   disk.write(0, 1, payload)

   disk.close()
   disk.disconnect()

Capture wrapper logging in your application:

.. code-block:: python

   import logging

   logging.basicConfig(level=logging.DEBUG)

   from vixDiskLib import VixDisk

The wrapper emits records on loggers including ``vixDiskLib.base`` and
``vixDiskLib.vixDiskBase``. It does not create log files or handlers by
default.
