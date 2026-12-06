from inspect import Parameter, signature
from os import PathLike
from pathlib import Path

from dash import Dash

import dash_uploader_uppy5.settings as settings
from dash_uploader_uppy5.uploadhandler import UploadHandler
from dash_uploader_uppy5.utils import update_upload_uri


def _instantiate_handler(
    handler_cls: type[UploadHandler],
    folder: str | PathLike[str],
    use_upload_id: bool,
    preserve_last_modified: bool,
    preserve_relative_path: bool,
) -> UploadHandler:
    params = signature(handler_cls).parameters
    has_var_kw = any(p.kind is Parameter.VAR_KEYWORD for p in params.values())
    accepts_last_modified = has_var_kw or "preserve_last_modified" in params
    accepts_relative_path = has_var_kw or "preserve_relative_path" in params

    if accepts_last_modified and accepts_relative_path:
        return handler_cls(
            folder=folder,
            use_upload_id=use_upload_id,
            preserve_last_modified=preserve_last_modified,
            preserve_relative_path=preserve_relative_path,
        )
    if accepts_last_modified:
        instance = handler_cls(
            folder=folder,
            use_upload_id=use_upload_id,
            preserve_last_modified=preserve_last_modified,
        )
        instance.preserve_relative_path = preserve_relative_path
        return instance
    if accepts_relative_path:
        instance = handler_cls(
            folder=folder,
            use_upload_id=use_upload_id,
            preserve_relative_path=preserve_relative_path,
        )
        instance.preserve_last_modified = preserve_last_modified
        return instance

    instance = handler_cls(folder=folder, use_upload_id=use_upload_id)
    instance.preserve_last_modified = preserve_last_modified
    instance.preserve_relative_path = preserve_relative_path
    return instance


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
    handler_instance = _instantiate_handler(
        handler_cls=handler_cls,
        folder=folder,
        use_upload_id=use_upload_id,
        preserve_last_modified=preserve_last_modified,
        preserve_relative_path=preserve_relative_path,
    )

    app.server.add_url_rule(
        rule=upload_api,
        endpoint="dash_uploader_uppy5",
        view_func=handler_instance.upload,
        methods=["POST"],
    )
