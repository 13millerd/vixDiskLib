'''
Created on Jul 21, 2011

@author: eplaster

Unittest utility methods
'''
import glob
import os
import os.path
import shutil
import tempfile

from vixDiskLib import VixDiskLib_CreateParams
from vixDiskLib.consts import VixDiskLibDiskType, VixDiskLibAdapterType, VixDiskLibHwVersion
from vixDiskLib.runtime_config import resolve_runtime_paths
import numpy as np

test_dir = os.path.abspath(os.path.dirname(__file__))
default_block_size = 1024
default_disk_blocks = 128  # 128 KiB with 1 KiB wrapper blocks
default_disk_path = os.path.join(test_dir, "test.vmdk")

resolved_runtime = resolve_runtime_paths()
libdir = resolved_runtime["libdir"]


def make_test_workspace():
    return tempfile.mkdtemp(prefix="vixdisklib-tests-")


def cleanup_local_disk(path):
    directory = os.path.dirname(path) or "."
    basename = os.path.basename(path)
    stem, _ = os.path.splitext(basename)

    for candidate in glob.glob(os.path.join(directory, stem + "*")):
        if os.path.isdir(candidate):
            shutil.rmtree(candidate, ignore_errors=True)
        else:
            try:
                os.unlink(candidate)
            except FileNotFoundError:
                pass


def setupConfigs(workdir=None):
    if workdir is None:
        workdir = test_dir

    vix_config = os.path.join(workdir, "vix_disklib.cfg")

    if not os.path.exists(vix_config):
        with open(os.path.join(test_dir, "vix_disklib.cfg.in"), encoding="utf-8") as handle:
            data = handle.read()
        data = data.replace("TRANSPORT_LOGLEVEL", "6")
        data = data.replace("NFC_LOGLEVEL", "4")
        data = data.replace("TEMP_DIR", workdir)
        with open(vix_config, "w", encoding="utf-8") as handle:
            handle.write(data)
    return vix_config


def get_connection(block_size=default_block_size, workdir=None):
    from vixDiskLib import VixDisk

    vix_config = setupConfigs(workdir=workdir)

    disk = VixDisk(libdir=libdir, config=vix_config, block_size=block_size)
    disk.connect(readonly=False)
    return disk

def create_local_disk(
            vix_disk=None,
            path = default_disk_path,
            disk_type=VixDiskLibDiskType['MONOLITHIC_SPARSE'], 
            adapter_type = VixDiskLibAdapterType['SCSI_LSILOGIC'], 
            hw_version = VixDiskLibHwVersion['WORKSTATION_6'],
            blocks = default_disk_blocks, blocksize = default_block_size, fill=True):
    
    if not vix_disk:
        vix_disk = get_connection(block_size=blocksize, workdir=os.path.dirname(path))

    cleanup_local_disk(path)
    
    params = VixDiskLib_CreateParams( disk_type = disk_type, adapter_type = adapter_type,
            hw_version = hw_version, blocks = blocks)
    
    vix_disk.create(path, params)
    vix_disk.open(path)
    
    if fill:
        # fill up a 1k block of data
        buffer = np.zeros(vix_disk.block_size, dtype=np.uint8)
        buffer.fill(42) # it's the answer
    
        for block in range(blocks):
            vix_disk.write(block, 1, buffer)
        
    vix_disk.close()
    return vix_disk

def create_remote_disk( vm, remote_disk, name="test.vmdk",
            disk_type=VixDiskLibDiskType['MONOLITHIC_SPARSE'],
            adapter_type = VixDiskLibAdapterType['SCSI_LSILOGIC'],
            hw_version = VixDiskLibHwVersion['CURRENT'],
            blocks = default_disk_blocks, blocksize = default_block_size, fill=True,
            local_workdir=None, remote_path=None):
    if local_workdir is None:
        local_workdir = test_dir

    path = remote_path
    if path is None:
        config_location = None
        disk_location = None

        # gather information
        for _file in vm.layoutEx.file:
            if _file.type == "config":
                config_location = _file.name[:_file.name.rfind('/')]
            if _file.type == "diskDescriptor":
                disk_location = _file.name[:_file.name.rfind('/')]
                break

        # check if we have a different data store for storing disks
        if disk_location:
            path = os.path.join(disk_location, name)
        else:
            path = os.path.join(config_location, name)
                
    params = VixDiskLib_CreateParams( 
            disk_type = disk_type, adapter_type = adapter_type,
            hw_version = hw_version, blocks = blocks)
    
    print("path: %s" % path)
    print("params: %s" % params)
    local_path = os.path.join(local_workdir, name)
    cleanup_local_disk(local_path)
    print("local path: %s" % local_path)
    remote_disk.create(path, params, local_path=local_path)
    
    remote_disk.open(path)
    
    if fill:
        # fill up a 1k block of data
        buffer = np.zeros(remote_disk.block_size, dtype=np.uint8)
        buffer.fill(42) # it's the answer
        
        for block in range(blocks):
            remote_disk.write(block, 1, buffer)
            
    remote_disk.close()
    return remote_disk





