import logging
import os
import re
import traceback
from os import PathLike
from pathlib import Path, PurePath
from uuid import uuid4

from flask import Response, abort, jsonify, request
from werkzeug.datastructures import FileStorage

logger = logging.getLogger(__name__)

# Upper bound for client-reported File.lastModified: 9999-12-31T23:59:59.999Z in milliseconds.
_MAX_LAST_MODIFIED_MS = 253_402_300_799_999
_MAX_RELATIVE_PATH_LEN = 4096
_MAX_RELATIVE_PATH_DEPTH = 64
_WINDOWS_DRIVE_RE = re.compile(r"^[A-Za-z]:$")


def _sanitize_name(name: str) -> str:
    name = PurePath(name).name
    return re.sub(r'[\\/:*?"<>|]', "_", name).strip().strip(".")


class UploadHandler:
    def __init__(
        self,
        folder: str | PathLike[str],
        use_upload_id: bool = True,
        preserve_last_modified: bool = True,
        preserve_relative_path: bool = True,
    ) -> None:
        self.folder = Path(folder)
        self.use_upload_id = use_upload_id
        self.preserve_last_modified = preserve_last_modified
        self.preserve_relative_path = preserve_relative_path

    def get_secure_filename(self, filename: str | None) -> str:
        random_name = f"invalid_filename_{uuid4().hex[:10]}"
        if filename is None:
            return random_name

        return _sanitize_name(filename) or random_name

    def resolve_upload_path(self, upload_id: str) -> str:
        if self.use_upload_id and upload_id:
            return str(self.folder / upload_id)

        return str(self.folder)

    def save_file(self, file: FileStorage, target: str | PathLike[str]) -> str:
        filename = self.get_secure_filename(file.filename)
        file.save(Path(target) / filename)
        return filename

    def resolve_relative_dir_parts(self, raw_value: str | None) -> list[str]:
        if (
            not raw_value
            or raw_value in {"null", "undefined"}
            or len(raw_value) > _MAX_RELATIVE_PATH_LEN
            or any(ord(ch) < 32 for ch in raw_value)
        ):
            return []

        normalized = raw_value.replace("\\", "/")
        if normalized.startswith("//"):
            return []
        if normalized.startswith("/"):
            normalized = normalized[1:]

        parts = normalized.split("/")
        if (
            len(parts) < 2
            or len(parts) > _MAX_RELATIVE_PATH_DEPTH
            or any(part in {"", ".", ".."} for part in parts)
            or _WINDOWS_DRIVE_RE.match(parts[0])
        ):
            return []

        # A folder name that sanitizes to nothing becomes "_" rather than a random name, so all
        # files from that folder still land in the same directory.
        return [_sanitize_name(part) or "_" for part in parts[:-1]]

    def parse_last_modified_ms(self, raw_value: str | None) -> int | None:
        if not raw_value or len(raw_value) > 32 or not raw_value.isascii():
            return None

        try:
            ms = int(raw_value, 10)
        except ValueError:
            return None

        if ms < 0 or ms > _MAX_LAST_MODIFIED_MS:
            return None

        return ms

    def apply_last_modified(self, path: Path, raw_value: str | None) -> None:
        ms = self.parse_last_modified_ms(raw_value)
        if ms is None:
            return

        mtime_ns = ms * 1_000_000
        try:
            atime_ns = path.stat().st_atime_ns
            os.utime(path, ns=(atime_ns, mtime_ns))
        except (OSError, OverflowError, ValueError) as e:
            logger.warning("Failed to set mtime on %s: %s", path, e)

    def upload(self) -> Response:
        if "file" not in request.files:
            return abort(400, "No file part")

        file = request.files["file"]
        if file.filename == "":
            return abort(400, "No selected file")

        raw_upload_id = request.form.get("uploadId")
        upload_id = self.get_secure_filename(raw_upload_id) if raw_upload_id else ""
        target = self.resolve_upload_path(upload_id=upload_id)
        base_target = Path(target).resolve()
        base_target.mkdir(parents=True, exist_ok=True)

        dir_parts = (
            self.resolve_relative_dir_parts(request.form.get("relativePath"))
            if self.preserve_relative_path
            else []
        )
        save_dir = (base_target / Path(*dir_parts)).resolve() if dir_parts else base_target
        if not save_dir.is_relative_to(base_target):
            save_dir = base_target
            dir_parts = []
        elif dir_parts:
            save_dir.mkdir(parents=True, exist_ok=True)

        try:
            leaf_filename = self.save_file(file=file, target=save_dir)
        except Exception as e:
            logger.error(traceback.format_exc())
            return abort(500, str(e))

        saved_disk_path = save_dir / leaf_filename
        if self.preserve_last_modified:
            self.apply_last_modified(
                saved_disk_path,
                request.form.get("lastModified"),
            )

        saved_filename = Path(*dir_parts, leaf_filename).as_posix() if dir_parts else leaf_filename
        saved_upload_id = upload_id if self.use_upload_id else ""
        return jsonify({"status": "ok", "filename": saved_filename, "upload_id": saved_upload_id})
