from memvault.cli import main


def run(capsys, *argv):
    code = main(list(argv))
    out, err = capsys.readouterr()
    return code, out, err


def test_end_to_end(tmp_path, capsys):
    v = str(tmp_path / "v")
    assert run(capsys, "--vault", v, "init")[0] == 0
    assert run(capsys, "--vault", v, "add", "weeknight-dal", "-d", "Red lentil dal in 25 minutes",
               "-t", "howto", "--tag", "cooking", "--body", "Bloom cumin in ghee first.")[0] == 0
    assert run(capsys, "--vault", v, "add", "pantry-staples", "-d", "Spices and dry goods to keep stocked",
               "--body", "Cumin, mustard seed, red lentils.")[0] == 0
    code, out, _ = run(capsys, "--vault", v, "link", "weeknight-dal", "pantry-staples")
    assert code == 0 and "linked" in out
    code, out, _ = run(capsys, "--vault", v, "backlinks", "pantry-staples")
    assert out.split() == ["weeknight-dal"]
    code, out, _ = run(capsys, "--vault", v, "search", "lentil")
    assert code == 0 and "weeknight-dal" in out
    code, out, err = run(capsys, "--vault", v, "lint")
    assert code == 0, out
    assert "0 issue(s)" in err


def test_errors_are_short_messages(tmp_path, capsys):
    v = str(tmp_path / "v")
    run(capsys, "--vault", v, "init")
    code, _, err = run(capsys, "--vault", v, "add", "Bad Name", "-d", "x", "--body", "")
    assert code == 2 and "bad note name" in err
    code, _, err = run(capsys, "--vault", v, "link", "ghost", "other")
    assert code == 2 and "no note named 'ghost'" in err
    code, _, err = run(capsys, "--vault", v, "search", "nothing")
    assert code == 1 and "no matches" in err
