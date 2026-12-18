from datetime import datetime, timedelta
import os
import pytest
import tarfile
import tempfile
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from clipped.utils import paths
from clipped.utils.paths import (
    append_basename,
    create_tarfile_from_path,
    delete_old_files,
    get_files_by_paths,
    get_files_in_path_context,
    untar_file,
)


@pytest.mark.parametrize("dereference", [False, True])
@pytest.mark.parametrize("recursive", [False, True])
def test_create_tarfile_symlink_options(tmp_path, dereference, recursive):
    source = tmp_path / "source"
    source.mkdir()
    (source / "content.txt").write_text("content")
    directory_link = tmp_path / "directory-link"
    directory_link.symlink_to("source", target_is_directory=True)
    file_link = tmp_path / "file-link"
    file_link.symlink_to("source/content.txt")

    with create_tarfile_from_path(
        [str(source), str(directory_link), str(file_link)],
        "symlink-options",
        relative_to=str(tmp_path),
        dereference=dereference,
        recursive=recursive,
    ) as filename:
        with tarfile.open(filename) as archive:
            expected = {"source", "directory-link", "file-link"}
            if recursive:
                expected.add("source/content.txt")
                if dereference:
                    expected.add("directory-link/content.txt")
            assert set(archive.getnames()) == expected
            assert archive.getmember("directory-link").isdir() == dereference
            assert archive.getmember("file-link").isfile() == dereference
            if dereference:
                assert archive.extractfile("file-link").read() == b"content"
            else:
                assert archive.getmember("directory-link").issym()
                assert archive.getmember("file-link").linkname == "source/content.txt"


def test_create_tarfile_symlink_defaults(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "content.txt").write_text("content")
    link = tmp_path / "link"
    link.symlink_to("source", target_is_directory=True)

    with create_tarfile_from_path(
        [str(source), str(link)], "symlink-defaults", relative_to=str(tmp_path)
    ) as filename:
        with tarfile.open(filename) as archive:
            assert set(archive.getnames()) == {"source", "source/content.txt", "link"}
            assert archive.getmember("link").issym()


def test_untar_file_uses_backported_data_filter(tmp_path, monkeypatch):
    filename = tmp_path / "archive.tar.gz"
    with tarfile.open(filename, "w:gz") as archive:
        archive.addfile(tarfile.TarInfo("file.txt"))

    # A newer interpreter's default filter can hide a missing explicit filter.
    runtime = SimpleNamespace(version_info=(3, 11, 18))
    backport = SimpleNamespace(open=tarfile.open, data_filter=object())
    monkeypatch.setattr(paths, "sys", runtime, raising=False)
    monkeypatch.setattr(paths, "tarfile", backport)
    with patch.object(tarfile.TarFile, "extractall") as extractall:
        untar_file(str(filename))
    assert extractall.call_args.kwargs.get("filter") == "data"


@pytest.mark.parametrize("absolute", [True, False], ids=["absolute", "relative"])
@pytest.mark.parametrize(
    "kind", [tarfile.SYMTYPE, tarfile.LNKTYPE], ids=["symlink", "hardlink"]
)
def test_untar_file_rejects_outside_links(tmp_path, absolute, kind):
    destination = tmp_path / "archive"
    outside = tmp_path / "outside"
    outside.mkdir()
    sentinel = outside / "file.txt"
    sentinel.write_text("unchanged")
    target = outside if kind == tarfile.SYMTYPE else sentinel

    filename = tmp_path / "archive.tar.gz"
    with tarfile.open(filename, "w:gz") as archive:
        link = tarfile.TarInfo("link")
        link.type = kind
        link.linkname = (
            str(target) if absolute else os.path.relpath(target, destination)
        )
        archive.addfile(link)
        if link.issym():
            archive.addfile(tarfile.TarInfo("link/file.txt"))

    with pytest.raises(getattr(tarfile, "FilterError", ValueError)):
        untar_file(str(filename), extract_path=str(destination), use_filepath=False)
    assert sentinel.read_text() == "unchanged"
    assert not os.path.lexists(destination / "link")


