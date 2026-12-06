from inspect import Parameter, Signature
from typing import TypedDict, Unpack
from uuid import uuid4

from pydantic.fields import FieldInfo
from pydantic_core import PydanticUndefined

import dash_uploader_uppy5.settings as settings
from dash_uploader_uppy5.build.DashUploaderUppy5 import DashUploaderUppy5
from dash_uploader_uppy5.models import (
    DashboardConfig,
    DashboardDict,
    LocaleStringConfig,
    LocaleStringDict,
    RequestConfig,
    RequestDict,
    RestrictionsConfig,
    RestrictionsDict,
    SelectionType,
    SizeConfig,
    SizeDict,
    StatusBarConfig,
    StatusBarDict,
    ThemeMode,
    ThumbnailConfig,
    ThumbnailDict,
    UploadConfig,
)
from dash_uploader_uppy5.utils import update_upload_uri

DEFAULT_UPLOAD_ID = "uppy5-uploader"
DEFAULT_UPLOAD_LITE_ID = "uppy5-uploader-lite"


class _UploadOptions(TypedDict, total=False):
    upload_id: str | None
    auto_proceed: bool
    auto_clear_on_complete: bool
    allow_multiple_upload_batches: bool
    disabled: bool
    theme: ThemeMode
    size: SizeConfig | SizeDict | None
    restrictions: RestrictionsConfig | RestrictionsDict | None
    request: RequestConfig | RequestDict | None
    thumbnail: bool | ThumbnailConfig | ThumbnailDict
    status_bar: bool | StatusBarConfig | StatusBarDict
    dashboard: DashboardConfig | DashboardDict | None
    locale: LocaleStringConfig | LocaleStringDict | None


class _UploadLiteOptions(TypedDict, total=False):
    upload_id: str | None
    max_file_size: int | None
    max_number_of_files: int | None
    allowed_file_types: list[str] | None
    selection_type: SelectionType
    auto_proceed: bool
    size: SizeConfig | SizeDict | None
    theme: ThemeMode
    note: str | None
    disabled: bool
    locale: LocaleStringConfig | LocaleStringDict | None


_LITE_RESTRICTION_KEYS = frozenset({"max_file_size", "max_number_of_files", "allowed_file_types"})
_LITE_DASHBOARD_KEYS = frozenset({"selection_type", "note"})
_LITE_FIELD_SOURCES: dict[str, FieldInfo] = {
    "upload_id": UploadConfig.model_fields["upload_id"],
    "max_file_size": RestrictionsConfig.model_fields["max_file_size"],
    "max_number_of_files": RestrictionsConfig.model_fields["max_number_of_files"],
    "allowed_file_types": RestrictionsConfig.model_fields["allowed_file_types"],
    "selection_type": DashboardConfig.model_fields["selection_type"],
    "auto_proceed": UploadConfig.model_fields["auto_proceed"],
    "size": UploadConfig.model_fields["size"],
    "theme": UploadConfig.model_fields["theme"],
    "note": DashboardConfig.model_fields["note"],
    "disabled": UploadConfig.model_fields["disabled"],
    "locale": UploadConfig.model_fields["locale"],
}


def _get_public_default(field_info: FieldInfo) -> object:
    # Mutable model fields use default_factory; expose None in the public signature so
    # UploadConfig's "before" validator builds a fresh instance on each call.
    if field_info.default_factory is not None:
        return None
    default = field_info.get_default()
    if default is PydanticUndefined:
        return Parameter.empty
    return default


def _build_signature(
    default_id: str,
    option_annotations: dict[str, object],
    field_sources: dict[str, FieldInfo],
) -> Signature:
    params = [
        Parameter(
            "id",
            Parameter.POSITIONAL_OR_KEYWORD,
            default=default_id,
            annotation=str,
        )
    ]
    for name, annotation in option_annotations.items():
        params.append(
            Parameter(
                name,
                Parameter.KEYWORD_ONLY,
                default=_get_public_default(field_sources[name]),
                annotation=annotation,
            )
        )
    return Signature(params)


def _create_component(id: str, raw_options: dict[str, object]) -> DashUploaderUppy5:
    upload_id = raw_options.pop("upload_id", None) or str(uuid4())
    upload_url = update_upload_uri(
        pathname_prefix=settings.requests_pathname_prefix, upload_api=settings.upload_api
    )
    config = UploadConfig.model_validate(
        {"id": id, "uploadUrl": upload_url, "uploadId": upload_id, **raw_options}
    )
    return DashUploaderUppy5(**config.to_component_props())


