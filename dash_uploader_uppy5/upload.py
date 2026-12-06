from inspect import Parameter, Signature
from typing import Literal, TypedDict, Unpack
from uuid import uuid4

from pydantic.fields import FieldInfo
from pydantic_core import PydanticUndefined

import dash_uploader_uppy5.settings as settings
from dash_uploader_uppy5.build.DashUploaderUppy5 import DashUploaderUppy5
from dash_uploader_uppy5.models import LocaleStringConfig, SizeConfig, UploadConfig
from dash_uploader_uppy5.utils import update_upload_uri

# Fields that require MB-to-bytes conversion (model stores bytes, API uses MB)
_SIZE_FIELDS_MB = {"max_file_size", "min_file_size", "max_total_file_size"}


class _UploadOptions(TypedDict, total=False):
    allow_multiple_upload_batches: bool
    allowed_file_types: list[str] | None
    disable_done_button: bool
    disable_status_bar: bool
    auto_proceed: bool
    max_file_size: int | None
    min_file_size: int | None
    max_total_file_size: int | None
    max_number_of_files: int | None
    min_number_of_files: int | None
    upload_id: str | None
    disabled: bool
    theme: Literal["auto", "light", "dark"]
    note: str | None
    size: SizeConfig | dict[str, int | str] | None
    hide_progress_details: bool
    disable_thumbnail_generator: bool
    wait_for_thumbnails_before_upload: bool
    show_selected_files: bool
    single_file_full_screen: bool
    locale_string: LocaleStringConfig | dict[str, str] | None
    file_manager_selection_type: Literal["files", "folders", "both"]
    hide_upload_button: bool
    hide_retry_button: bool
    hide_cancel_button: bool
    auto_clear_on_complete: bool
    hide_drag_over_hint: bool
    timeout: int
    limit: int
    headers: dict[str, str] | None
    with_credentials: bool
    show_remove_button_after_complete: bool
    disable_informer: bool
    hide_progress_after_finish: bool
    thumbnail_width: int | None
    thumbnail_height: int | None
    thumbnail_type: Literal["image/jpeg", "image/png", "image/webp"]
    show_native_photo_camera_button: bool
    show_native_video_camera_button: bool


def _get_public_default(field_name: str, field_info: FieldInfo) -> object:
    # A default_factory builds a mutable object (size -> SizeConfig). Show None instead, which
    # the field's "before" validator turns into the same factory default (see parse_size).
    if field_info.default_factory is not None:
        return None
    default = field_info.get_default()
    if default is PydanticUndefined:
        return Parameter.empty
    if field_name in _SIZE_FIELDS_MB:
        return default // (1024 * 1024) if default is not None else None
    return default


def _build_upload_signature() -> Signature:
    annotations = {"id": str, **_UploadOptions.__annotations__}
    params = []
    for i, (name, annotation) in enumerate(annotations.items()):
        field_info = UploadConfig.model_fields[name]
        # First param (id) is positional-or-keyword; the rest are keyword-only
        kind = Parameter.POSITIONAL_OR_KEYWORD if i == 0 else Parameter.KEYWORD_ONLY
        params.append(
            Parameter(
                name,
                kind,
                default=_get_public_default(name, field_info),
                annotation=annotation,
            )
        )
    return Signature(params)


