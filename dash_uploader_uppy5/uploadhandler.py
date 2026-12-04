import logging
import re
import traceback
from os import PathLike
from pathlib import Path, PurePath
from uuid import uuid4

from flask import Response, abort, jsonify, request
from werkzeug.datastructures import FileStorage

logger = logging.getLogger(__name__)


class UploadHandler:
    def __init__(self, folder: str | PathLike[str], use_upload_id: bool = True) -> None:
        self.folder = Path(folder)
        self.use_upload_id = use_upload_id

    def get_secure_filename(self, filename: str | None) -> str:
        random_name = f"invalid_filename_{uuid4().hex[:10]}"
        if filename is None:
            return random_name

        name = PurePath(filename).name
        name = re.sub(r'[\\/:*?"<>|]', "_", name).strip().strip(".")
        return name if name else random_name

    def resolve_upload_path(self, upload_id: str) -> str:
        if self.use_upload_id and upload_id:
            return str(self.folder / upload_id)

        return str(self.folder)

    def save_file(self, file: FileStorage, target: str | PathLike[str]) -> str:
        filename = self.get_secure_filename(file.filename)
        file.save(Path(target) / filename)
        return filename

    def upload(self) -> Response:
        if "file" not in request.files:
            return abort(400, "No file part")

        file = request.files["file"]
        if file.filename == "":
            return abort(400, "No selected file")

        raw_upload_id = request.form.get("uploadId")
        upload_id = self.get_secure_filename(raw_upload_id) if raw_upload_id else ""
        target = self.resolve_upload_path(upload_id=upload_id)
        Path(target).mkdir(parents=True, exist_ok=True)

        try:
            saved_filename = self.save_file(file=file, target=target)
        except Exception as e:
            logger.error(traceback.format_exc())
            return abort(500, str(e))

        saved_upload_id = upload_id if self.use_upload_id else ""
        return jsonify({"status": "ok", "filename": saved_filename, "upload_id": saved_upload_id})
