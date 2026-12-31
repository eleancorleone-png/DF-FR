"""Filesystem and byte-lock port for the existing PFR synthetic journal."""

import errno
import os
import stat

WINDOWS = os.name == "nt"
if WINDOWS:
    import msvcrt
else:
    import fcntl


def _plain_windows_file(info):
    return not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT


def check_root(path, require):
    require(path.is_absolute() and path.parent.is_dir() and not path.parent.is_symlink(),
            "PRIVATE_ROOT")
    if WINDOWS:
        require(path.drive.upper() == "D:", "SYNTHETIC_D_DRIVE_REQUIRED")
        require(all(_plain_windows_file(parent.lstat()) for parent in path.parents),
                "REPARSE_POINT")
    else:
        require(stat.S_IMODE(path.parent.stat().st_mode) == 0o700, "PRIVATE_ROOT")


def check_file(path, require):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode), "PRIVATE_DB")
    if WINDOWS:
        require(_plain_windows_file(info) and info.st_nlink == 1, "PRIVATE_DB")
    else:
        require(stat.S_IMODE(info.st_mode) == 0o600, "PRIVATE_DB")


def open_exclusive(path):
    no_follow = 0 if WINDOWS else os.O_NOFOLLOW
    return os.open(path, os.O_CREAT | os.O_EXCL | os.O_RDWR | no_follow, 0o600)


def open_writer_lock(path, require):
    if WINDOWS:
        try:
            fd = open_exclusive(path)
        except FileExistsError:
            check_file(path, require)
            fd = os.open(path, os.O_RDWR | os.O_BINARY)
    else:
        fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode), "WRITER_LOCK_FILE")
        if WINDOWS:
            actual = path.lstat()
            require(_plain_windows_file(actual) and actual.st_nlink == 1
                    and os.path.samestat(info, actual), "WRITER_LOCK_FILE")
        else:
            require(stat.S_IMODE(info.st_mode) == 0o600, "WRITER_LOCK_FILE")
    except BaseException:
        os.close(fd)
        raise
    return fd


def acquire_writer_lock(fd):
    if not WINDOWS:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return
    os.lseek(fd, 0, os.SEEK_SET)
    try:
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    except OSError as error:
        if error.errno in (errno.EACCES, errno.EAGAIN):
            raise BlockingIOError(errno.EAGAIN, "WRITER_BUSY") from None
        raise


def release_writer_lock(fd):
    if WINDOWS:
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    else:
        fcntl.flock(fd, fcntl.LOCK_UN)
