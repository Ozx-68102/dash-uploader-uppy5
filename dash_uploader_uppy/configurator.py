from os import PathLike
from pathlib import Path

from dash import Dash

import dash_uploader_uppy.settings as settings
from dash_uploader_uppy.uploadhandler import UploadHandler
from dash_uploader_uppy.utils import update_upload_uri


def configurator(
    app: Dash,
    folder: str | PathLike[str],
    use_upload_id: bool = True,
    upload_api: str | None = None,
    upload_handler: type[UploadHandler] | None = None,
    preserve_last_modified: bool = True,
    preserve_relative_path: bool = True,
) -> None:
    settings.UPLOAD_FOLDER = Path(folder)
    settings.app = app

    if upload_api is None:
        upload_api = settings.upload_api
    else:
        settings.upload_api = upload_api

    settings.requests_pathname_prefix = app.config.get("requests_pathname_prefix", "/")
    settings.routes_pathname_prefix = app.config.get("routes_pathname_prefix", "/")

    upload_api = update_upload_uri(
        pathname_prefix=settings.routes_pathname_prefix, upload_api=upload_api
    )
    handler_cls = UploadHandler if upload_handler is None else upload_handler
    handler_instance = handler_cls(
        folder=folder,
        use_upload_id=use_upload_id,
        preserve_last_modified=preserve_last_modified,
        preserve_relative_path=preserve_relative_path,
    )

    app.server.add_url_rule(
        rule=upload_api,
        endpoint="dash_uploader_uppy",
        view_func=handler_instance.upload,
        methods=["POST"],
    )
