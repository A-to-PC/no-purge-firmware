"""Creator 5 print-file metadata tests."""

import importlib.util

import pytest

from lib.paths import ROOT


MODULE = (ROOT / "pkgs" / "klipper" / "payload" / "klipper" /
          "klippy" / "extras" / "ff_print.py")


def _load_module():
    spec = importlib.util.spec_from_file_location("ff_print_test", MODULE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_automatic_prime_tower_brim_is_resolved_from_moves(tmp_path):
    gcode = tmp_path / "automatic-brim.gcode"
    gcode.write_text(
        """T0
;TYPE:Prime tower
G1 X9.645 Y195.626
G1 X37.645
G1 Y222.646
G1 X9.645
G1 Y195.626
; WIPE_TOWER_BRIM_START
G1 X9.199 Y195.180
G1 X38.091
G1 Y223.092
G1 X7.413 Y193.394
G1 X39.877
G1 Y224.878
G1 X7.413
G1 Y193.394
; WIPE_TOWER_BRIM_END
; wipe_tower_x = 16.4744
; wipe_tower_y = 221.74
; prime_tower_width = 28
; prime_tower_brim_width = -1
; wipe_tower_rotation_angle = 0
""",
        encoding="utf-8")

    metadata = _load_module()._parse_metadata(str(gcode))

    assert metadata["prime_tower_brim"] == pytest.approx(2.232)
    assert metadata["prime_tower_outer_min_x"] == pytest.approx(7.413)
    assert metadata["prime_tower_outer_max_x"] == pytest.approx(39.877)
    assert metadata["prime_tower_outer_min_y"] == pytest.approx(193.394)
    assert metadata["prime_tower_outer_max_y"] == pytest.approx(224.878)


def _make_3mf(path, plate_gcode="M140 S60\nM104 S210\nT0\n;HEIGHT:0.2\nG1 X1\n",
              extra_plates=None, include_gcode=True):
    """Build a minimal OrcaSlicer-style .3mf (a ZIP with the plate g-code
    under Metadata/)."""
    import zipfile
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("3D/3dmodel.model", "<model/>")
        archive.writestr("Metadata/plate_1.png", b"\x89PNG")
        archive.writestr("Metadata/project_settings.config", "{}")
        if include_gcode:
            archive.writestr("Metadata/plate_1.gcode", plate_gcode)
            archive.writestr("Metadata/plate_1.gcode.md5", "deadbeef")
        for name, body in (extra_plates or {}).items():
            archive.writestr("Metadata/%s" % name, body)


def test_unwrap_3mf_extracts_plate_gcode(tmp_path):
    module = _load_module()
    src = tmp_path / "temperature_tower_PLA_55m52s.gcode.3mf"
    _make_3mf(str(src))

    out = module._unwrap_3mf(str(src))

    assert out == str(tmp_path / "temperature_tower_PLA_55m52s.gcode")
    assert "T0" in (tmp_path / "temperature_tower_PLA_55m52s.gcode").read_text()
    # The extracted plain g-code parses as real metadata.
    metadata = module._parse_metadata(out)
    assert metadata["bed"] == 60
    assert metadata["nozzle"] == 210
    assert metadata["tool"] == 0


def test_unwrap_3mf_passes_plain_gcode_through(tmp_path):
    module = _load_module()
    plain = tmp_path / "already.gcode"
    plain.write_text("T0\n")
    assert module._unwrap_3mf(str(plain)) == str(plain)


def test_unwrap_3mf_without_gcode_returns_none(tmp_path):
    module = _load_module()
    src = tmp_path / "project.3mf"
    _make_3mf(str(src), include_gcode=False)
    assert module._unwrap_3mf(str(src)) is None


def test_unwrap_3mf_reuses_up_to_date_extraction(tmp_path):
    module = _load_module()
    src = tmp_path / "x.gcode.3mf"
    _make_3mf(str(src))
    first = module._unwrap_3mf(str(src))
    target = tmp_path / "x.gcode"
    target.write_text("; hand-edited, newer than the .3mf\nT1\n")
    # Second call must not clobber the newer extraction.
    assert module._unwrap_3mf(str(src)) == first
    assert "hand-edited" in target.read_text()


def test_unwrap_3mf_bare_suffix_names_gcode(tmp_path):
    module = _load_module()
    src = tmp_path / "model.3mf"
    _make_3mf(str(src))
    out = module._unwrap_3mf(str(src))
    assert out == str(tmp_path / "model.gcode")
