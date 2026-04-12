Current Limitations vs. VDDK
============================

This page documents where the Python wrapper does not yet match the underlying
VMware VDDK API surface or behavior.

Explicitly Unimplemented Methods
--------------------------------

These wrapper methods exist but currently raise ``VixDiskUnimplemented``:

* ``createChild()``
* ``clone(...)``
* ``attach()``

The underlying VDDK bindings for these calls exist in ``vddk.pxd``, but the
Python wrapper does not currently provide working implementations.

Authentication Coverage Is Narrower
-----------------------------------

The VDDK type definitions include multiple credential modes, including session
ID and ticket-based paths. The Python wrapper currently exposes only
``VixCredentials(vmxSpec, host, username, password)`` and uses UID/password
authentication.

Not currently exposed as Python-level authentication options:

* session ID credentials
* ticket ID credentials
* SSPI / current-thread credential flows

Connection Introspection Is Missing
-----------------------------------

The VDDK bindings include connect-parameter inspection helpers, but the Python
wrapper does not expose them as public methods.

Not exposed today:

* ``VixDiskLib_GetConnectParams``
* ``VixDiskLib_FreeConnectParams``

Allocated-Block Queries Are Not Exposed
---------------------------------------

The wrapper does not currently expose allocated-block enumeration APIs such as
``VixDiskLib_QueryAllocatedBlocks``.

Current impact:

* callers cannot ask the wrapper for allocated extents or chunk lists
* callers cannot select an allocated-block chunk size through the Python API
* any chunk-sizing behavior remains entirely outside the current public wrapper
  surface

Progress Callbacks Are Not Configurable
---------------------------------------

VDDK supports progress callbacks for operations such as create, clone, shrink,
and related work. The wrapper currently hardcodes internal callback functions
and does not expose a public Python callback registration API.

Current impact:

* callers cannot supply custom progress handlers
* callers cannot stream progress events directly into their own UI or metrics
* create progress currently prints directly instead of integrating with Python
  logging or a callback contract

API Coverage Is Focused on Core Disk Operations
-----------------------------------------------

The wrapper covers core VDDK disk access well enough for:

* connect and disconnect
* open and close
* read and write
* metadata read and write
* create, grow, shrink, defragment, rename, unlink
* transport inspection
* repair checks

But it does not yet expose the full breadth of the native API in a polished
Python interface.

Notable gaps or weak spots include:

* no Python wrapper for direct ``CreateChild`` support
* no Python wrapper for direct ``Attach`` support
* no functional Python wrapper for general clone operations
* no public wrapper for native connection-parameter retrieval

Some VDDK Data Is Not Fully Returned
------------------------------------

``VixDiskLib_GetInfo`` includes fields such as ``parentFileNameHint`` in the
native structure. The current Python ``info()`` result does not expose every
native field.

Current ``info()`` returns:

* ``bios``
* ``physGeo``
* ``capacity``
* ``adapterType``
* ``links``
* ``blocks``

Not currently surfaced from the native info structure:

* ``parentFileNameHint``

Behavior Differences and Rough Edges
------------------------------------

This wrapper is usable, but some parts are still rough compared to a more fully
designed Python SDK.

Examples:

* write operations require callers to understand NumPy buffer sizing and block
  math directly
* the public docs historically emphasized read-only flows more than writable
  flows
* some methods expose native-style argument shapes rather than Pythonic helper
  abstractions
* the remote create path relies on a local staging disk path supplied by the
  caller

No Bundled VDDK Runtime
-----------------------

This is a packaging and licensing limitation rather than a wrapper bug.

The project cannot redistribute VMware VDDK shared libraries. Users must obtain
VDDK themselves from Broadcom and install it on target systems before native
operations can succeed.

Broadcom VDDK download:

https://developer.broadcom.com/sdks/vmware-virtual-disk-development-kit-vddk/latest

No Promise of Full Native Feature Parity
----------------------------------------

The wrapper exposes a subset of VDDK functionality through a Python-friendly
surface. It should be treated as a focused binding for common disk workflows,
not as a complete one-to-one replacement for every native VDDK capability.

Areas that would improve parity:

* implement ``createChild()``
* implement ``clone(...)``
* implement ``attach()``
* add richer authentication options
* expose connection introspection helpers
* expose progress callbacks cleanly
* expand returned metadata from native info structures