def Upload(
    id: str = "uppy5-uploader",
    **kwargs: Unpack[_UploadOptions],
) -> DashUploaderUppy5:
    """
    A dash-uploader-uppy5 component.

    Parameters
    ----------
    id : str
        The id of this component. Defaults to "uppy5-uploader".
    allow_multiple_upload_batches : bool
        Whether to allow several upload batches. Defaults to True.
    allowed_file_types : list[str] or None
        Wildcards ["image/*"], or exact mime types ["image/jpeg"], or file extensions [".jpg"].
        Defaults to None.
    disable_done_button: bool
        If True, it will not show a "done" button when the upload is done. Defaults to False.
    disable_status_bar: bool
        Disable the status bar completely. Defaults to False.
    auto_proceed : bool
        If True, uploads start as soon as files are added. Defaults to False.
        Cannot be used with ``uploadTrigger`` (returns error via ``uploadStatus``).
    max_file_size : int or None
        Maximum file size in Megabytes for each individual file. Defaults to 1024.
    min_file_size : int or None
        Minimum file size in Megabytes for each individual file. Defaults to None.
    max_total_file_size : int or None
        Maximum file size in Megabytes for all the files that can be selected for upload.
        Defaults to None.
    max_number_of_files : int or None
        Total number of files that can be selected. Defaults to 1.
    min_number_of_files : int or None
        Minimum number of files that must be selected before the upload. Defaults to None.
    upload_id : str or None
        Custom upload session identifier (defaults to UUID if None). Used for subfolder
        creation when ``use_upload_id=True`` in ``du.configurator()``.
        Defaults to None.
    disabled: bool
        Enabling this option makes the Dashboard grayed-out and non-interactive. Defaults to False.
    theme: Literal["auto", "light", "dark"]
        Light or dark theme for the Dashboard. Defaults to "auto".
        When it is set to ``auto``, it will respect the user’s system settings and switch automatically.
    note: str or None
        A string of text to be placed in the Dashboard UI. Defaults to None.
    size: SizeConfig or dict[str, int | str] or None
        Size of the Dashboard. It only accepts "width" and "height".
        Defaults to None, which means {"width": "100%", "height": "100%"} so the uploader fills its
        parent container instead of Uppy's built-in 650×500px.
        Each value may be an int (pixels) or a CSS length string (e.g. "100%", "75px", "50vw", "10rem").
        Examples: {"width": 500, "height": 300}, {"width": "100%", "height": "75px"}
    hide_progress_details: bool
        Show or hide progress details in the status bar. Defaults to False.
    disable_thumbnail_generator: bool
        Disable the thumbnail generator completely. Defaults to True.
    wait_for_thumbnails_before_upload: bool
        Whether to wait for all thumbnails to be ready before starting the upload. Defaults to False.
    show_selected_files: bool
        Show the list of added files with a preview and file information. Defaults to True.
    single_file_full_screen: bool
        When only one file is selected, its preview and meta information will be centered and enlarged. Defaults to False.
    locale_string: LocaleStringConfig or dict[str, str] or None
        Partial Dashboard locale strings to override Uppy defaults. Defaults to None.
        Only the keys you provide are replaced; omitted keys keep Uppy defaults.
        Keys use camelCase as in Uppy (e.g. "dropPasteFiles", "browseFiles").
        Placeholders such as %{browseFiles} are supported but not required.
        Examples: {"dropPasteFiles": "Drop your files here"}
    file_manager_selection_type: Literal["files", "folders", "both"]
        Configure the type of selections allowed when browsing your file system via the file manager selection window. Defaults to "files".
    hide_upload_button: bool
        Show or hide the upload button. Typically paired with a custom upload button using
        ``uploadTrigger``. Only effective when ``auto_proceed=False``. Defaults to False.
    hide_retry_button: bool
        Hide the retry button in the status bar and on each individual file.
        Typically paired with a custom retry button using ``retryTrigger`` (``retryAll()`` API).
        Hiding the button does not make ``retryTrigger`` work when ``auto_clear_on_complete=True``
        (that combination is rejected at runtime). Defaults to False.
    hide_cancel_button: bool
        Hide the cancel button in the status bar and on each individual file.
        Typically paired with a custom cancel button using ``cancelTrigger`` (``cancelAll()`` API).
        Defaults to False.
    auto_clear_on_complete: bool
        Automatically clear all files when an upload batch completes (Uppy ``complete`` event).
        ``uploadedFiles`` / ``failedFiles`` are reported to Dash before the UI resets.
        Cannot be used with Dashboard retry or ``retryTrigger`` (failed files are cleared).
        Defaults to False.
    hide_drag_over_hint: bool
        **[EXPERIMENTAL]** Hide the drag-over upward arrow animation hint.
        Not an official Uppy feature; implementation may change.
    timeout: int
        Upload stall timeout in milliseconds (``0`` disables timeout). Defaults to 30000.
    limit: int
        Maximum number of concurrent file uploads (``0`` for no limit). Applied on mount.
        Defaults to 5.
    headers: dict[str, str] or None
        Custom HTTP headers sent with each upload request. Defaults to None.
    with_credentials: bool
        Send cookies and authorization headers on cross-origin upload requests.
        Defaults to False.
    show_remove_button_after_complete: bool
        Show a remove button on each file card after its upload completes. Defaults to False.
    disable_informer: bool
        Disable the Dashboard Informer notification bar completely. Defaults to False.
    hide_progress_after_finish: bool
        Hide the status bar progress indicator after the upload finishes. Defaults to False.
    thumbnail_width: int or None
        Width in pixels for generated thumbnails when ``disable_thumbnail_generator=False``
        (``None`` defers to ``thumbnail_height``). Defaults to 280.
    thumbnail_height: int or None
        Height in pixels for generated thumbnails when ``disable_thumbnail_generator=False``
        and ``thumbnail_width=None``. Defaults to None.
    thumbnail_type: Literal["image/jpeg", "image/png", "image/webp"]
        MIME type for generated thumbnails when ``disable_thumbnail_generator=False``.
        Defaults to "image/jpeg".
    show_native_photo_camera_button: bool
        Show a button on mobile devices to open the native photo camera. Defaults to False.
    show_native_video_camera_button: bool
        Show a button on mobile devices to open the native video camera. Defaults to False.

    Returns
    -------
    DashUploaderUppy5
        Initialize this Dash component for app.layout.
    """
    upload_id = kwargs.pop("upload_id", None) or str(uuid4())
    upload_url = update_upload_uri(
        pathname_prefix=settings.requests_pathname_prefix, upload_api=settings.upload_api
    )
    config = UploadConfig.model_validate(
        {"id": id, "uploadUrl": upload_url, "uploadId": upload_id, **kwargs}
    )
    return DashUploaderUppy5(**config.model_dump(by_alias=True))


# Attach the dynamically generated signature so help() and inspect.signature() show Pydantic defaults
Upload.__signature__ = _build_upload_signature()
