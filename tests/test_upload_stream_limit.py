import io

from werkzeug.datastructures import FileStorage

from fast_app.utils.file_utils import FileStorageValidator


class Stream(io.BytesIO):
    def seek(self, offset: int, whence: int = 0) -> int:
        raise io.UnsupportedOperation("not seekable")


def test_upload_stops_at_first_excess_byte() -> None:
    validator = FileStorageValidator(max_size_mb=1, reject_mime_mismatch=False)
    limit = validator.max_size_bytes
    stream = Stream(b"x" * (limit * 2))
    valid, error, meta = validator.validate(FileStorage(stream, filename="file.txt"))
    assert not valid
    assert error == "File size exceeds 1 MB."
    assert stream.tell() == meta["size_bytes"] == limit + 1


def test_stream_exactly_at_limit_is_valid() -> None:
    validator = FileStorageValidator(max_size_mb=1, reject_mime_mismatch=False)
    stream = Stream(b"x" * validator.max_size_bytes)
    valid, error, meta = validator.validate(FileStorage(stream, filename="file.txt"))
    assert valid
    assert error is None
    assert meta["size_bytes"] == validator.max_size_bytes
