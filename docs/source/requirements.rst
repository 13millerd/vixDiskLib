Requirements
============

Python Requirements
-------------------

Runtime:

* `numpy`

Build-time requirements are defined in ``pyproject.toml`` and are resolved
automatically by modern ``pip`` or ``python -m build``.

VMware Runtime Requirement
--------------------------

The wrapper depends on VMware VDDK shared libraries at runtime. They are not
bundled with this package.

VDDK licensing prevents this project from redistributing those libraries. Users
must acquire VMware Virtual Disk Development Kit (VDDK) themselves from
Broadcom:

https://developer.broadcom.com/sdks/vmware-virtual-disk-development-kit-vddk/latest

The wrapper resolves runtime paths from:

* ``VIXDISKLIB_LIBDIR``
* ``VIXDISKLIB_ROOT``
* ``VIXDISKLIB_CONFIG``
* ``VIXDISKLIB_WRAPPER_CONFIG``
* ``~/.vixdisklib.conf``
* ``./vixdisklib.conf``
* common platform-specific install paths

Example wrapper configuration:

.. code-block:: ini

   [vixDiskLib]
   libdir=/usr/lib/vmware-vix-disklib/lib64
   config=/path/to/vixDiskLib.config

Installation
------------

Install from a source checkout:

.. code-block:: bash

   python -m pip install .

Install from a wheel:

.. code-block:: bash

   python -m pip install dist/vixdisklib-0.3.0-cp310-cp310-linux_x86_64.whl

Build artifacts locally:

.. code-block:: bash

   python -m build
