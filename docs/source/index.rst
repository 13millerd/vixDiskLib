.. vixDiskLib documentation master file, created by
   sphinx-quickstart on Mon Aug  1 11:51:05 2011.
   You can adapt this file completely to your liking, but it should at least
   contain the root `toctree` directive.
   
.. _vixDiskLib:

vixDiskLib wrapper in Python
============================

:mod:`vixDiskLib` is a python wrapper to access the `VMware Virtual Disk Development Kit API <http://communities.vmware.com/community/developer/forums/vddk>`_.

VDDK licensing prevents this project from redistributing the VMware runtime
libraries. Users must acquire VMware Virtual Disk Development Kit (VDDK)
themselves from Broadcom:

https://developer.broadcom.com/sdks/vmware-virtual-disk-development-kit-vddk/latest

Features
--------

* Python bindings to the C library vixDiskLib
* A more Object Oriented approach to interfacing with the vix API.
* Knowledge of the inner workings of the API is not needed.
* Simple and clean interface.

Installation
------------
Install from a local checkout with:

.. code-block:: bash

   python -m pip install .

Install from a built wheel with:

.. code-block:: bash

   python -m pip install dist/vixdisklib-0.3.0-cp310-cp310-linux_x86_64.whl
  
TODO
----
* Add in Change Block Tracking


Documentation
=============

.. toctree::
   :maxdepth: 1
   :numbered:
   
   requirements.rst
   usage.rst
   vixDiskLib.rst
   limitations.rst
   exceptions.rst
   examples.rst
   
   changes.rst

Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