@pytest.mark.skipif(not hasattr(tarfile, "data_filter"), reason="Requires data filter")
def test_untar_file_allows_internal_symlink(tmp_path):
    filename = tmp_path / "archive.tar.gz"
    with tarfile.open(filename, "w:gz") as archive:
        archive.addfile(tarfile.TarInfo("content.txt"))
        link = tarfile.TarInfo("link")
        link.type = tarfile.SYMTYPE
        link.linkname = "content.txt"
        archive.addfile(link)

    untar_file(str(filename))
    extracted = tmp_path / "archive"
    assert (extracted / "link").is_symlink()
    assert (extracted / "link").samefile(extracted / "content.txt")


@pytest.mark.parametrize(
    "kind",
    [tarfile.SYMTYPE, tarfile.LNKTYPE, tarfile.FIFOTYPE],
    ids=["symlink", "hardlink", "fifo"],
)
def test_untar_file_rejects_unsafe_types_without_filter(tmp_path, monkeypatch, kind):
    filename = tmp_path / "archive.tar.gz"
    with tarfile.open(filename, "w:gz") as archive:
        archive.addfile(tarfile.TarInfo("content.txt"))
        member = tarfile.TarInfo("special")
        member.type = kind
        if member.issym() or member.islnk():
            member.linkname = "content.txt"
        archive.addfile(member)

    monkeypatch.setattr(paths, "tarfile", SimpleNamespace(open=tarfile.open))
    with patch.object(tarfile.TarFile, "extractall") as extractall:
        with pytest.raises(ValueError):
            untar_file(str(filename))
        extractall.assert_not_called()


def test_untar_file_allows_files_and_directories_without_filter(tmp_path, monkeypatch):
    filename = tmp_path / "archive.tar.gz"
    with tarfile.open(filename, "w:gz") as archive:
        directory = tarfile.TarInfo("folder")
        directory.type = tarfile.DIRTYPE
        directory.mode = 0o755
        archive.addfile(directory)
        archive.addfile(tarfile.TarInfo("folder/file.txt"))

    monkeypatch.setattr(paths, "tarfile", SimpleNamespace(open=tarfile.open))
    untar_file(str(filename))
    assert (tmp_path / "archive" / "folder" / "file.txt").is_file()


