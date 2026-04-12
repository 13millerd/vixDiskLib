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

   disk = VixDisk(credentials=creds)
   disk.connect(snapshotRef="snapshot-456", readonly=True)
   disk.open("[datastore1] vm/vm.vmdk")

   info = disk.info()
   first_block = disk.read(0)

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
