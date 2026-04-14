'''
Created on Jul 8, 2011

@author: eplaster
'''
import os.path
import shutil
import unittest

import vixDiskLib
from vixDiskLib.consts import VixDiskTransportModes
from vixDiskLib.vixExceptions import VixDiskLibError
from .utils import cleanup_local_disk, create_local_disk, get_connection, libdir, make_test_workspace, setupConfigs

class TestLocalDisk(unittest.TestCase):

    def setUp(self):
        self.test_dir = make_test_workspace()
        self.test_disk = os.path.join(self.test_dir, "test.vmdk")
        self.block_size = 1024
        self.test_disk_blocks = 128
        
        # open a local disk
        self.disk = get_connection(block_size=self.block_size, workdir=self.test_dir)

    def tearDown(self):
        if getattr(self.disk, "opened", False):
            self.disk.close()
        if getattr(self.disk, "connected", False):
            self.disk.disconnect()
        cleanup_local_disk(self.test_disk)
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def testAvailableModes(self):
        # we haven't opened a disk, so we must assert
        with self.assertRaises(VixDiskLibError):
            modes = self.disk.available_modes
            print(modes)
    
    def testAvailableModesAfterOpen(self):
        create_local_disk(self.disk, path=self.test_disk, blocks=self.test_disk_blocks)
        self.disk.open(self.test_disk)
        modes = self.disk.available_modes
        
        # as a minimum, we should have these modes available
        for mode in ['file', 'ndbssl', 'ndb']:
            self.assertIn('file', modes, 'Transport mode %s is not available' % mode)
        self.disk.close()
        
    def testGettingMode(self):
        # we haven't opened a disk, so we must assert
        with self.assertRaises(VixDiskLibError):
            mode = self.disk.transport_mode
            print(mode)
        
    def testGettingModeAfterOpen(self):
        create_local_disk(self.disk, path=self.test_disk, blocks=self.test_disk_blocks)
        self.disk.open(self.test_disk)
        
        mode = self.disk.transport_mode
        self.assertIn(mode, VixDiskTransportModes, "Unsupported mode: %s" % mode)
        self.disk.close()
        
    def testBlockSize(self):
        self.assertEqual(self.disk.block_size, self.block_size, 
                         "Block sizes didn't match: %d %d" % (self.block_size, self.disk.block_size))

    def testExportedDefaultBlockSizeMatchesConstructorDefault(self):
        disk = vixDiskLib.VixDisk(libdir=libdir, config=setupConfigs(workdir=self.test_dir))
        try:
            disk.connect(readonly=False)
            self.assertEqual(disk.block_size, vixDiskLib.VixDiskLib_DefaultBlockSize)
            self.assertEqual(disk.sectors_per_block, vixDiskLib.VixDiskLib_SectorsPerBlock)
        finally:
            if getattr(disk, "connected", False):
                disk.disconnect()

    def testChangingBlockSizeUpdatesDerivedValues(self):
        self.assertEqual(self.disk.sectors_per_block, 2)
        self.disk.block_size = 2048
        self.assertEqual(self.disk.block_size, 2048)
        self.assertEqual(self.disk.sectors_per_block, 4)

    def testCustomBlockSizeIsUsedByInfoAndWorkloadHelpers(self):
        self.disk.block_size = 2048
        create_local_disk(self.disk, path=self.test_disk, blocks=4, fill=True)
        self.disk.open(self.test_disk)
        try:
            info = self.disk.info()
            self.assertEqual(info["blocks"], 4)

            data = self.disk.read(0, 1)
            self.assertEqual(data.size, self.disk.block_size)

            stats = self.disk.run_read_workload(
                mode="sequential",
                duration_secs=0.02,
                nblocks=1,
                batch_size=4,
            )
            self.assertEqual(stats["mode"], "sequential")
            self.assertGreater(stats["operations"], 0)
            self.assertEqual(stats["bytes_read"] % self.disk.block_size, 0)
        finally:
            self.disk.close()
        
    def testCreate(self):
        create_local_disk(self.disk, path=self.test_disk, blocks=self.test_disk_blocks)
        
        print("file size: %d" % os.stat(self.test_disk).st_size)
        print("calculated size: %d" % (self.test_disk_blocks*self.block_size))
        
        # Hosted sparse disks can have descriptor/metadata overhead. The payload
        # should fit within the created file, but the file itself can be larger.
        size = self.test_disk_blocks*self.block_size
        actual_size = os.stat(self.test_disk).st_size
        self.assertGreaterEqual(actual_size, size,
                           "File size should be at least the requested payload size")
        self.assertLess(actual_size, size * 4,
                        "Hosted sparse disk overhead was unexpectedly large")

    def testRunReadWorkload(self):
        create_local_disk(self.disk, path=self.test_disk, blocks=self.test_disk_blocks)
        self.disk.open(self.test_disk)

        stats = self.disk.run_read_workload(
            mode="random",
            duration_secs=0.05,
            nblocks=1,
            seed=1234,
            batch_size=8,
        )

        self.assertEqual(stats["mode"], "random")
        self.assertGreater(stats["operations"], 0)
        self.assertGreater(stats["bytes_read"], 0)
        self.assertGreater(stats["elapsed_secs"], 0.0)
        self.disk.close()
        

if __name__ == "__main__":
    #import sys;sys.argv = ['', 'Test.testDisk']
    unittest.main()
