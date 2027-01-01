"""Read a single bounded multipart torrent upload and release its spool file."""

from fastapi import HTTPException, Request
from python_multipart.exceptions import MultipartParseError
from python_multipart.multipart import parse_options_header
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

FILE_LIMIT = 10 * 1024 * 1024
REQUEST_LIMIT = FILE_LIMIT + 64 * 1024
FILE_TOO_LARGE = "Choose a .torrent file of 10 MiB or less."
INVALID_FILE = "Choose a valid, non-empty .torrent file."


class UploadLimitExceeded(MultiPartException):
    pass


async def upload_chunks(request):
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > REQUEST_LIMIT:
            raise UploadLimitExceeded(FILE_TOO_LARGE)
        yield chunk


class TorrentMultipartParser(MultiPartParser):
    complete = False

    def on_end(self):
        self.complete = True

    async def parse(self):
        try:
            form = await super().parse()
            if not self.complete:
                raise MultiPartException("Incomplete multipart upload.")
            return form
        except BaseException:
            # Starlette closes these on MultiPartException. Also cover malformed
            # parser input and disconnects while a file is being received.
            for file in self._files_to_close_on_error:
                file.close()
            raise


async def torrent_upload(request: Request) -> tuple[bytes, str | None]:
    content_type, _ = parse_options_header(request.headers.get("content-type", ""))
    if content_type != b"multipart/form-data":
        raise HTTPException(422, INVALID_FILE)
    parser = TorrentMultipartParser(request.headers, upload_chunks(request),
                                    max_files=1, max_fields=1, max_part_size=4096)
    try:
        form = await parser.parse()
    except UploadLimitExceeded:
        raise HTTPException(413, FILE_TOO_LARGE) from None
    except (MultiPartException, MultipartParseError):
        raise HTTPException(422, INVALID_FILE) from None
    try:
        file = form.get("file")
        category = form.get("category")
        if (not isinstance(file, UploadFile) or not (file.filename or "").lower().endswith(".torrent")
                or set(form) - {"file", "category"} or (category is not None and not isinstance(category, str))):
            raise HTTPException(422, INVALID_FILE)
        data = await file.read(FILE_LIMIT + 1)
        if len(data) > FILE_LIMIT:
            raise HTTPException(413, FILE_TOO_LARGE)
        return data, category or None
    finally:
        await form.close()
