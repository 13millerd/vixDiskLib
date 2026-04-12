__version__ = "0.3.0"
Version = __version__  # for backward compatibility

"""
This package wraps up the vix-disklib library from vmware, and creates binding for python.
"""


__licence__ = """
The MIT License

Copyright (c) 2006-2011 Scott Griffiths (scott@griffiths.name)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
"""

__author__ = "Eric Plaster"

__all__ = [
    'VixDiskLib_SectorSize', 'VixDiskLib_DefaultBlockSize', 'VixDiskLib_SectorsPerBlock',
    'VixDiskLibError', 'VixDiskUnimplemented', 'VixDiskLibAdapterType', 'VixDiskLibDiskType', 
    'VixDiskOpenFlags', 'VixDiskLibHwVersion', 'VixCredentials', 'VixDiskLibCreateParams',
    'VixDiskLib_CreateParams', 'VixDisk', 'resolve_runtime_paths',
    'VixDiskBase'
]

from .vixExceptions import VixDiskLibError, VixDiskUnimplemented
from .consts import VixDiskLibAdapterType, VixDiskLibDiskType, VixDiskOpenFlags, VixDiskLibHwVersion
from .runtime_config import resolve_runtime_paths

# expose some of these to python
VixDiskLib_SectorSize           = 512
VixDiskLib_DefaultBlockSize     = 1024
VixDiskLib_SectorsPerBlock      = VixDiskLib_DefaultBlockSize // VixDiskLib_SectorSize

class VixCredentials(object):
    """ VixDiskLib Credentials to log into a vcenter or ESX server """
    def __init__(self, vmxSpec, host, username, password):
        self.vmxSpec = vmxSpec
        self.host = host
        self.username = username
        self.password = password

class VixDiskLib_CreateParams(object):
    """ Disk creation parameters """
    def __init__(self, disk_type, adapter_type, hw_version, blocks):
        self.disk_type = disk_type
        self.adapter_type = adapter_type
        self.hw_version = hw_version
        self.blocks = blocks

    def __str__(self):
        return "%d, %d, %d, %d" % (self.disk_type, self.adapter_type, self.hw_version, self.blocks)


# Backward-compatible alias for existing __all__ export.
VixDiskLibCreateParams = VixDiskLib_CreateParams


def __getattr__(name):
    if name == "VixBase":
        from .vixBase import VixBase as value
    elif name == "VixDiskBase":
        from .vixDiskBase import VixDiskBase as value
    elif name == "VixDisk":
        from .vixDisk import VixDisk as value
    else:
        raise AttributeError(name)

    globals()[name] = value
    return value

    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
