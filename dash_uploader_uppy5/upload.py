from collections.abc import Collection, Mapping
from inspect import Parameter, Signature
from typing import Any, TypedDict, Unpack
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

_DEFAULT_UPLOAD_ID: str = UploadConfig.model_fields["id"].default
_DEFAULT_UPLOAD_LITE_ID = f"{_DEFAULT_UPLOAD_ID}-lite"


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


# Where each UploadLite() option lives in UploadConfig: None for a top-level field, otherwise the
# name of the config block that holds it. Defaults in the signature come from that model field.
_LITE_FIELD_GROUPS: dict[str, str | None] = {
    "upload_id": None,
    "max_file_size": "restrictions",
    "max_number_of_files": "restrictions",
    "allowed_file_types": "restrictions",
    "selection_type": "dashboard",
    "auto_proceed": None,
    "size": None,
    "theme": None,
    "note": "dashboard",
    "disabled": None,
    "locale": None,
}


def _lite_field_info(name: str, group: str | None) -> FieldInfo:
    model = UploadConfig if group is None else UploadConfig.model_fields[group].annotation
    return model.model_fields[name]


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


def _check_option_names(
    fn_name: str, kwargs: Mapping[str, object], allowed: Collection[str]
) -> None:
    unexpected = sorted(set(kwargs) - set(allowed))
    if unexpected:
        names = ", ".join(repr(k) for k in unexpected)
        raise TypeError(f"{fn_name}() got unexpected keyword argument(s): {names}")


def _create_component(id: str, options: dict[str, Any]) -> DashUploaderUppy5:
    upload_url = update_upload_uri(
        pathname_prefix=settings.requests_pathname_prefix, upload_api=settings.upload_api
    )
    # Internal values go last so no caller option can replace the configured URL or session ID.
    config = UploadConfig.model_validate(
        {
            **options,
            "id": id,
            "upload_url": upload_url,
            "upload_id": options.get("upload_id") or str(uuid4()),
        }
    )
    return DashUploaderUppy5(**config.to_component_props())


def Upload(
    id: str = _DEFAULT_UPLOAD_ID,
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
        Upload request settings: ``timeout`` (ms, default 30000; ``0`` disables stall timeout),
        ``limit`` (max concurrent uploads, default 5), ``headers``, and ``with_credentials``.
        Defaults to None.
    thumbnail : bool or ThumbnailConfig or ThumbnailDict
        Image thumbnail generator control. Pass ``False`` to disable thumbnails, ``True`` to enable
        with defaults (280px JPEG), or a ``ThumbnailConfig`` / dict (``width``, ``height``,
        ``type``, ``wait_before_upload``) to customize. Defaults to False.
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
        ``drop_paste_both``, ``browse_files``, ``browse_folders``, ``drop_hint``). Omitted keys
        keep Uppy defaults. Defaults to None.

    Returns
    -------
    DashUploaderUppy5
        Configured Dash uploader component for ``app.layout``.
    """
    _check_option_names("Upload", kwargs, _UploadOptions.__annotations__)
    return _create_component(id, dict(kwargs))


def UploadLite(
    id: str = _DEFAULT_UPLOAD_LITE_ID,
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
    _check_option_names("UploadLite", kwargs, _UploadLiteOptions.__annotations__)

    options: dict[str, Any] = {}
    for name, value in kwargs.items():
        group = _LITE_FIELD_GROUPS[name]
        if group is None:
            options[name] = value
        else:
            options.setdefault(group, {})[name] = value
    return _create_component(id, options)


Upload.__signature__ = _build_signature(
    _DEFAULT_UPLOAD_ID,
    _UploadOptions.__annotations__,
    UploadConfig.model_fields,
)
UploadLite.__signature__ = _build_signature(
    _DEFAULT_UPLOAD_LITE_ID,
    _UploadLiteOptions.__annotations__,
    {name: _lite_field_info(name, group) for name, group in _LITE_FIELD_GROUPS.items()},
)