def Upload(
    id: str = DEFAULT_UPLOAD_ID,
    **kwargs: Unpack[_UploadOptions],
) -> DashUploaderUppy5:
    """
    Create a full-featured Uppy Dashboard uploader component with modular config blocks.

    Parameters
    ----------
    id : str
        Component ID used in Dash callbacks. Defaults to "uppy5-uploader".
    upload_id : str or None
        Custom upload session identifier (defaults to a random UUID4 when None). Used as the
        subfolder name when ``use_upload_id=True`` in ``du.configurator()``.
    auto_proceed : bool
        Start uploading as soon as files are added. Incompatible with ``uploadTrigger`` (which
        returns an error receipt via ``uploadStatus``). Defaults to False.
    auto_clear_on_complete : bool
        Clear all files from the Dashboard when an upload batch completes, after reporting
        ``uploadedFiles`` and ``failedFiles`` to Dash. Incompatible with retry and
        ``show_remove_button_after_complete=True``. Defaults to False.
    allow_multiple_upload_batches : bool
        Allow users to select and upload additional batches after one finishes. Defaults to True.
    disabled : bool
        Gray out the Dashboard and block user interaction. Defaults to False.
    theme : Literal["auto", "light", "dark"]
        Dashboard color theme. ``"auto"`` follows the user's system setting. Defaults to "auto".
    size : SizeConfig or SizeDict or None
        Dashboard container dimensions (``width`` and ``height``, each an int in pixels or a CSS
        length string). Defaults to None, which expands to ``{"width": "100%", "height": "100%"}``.
    restrictions : RestrictionsConfig or RestrictionsDict or None
        Client-side file selection rules: ``max_file_size`` (MB, default 1024), ``min_file_size``
        (MB), ``max_total_file_size`` (MB), ``max_number_of_files`` (default 1),
        ``min_number_of_files``, and ``allowed_file_types``. Defaults to None.
    request : RequestConfig or RequestDict or None
        XHRUpload transport settings: ``timeout`` (ms, default 30000; ``0`` disables stall timeout),
        ``limit`` (max concurrent uploads, default 5), ``headers``, and ``with_credentials``.
        Defaults to None.
    thumbnail : bool or ThumbnailConfig or ThumbnailDict
        Image thumbnail generator control. Pass ``False`` to disable thumbnails, ``True`` to enable
        with defaults (280px JPEG), or a ``ThumbnailConfig`` / dict (``width``, ``height``, ``type``,
        ``wait_before_upload``) to customize. Defaults to False.
    status_bar : bool or StatusBarConfig or StatusBarDict
        Dashboard status bar control. Pass ``False`` to disable the status bar, ``True`` to enable
        with defaults, or a ``StatusBarConfig`` / dict (``hide_upload_button``,
        ``hide_progress_details``, ``hide_progress_after_finish``, ``disable_done_button``).
        Defaults to True.
    dashboard : DashboardConfig or DashboardDict or None
        Dashboard panel behavior: ``selection_type`` (``"files"``, ``"folders"``, ``"both"``),
        ``native_camera`` (``"photo"``, ``"video"``, ``"both"``, or ``None``),
        ``show_selected_files``, ``single_file_full_screen``, ``show_remove_button_after_complete``,
        ``hide_retry_button``, ``hide_cancel_button``, ``note``, ``disable_informer``, and
        ``hide_drag_over_hint`` (experimental). Defaults to None.
    locale : LocaleStringConfig or LocaleStringDict or None
        Partial Dashboard label overrides (``drop_paste_files``, ``drop_paste_folders``,
        ``drop_paste_both``, ``browse_files``, ``browse_folders``, ``drop_hint``; camelCase aliases
        such as ``dropPasteFiles`` are also accepted). Omitted keys keep Uppy defaults.
        Defaults to None.

    Returns
    -------
    DashUploaderUppy5
        Configured Dash uploader component for ``app.layout``.
    """
    return _create_component(id, dict(kwargs))


def UploadLite(
    id: str = DEFAULT_UPLOAD_LITE_ID,
    **kwargs: Unpack[_UploadLiteOptions],
) -> DashUploaderUppy5:
    """
    Create a streamlined Uppy Dashboard uploader component exposing common options directly.

    ``UploadLite`` renders the same Dashboard component, shares the same defaults, and exposes
    identical Dash callback and trigger properties as ``Upload``.

    Parameters
    ----------
    id : str
        Component ID used in Dash callbacks. Defaults to "uppy5-uploader-lite".
    upload_id : str or None
        Custom upload session identifier (defaults to a random UUID4 when None).
    max_file_size : int or None
        Maximum size in Megabytes per file (``None`` for no limit). Defaults to 1024.
    max_number_of_files : int or None
        Maximum number of files that can be selected (``None`` for no limit). Defaults to 1.
    allowed_file_types : list[str] or None
        Allowed MIME wildcards (``"image/*"``), exact MIME types (``"image/jpeg"``), or extensions
        (``".csv"``). Defaults to None.
    selection_type : Literal["files", "folders", "both"]
        File manager selection mode when browsing local files. Defaults to "files".
    auto_proceed : bool
        Start uploading as soon as files are added. Defaults to False.
    size : SizeConfig or SizeDict or None
        Dashboard container dimensions (``width`` and ``height``). Defaults to None
        (``{"width": "100%", "height": "100%"}``).
    theme : Literal["auto", "light", "dark"]
        Dashboard color theme. Defaults to "auto".
    note : str or None
        Helper note displayed inside the Dashboard UI. Defaults to None.
    disabled : bool
        Gray out the Dashboard and block user interaction. Defaults to False.
    locale : LocaleStringConfig or LocaleStringDict or None
        Partial Dashboard label overrides. Defaults to None.

    Returns
    -------
    DashUploaderUppy5
        Configured Dash uploader component for ``app.layout``.
    """
    unexpected = sorted(set(kwargs) - _LITE_FIELD_SOURCES.keys())
    if unexpected:
        names = ", ".join(repr(k) for k in unexpected)
        raise TypeError(f"UploadLite() got unexpected keyword argument(s): {names}")

    raw_options: dict[str, object] = {}
    restrictions: dict[str, object] = {}
    dashboard: dict[str, object] = {}

    for key, value in kwargs.items():
        if key in _LITE_RESTRICTION_KEYS:
            restrictions[key] = value
        elif key in _LITE_DASHBOARD_KEYS:
            dashboard[key] = value
        else:
            raw_options[key] = value

    if restrictions:
        raw_options["restrictions"] = restrictions
    if dashboard:
        raw_options["dashboard"] = dashboard

    return _create_component(id, raw_options)


Upload.__signature__ = _build_signature(
    DEFAULT_UPLOAD_ID,
    _UploadOptions.__annotations__,
    UploadConfig.model_fields,
)
UploadLite.__signature__ = _build_signature(
    DEFAULT_UPLOAD_LITE_ID,
    _UploadLiteOptions.__annotations__,
    _LITE_FIELD_SOURCES,
)
