Requirements
============

Python Requirements
-------------------

Runtime:

* `numpy`

Build and test tooling used for source builds on Linux:

* ``setuptools``
* ``wheel``
* ``Cython``
* ``numpy``
* ``pytest``
* ``pyVmomi``
* ``build``

Fedora/RHEL-style OS packages used by the repository itself:

* ``git``
* ``gcc``
* ``gcc-c++``
* ``make``
* ``python3-devel``
* ``python3-pip``

If the distro separates virtual environment support from the base Python
install, also install the package that provides ``python3 -m venv``.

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

   /usr/bin/python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install --upgrade pip
   python -m pip install build
   python -m pip install '.[test]'

Install from a wheel:

.. code-block:: bash

   python -m pip install dist/vixdisklib-0.3.0-cp310-cp310-linux_x86_64.whl

Build artifacts locally:

.. code-block:: bash

   python -m build

Build extensions in place for source-tree testing:

.. code-block:: bash

   python setup.py build_ext --inplace
   python -m pip install -e '.[test]'

Run the clean-VM test path:

.. code-block:: bash

   python -m pytest tests/test_package_smoke.py tests/test_runtime_config.py tests/core_test.py tests/test_native_api_smoke.py tests/disk_test.py

Remote VMware integration testing is intentionally excluded from the clean-VM
path. The library still exposes remote connection support, but the repository
no longer includes the old ``pyvisdk``-based test harness.

An optional remote integration test is available in ``tests/test_remote.py``.
It supports either:

* explicit VDDK inputs through ``VIXDISKLIB_REMOTE_HOST``,
  ``VIXDISKLIB_REMOTE_USERNAME``, ``VIXDISKLIB_REMOTE_PASSWORD``,
  ``VIXDISKLIB_REMOTE_VMXSPEC``, and ``VIXDISKLIB_REMOTE_TARGET_PATH``
* or VM discovery through the official ``pyVmomi`` SDK using
  ``VIXDISKLIB_REMOTE_VM``

``pyVmomi`` is only needed for discovery mode. The MOB web UI does not need to
be enabled when using ``pyVmomi`` to resolve the VM managed object reference.
