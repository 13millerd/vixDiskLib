"""
Remote integration tests.

These tests are intentionally opt-in. They require a live ESXi/vCenter target
plus VDDK runtime libraries on the test host.
"""

import atexit
import os
import os.path
import shutil
import ssl
import unittest


def _truthy(value):
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _get_env(name):
    value = os.environ.get(name)
    if value is None:
        return None
    value = value.strip()
    return value or None


REMOTE_HOST = _get_env("VIXDISKLIB_REMOTE_HOST")
REMOTE_USERNAME = _get_env("VIXDISKLIB_REMOTE_USERNAME")
REMOTE_PASSWORD = _get_env("VIXDISKLIB_REMOTE_PASSWORD")
REMOTE_VMXSPEC = _get_env("VIXDISKLIB_REMOTE_VMXSPEC")
REMOTE_VM_NAME = _get_env("VIXDISKLIB_REMOTE_VM")
REMOTE_TARGET_PATH = _get_env("VIXDISKLIB_REMOTE_TARGET_PATH")
REMOTE_VALIDATE_SSL = _truthy(os.environ.get("VIXDISKLIB_REMOTE_VALIDATE_SSL", "0"))


def _base_skip_reason():
    missing = [
        name
        for name, value in [
            ("VIXDISKLIB_REMOTE_HOST", REMOTE_HOST),
            ("VIXDISKLIB_REMOTE_USERNAME", REMOTE_USERNAME),
            ("VIXDISKLIB_REMOTE_PASSWORD", REMOTE_PASSWORD),
        ]
        if not value
    ]
    if missing:
        return "missing remote test settings: %s" % ", ".join(missing)

    if REMOTE_VMXSPEC and REMOTE_TARGET_PATH:
        return None

    if not REMOTE_VM_NAME:
        return (
            "set VIXDISKLIB_REMOTE_VMXSPEC and VIXDISKLIB_REMOTE_TARGET_PATH, "
            "or set VIXDISKLIB_REMOTE_VM and install pyVmomi for discovery"
        )

    try:
        import pyVim  # noqa: F401
        import pyVmomi  # noqa: F401
    except ImportError:
        return (
            "pyVmomi is required when using VIXDISKLIB_REMOTE_VM discovery; "
            "alternatively set VIXDISKLIB_REMOTE_VMXSPEC and "
            "VIXDISKLIB_REMOTE_TARGET_PATH explicitly"
        )

    return None


REMOTE_SKIP_REASON = _base_skip_reason()
REMOTE_READY = REMOTE_SKIP_REASON is None


def _connect_vsphere():
    from pyVim.connect import Disconnect, SmartConnect

    kwargs = {
        "host": REMOTE_HOST,
        "user": REMOTE_USERNAME,
        "pwd": REMOTE_PASSWORD,
    }
    if not REMOTE_VALIDATE_SSL:
        kwargs["sslContext"] = ssl._create_unverified_context()

    service_instance = SmartConnect(**kwargs)
    atexit.register(Disconnect, service_instance)
    return service_instance


def _find_vm_by_name(content, name):
    from pyVmomi import vim

    view = content.viewManager.CreateContainerView(
        content.rootFolder,
        [vim.VirtualMachine],
        True,
    )
    try:
        for vm in view.view:
            if vm.name == name:
                return vm
    finally:
        view.Destroy()
    return None


@unittest.skipUnless(REMOTE_READY, REMOTE_SKIP_REASON or "remote integration is not configured")
class TestRemoteCreate(unittest.TestCase):

    def setUp(self):
        from vixDiskLib import VixCredentials, VixDisk
        from .utils import libdir, make_test_workspace, setupConfigs

        self.test_dir = make_test_workspace()
        self.local_stage_disk = os.path.join(self.test_dir, "test.vmdk")
        self.block_size = 1024
        self.test_disk_blocks = 256000  # 250MB
        self.libdir = libdir
        self.vixconfig = setupConfigs(workdir=self.test_dir)
        self.service_instance = None
        self.vm = None

        vmxspec = REMOTE_VMXSPEC

        if REMOTE_VM_NAME:
            self.service_instance = _connect_vsphere()
            content = self.service_instance.RetrieveContent()
            self.vm = _find_vm_by_name(content, REMOTE_VM_NAME)
            if self.vm is None:
                self.fail("Unable to find VM named %s" % REMOTE_VM_NAME)

            if vmxspec is None:
                vmxspec = self.vm._moId

        if vmxspec is None:
            self.fail("Missing remote VM reference")

        creds = VixCredentials(
            vmxSpec=vmxspec,
            host=REMOTE_HOST,
            username=REMOTE_USERNAME,
            password=REMOTE_PASSWORD,
        )

        self.disk = VixDisk(creds, libdir=self.libdir, config=self.vixconfig)
        self.disk.connect(readonly=False)

    def tearDown(self):
        from .utils import cleanup_local_disk

        if getattr(self, "disk", None) is not None and getattr(self.disk, "connected", False):
            self.disk.disconnect()
        cleanup_local_disk(self.local_stage_disk)
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def testCreate(self):
        from .utils import create_remote_disk

        if REMOTE_TARGET_PATH:
            remote_path = REMOTE_TARGET_PATH
            create_remote_disk(
                self.vm,
                self.disk,
                name=os.path.basename(remote_path),
                blocks=self.test_disk_blocks,
                blocksize=self.block_size,
                local_workdir=self.test_dir,
                remote_path=remote_path,
            )
        else:
            create_remote_disk(
                self.vm,
                self.disk,
                blocks=self.test_disk_blocks,
                blocksize=self.block_size,
                local_workdir=self.test_dir,
            )
            remote_path = None

        if self.vm is None:
            self.skipTest(
                "remote disk creation exercised successfully; size verification "
                "requires pyVmomi VM discovery"
            )

        size = self.test_disk_blocks * self.block_size
        remote_size = 0
        target_name = "test.vmdk" if remote_path is None else os.path.basename(remote_path)
        for file_info in self.vm.layoutEx.file:
            if file_info.type == "diskExtent" and target_name in file_info.name:
                remote_size = file_info.size

        self.assertAlmostEqual(
            remote_size,
            size,
            msg="Remote file size did not match the requested size",
            delta=size * 0.001,
        )
