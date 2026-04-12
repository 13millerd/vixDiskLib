import pytest


vixDiskBase = pytest.importorskip("vixDiskLib.vixDiskBase", reason="native extension is not built")


def test_run_read_workload_is_exposed():
    assert hasattr(vixDiskBase.VixDiskBase, "run_read_workload")