class TestFiles(TestCase):
    def test_create_tarfile_from_path(self):
        files = ["tests/__init__.py"]
        with create_tarfile_from_path(files, "project_name") as tar_file_name:
            assert os.path.exists(tar_file_name)
            with tarfile.open(tar_file_name) as tf:
                members = tf.getmembers()
                assert set([m.name for m in members]) == set(files)
        assert not os.path.exists(tar_file_name)

    def test_get_files_in_path_context_raises(self):
        filepaths = ["tests/__init__.py"]
        with get_files_by_paths("repo", filepaths) as (files, files_size):
            assert len(filepaths) == len(files)

    def test_append_basename(self):
        assert append_basename("foo", "bar") == "foo/bar"
        assert append_basename("foo", "moo/bar") == "foo/bar"
        assert append_basename("/foo", "bar") == "/foo/bar"
        assert append_basename("/foo/moo", "bar") == "/foo/moo/bar"
        assert append_basename("/foo/moo", "boo/bar.txt") == "/foo/moo/bar.txt"

    def test_get_files_in_path_context(self):
        dirname = tempfile.mkdtemp()
        fpath1 = dirname + "/test1.txt"
        with open(fpath1, "w") as f:
            f.write("data1")

        fpath2 = dirname + "/test2.txt"
        with open(fpath2, "w") as f:
            f.write("data2")

        dirname2 = tempfile.mkdtemp(prefix=dirname + "/")
        fpath3 = dirname2 + "/test3.txt"
        with open(fpath3, "w") as f:
            f.write("data3")

        dirname3 = tempfile.mkdtemp(prefix=dirname + "/")
        fpath4 = dirname3 + "/test4.txt"
        with open(fpath4, "w") as f:
            f.write("data1")

        fpath5 = dirname3 + "/test5.txt"
        with open(fpath5, "w") as f:
            f.write("data2")

        dirname4 = tempfile.mkdtemp(prefix=dirname3 + "/")
        fpath6 = dirname4 + "/test6.txt"
        with open(fpath6, "w") as f:
            f.write("data3")

        with get_files_in_path_context(dirname) as files:
            assert len(files) == 6
            assert set(files) == {fpath1, fpath2, fpath3, fpath4, fpath5, fpath6}

        with get_files_in_path_context(
            dirname, exclude=[dirname3.split("/")[-1]]
        ) as files:
            assert len(files) == 3
            assert set(files) == {fpath1, fpath2, fpath3}

    def test_untar_file_safe(self):
        dirname = tempfile.mkdtemp()
        filepath = os.path.join(dirname, "safe.tar.gz")
        with tarfile.open(filepath, "w:gz") as tar:
            data = b"hello"
            info = tarfile.TarInfo(name="subdir/file.txt")
            info.size = len(data)
            tar.addfile(info, fileobj=__import__("io").BytesIO(data))
        result = untar_file(filepath, extract_path=dirname, use_filepath=False)
        assert os.path.isfile(os.path.join(dirname, "subdir", "file.txt"))
        assert (
            open(os.path.join(dirname, "subdir", "file.txt"), "rb").read() == b"hello"
        )
        assert result == dirname

    def test_untar_file_blocks_traversal(self):
        dirname = tempfile.mkdtemp()
        filepath = os.path.join(dirname, "evil.tar.gz")
        with tarfile.open(filepath, "w:gz") as tar:
            data = b"pwned"
            info = tarfile.TarInfo(name="../../../../../../tmp/pwned.txt")
            info.size = len(data)
            tar.addfile(info, fileobj=__import__("io").BytesIO(data))
        with self.assertRaises(ValueError) as ctx:
            untar_file(filepath, extract_path=dirname, use_filepath=False)
        assert "outside the destination" in str(ctx.exception)
        assert not os.path.exists("/tmp/pwned.txt")

    def test_untar_file_blocks_absolute_path(self):
        dirname = tempfile.mkdtemp()
        filepath = os.path.join(dirname, "abs.tar.gz")
        with tarfile.open(filepath, "w:gz") as tar:
            data = b"pwned"
            info = tarfile.TarInfo(name="/tmp/abs_pwned.txt")
            info.size = len(data)
            tar.addfile(info, fileobj=__import__("io").BytesIO(data))
        with self.assertRaises(ValueError) as ctx:
            untar_file(filepath, extract_path=dirname, use_filepath=False)
        assert "outside the destination" in str(ctx.exception)
        assert not os.path.exists("/tmp/abs_pwned.txt")

    def test_delete_files_older_than(self):
        dirname = tempfile.mkdtemp()
        fpath1 = dirname + "/test1.txt"
        with open(fpath1, "w") as f:
            f.write("data1")
        os.utime(
            fpath1,
            (
                (datetime.now() - timedelta(hours=5)).timestamp(),
                (datetime.now() - timedelta(hours=5)).timestamp(),
            ),
        )

        fpath2 = dirname + "/test2.txt"
        with open(fpath2, "w") as f:
            f.write("data2")
        os.utime(
            fpath2,
            (
                (datetime.now() - timedelta(hours=1)).timestamp(),
                (datetime.now() - timedelta(hours=1)).timestamp(),
            ),
        )

        deleted_count, deleted_files = delete_old_files(dirname, 2)
        assert deleted_count == 1
        assert fpath1 in deleted_files
        assert not os.path.exists(fpath1)
        assert os.path.exists(fpath2)

    def test_delete_files_older_than_empty_dir(self):
        dirname = tempfile.mkdtemp()
        deleted_count, deleted_files = delete_old_files(dirname, 2)
        assert deleted_count == 0
        assert deleted_files == []

    def test_delete_files_older_than_no_deletion(self):
        dirname = tempfile.mkdtemp()
        fpath1 = dirname + "/test1.txt"
        with open(fpath1, "w") as f:
            f.write("data1")
        os.utime(
            fpath1,
            (
                (datetime.now() - timedelta(hours=1)).timestamp(),
                (datetime.now() - timedelta(hours=1)).timestamp(),
            ),
        )

        deleted_count, deleted_files = delete_old_files(dirname, 2)
        assert deleted_count == 0
        assert deleted_files == []
        assert os.path.exists(fpath1)
