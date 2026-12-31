import pytest

from pkgsentinel.cli import main


@pytest.mark.parametrize("target", ["missing.tgz", "broken.tgz"])
def test_unreadable_target_exits_2_with_a_message(tmp_path, capsys, target):
    (tmp_path / "broken.tgz").write_bytes(b"not an archive")
    with pytest.raises(SystemExit) as exit_info:
        main(["scan", str(tmp_path / target)])
    assert exit_info.value.code == 2
    assert "cannot scan" in capsys.readouterr().err
