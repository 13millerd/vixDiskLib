import os

from vixDiskLib.runtime_config import resolve_runtime_paths


def test_resolve_runtime_paths_detects_linux_default():
    resolved = resolve_runtime_paths()
    assert resolved["libdir"] == "/usr/lib/vmware-vix-disklib/lib64"


def test_explicit_runtime_paths_override_defaults(tmp_path, monkeypatch):
    custom_libdir = tmp_path / "lib64"
    custom_libdir.mkdir()
    custom_config = tmp_path / "vix_disklib.cfg"
    custom_config.write_text("[vixDiskLib]\n")

    monkeypatch.setenv("VIXDISKLIB_LIBDIR", "/env/lib64")
    monkeypatch.setenv("VIXDISKLIB_CONFIG", "/env/vix_disklib.cfg")

    resolved = resolve_runtime_paths(
        libdir=str(custom_libdir),
        config=str(custom_config),
    )

    assert resolved["libdir"] == str(custom_libdir)
    assert resolved["config"] == str(custom_config)


def test_wrapper_config_supplies_runtime_paths(tmp_path, monkeypatch):
    wrapper_cfg = tmp_path / "vixdisklib.conf"
    wrapper_cfg.write_text(
        "[vixDiskLib]\n"
        "libdir = /config/lib64\n"
        "config = /config/vix_disklib.cfg\n"
    )

    monkeypatch.delenv("VIXDISKLIB_LIBDIR", raising=False)
    monkeypatch.delenv("VIXDISKLIB_CONFIG", raising=False)
    monkeypatch.setenv("VIXDISKLIB_WRAPPER_CONFIG", str(wrapper_cfg))

    resolved = resolve_runtime_paths()

    assert resolved["libdir"] == "/config/lib64"
    assert resolved["config"] == "/config/vix_disklib.cfg"
    assert resolved["wrapper_config"] == str(wrapper_cfg)
