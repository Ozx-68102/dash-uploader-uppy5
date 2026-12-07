from typing import Annotated, Any, Literal, Self, TypedDict

from pydantic import (
    BaseModel,
    ConfigDict,
    Discriminator,
    Field,
    Tag,
    field_validator,
    model_validator,
)

ThemeMode = Literal["auto", "light", "dark"]
SelectionType = Literal["files", "folders", "both"]
NativeCameraMode = Literal["photo", "video", "both"]
ThumbnailType = Literal["image/jpeg", "image/png", "image/webp"]


class SizeDict(TypedDict, total=False):
    width: int | str
    height: int | str


class SizeConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    width: int | str = Field(default="100%")
    height: int | str = Field(default="100%")


class LocaleStringDict(TypedDict, total=False):
    drop_paste_files: str | None
    drop_paste_folders: str | None
    drop_paste_both: str | None
    browse_files: str | None
    browse_folders: str | None
    drop_hint: str | None


class LocaleStringConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    # Input is snake_case only; serialization_alias gives the Uppy locale key sent to the browser.
    drop_paste_files: str | None = Field(default=None, serialization_alias="dropPasteFiles")
    drop_paste_folders: str | None = Field(default=None, serialization_alias="dropPasteFolders")
    drop_paste_both: str | None = Field(default=None, serialization_alias="dropPasteBoth")
    browse_files: str | None = Field(default=None, serialization_alias="browseFiles")
    browse_folders: str | None = Field(default=None, serialization_alias="browseFolders")
    drop_hint: str | None = Field(default=None, serialization_alias="dropHint")


class RestrictionsDict(TypedDict, total=False):
    max_file_size: int | None
    min_file_size: int | None
    max_total_file_size: int | None
    max_number_of_files: int | None
    min_number_of_files: int | None
    allowed_file_types: list[str] | None


class RestrictionsConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    max_file_size: int | None = Field(default=1024, gt=0, description="in Megabytes")
    min_file_size: int | None = Field(default=None, gt=0, description="in Megabytes")
    max_total_file_size: int | None = Field(default=None, gt=0, description="in Megabytes")
    max_number_of_files: int | None = Field(default=1, gt=0)
    min_number_of_files: int | None = Field(default=None, gt=0)
    allowed_file_types: list[str] | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def validate_ranges(self) -> Self:
        if (
            self.max_file_size is not None
            and self.min_file_size is not None
            and self.max_file_size < self.min_file_size
        ):
            raise ValueError("`max_file_size` must be greater than or equal to `min_file_size`.")
        if (
            self.max_total_file_size is not None
            and self.min_file_size is not None
            and self.max_total_file_size < self.min_file_size
        ):
            raise ValueError(
                "`max_total_file_size` must be greater than or equal to `min_file_size`."
            )
        if (
            self.max_number_of_files is not None
            and self.min_number_of_files is not None
            and self.max_number_of_files < self.min_number_of_files
        ):
            raise ValueError(
                "`max_number_of_files` must be greater than or equal to `min_number_of_files`."
            )
        if (
            self.max_total_file_size is not None
            and self.min_file_size is not None
            and self.min_number_of_files is not None
            and self.min_number_of_files * self.min_file_size > self.max_total_file_size
        ):
            raise ValueError(
                "`max_total_file_size` must be at least `min_number_of_files * min_file_size`."
            )
        return self


class RequestDict(TypedDict, total=False):
    timeout: int
    limit: int
    headers: dict[str, str] | None
    with_credentials: bool


class RequestConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    timeout: int = Field(default=30_000, ge=0)
    limit: int = Field(default=5, ge=0)
    headers: dict[str, str] | None = Field(default=None)
    with_credentials: bool = Field(default=False)


class ThumbnailDict(TypedDict, total=False):
    width: int | None
    height: int | None
    type: ThumbnailType
    wait_before_upload: bool


class ThumbnailConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    width: int | None = Field(default=280, gt=0)
    height: int | None = Field(default=None, gt=0)
    type: ThumbnailType = Field(default="image/jpeg")
    wait_before_upload: bool = Field(default=False)

    @model_validator(mode="before")
    @classmethod
    def drop_default_width_for_height(cls, data: object) -> object:
        # Uppy scales thumbnails from one dimension, so a height given without a width
        # replaces the default width instead of conflicting with it.
        if isinstance(data, dict) and data.get("height") is not None and "width" not in data:
            return {**data, "width": None}
        return data

    @model_validator(mode="after")
    def validate_single_dimension(self) -> Self:
        if self.width is not None and self.height is not None:
            raise ValueError(
                "Specify either `width` or `height` in `ThumbnailConfig`, not both "
                "(Uppy scales thumbnails proportionally from one dimension)."
            )
        return self


class StatusBarDict(TypedDict, total=False):
    hide_upload_button: bool
    hide_progress_details: bool
    hide_progress_after_finish: bool
    disable_done_button: bool


class StatusBarConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    hide_upload_button: bool = Field(default=False)
    hide_progress_details: bool = Field(default=False)
    hide_progress_after_finish: bool = Field(default=False)
    disable_done_button: bool = Field(default=False)


class DashboardDict(TypedDict, total=False):
    selection_type: SelectionType
    native_camera: NativeCameraMode | None
    show_selected_files: bool
    single_file_full_screen: bool
    show_remove_button_after_complete: bool
    hide_retry_button: bool
    hide_cancel_button: bool
    note: str | None
    disable_informer: bool
    hide_drag_over_hint: bool


class DashboardConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    selection_type: SelectionType = Field(default="files")
    native_camera: NativeCameraMode | None = Field(default=None)
    show_selected_files: bool = Field(default=True)
    single_file_full_screen: bool = Field(default=False)
    show_remove_button_after_complete: bool = Field(default=False)
    hide_retry_button: bool = Field(default=False)
    hide_cancel_button: bool = Field(default=False)
    note: str | None = Field(default=None)
    disable_informer: bool = Field(default=False)
    hide_drag_over_hint: bool = Field(default=False)

    @model_validator(mode="after")
    def validate_file_list_dependencies(self) -> Self:
        if not self.show_selected_files:
            if self.single_file_full_screen:
                raise ValueError(
                    "`single_file_full_screen=True` requires `show_selected_files=True`."
                )
            if self.show_remove_button_after_complete:
                raise ValueError(
                    "`show_remove_button_after_complete=True` requires `show_selected_files=True`."
                )
        return self


def _toggle_kind(value: object) -> str:
    return "bool" if isinstance(value, bool) else "config"


# `thumbnail` and `status_bar` take a bool or a config block. The discriminator picks one branch,
# so an invalid block reports only its own errors instead of an extra "Input should be a valid
# boolean" from the other branch.
_ThumbnailToggle = Annotated[
    Annotated[bool, Tag("bool")] | Annotated[ThumbnailConfig, Tag("config")],
    Discriminator(_toggle_kind),
]
_StatusBarToggle = Annotated[
    Annotated[bool, Tag("bool")] | Annotated[StatusBarConfig, Tag("config")],
    Discriminator(_toggle_kind),
]


def _mb_to_bytes(value: int | None) -> int | None:
    return value * 1024**2 if value is not None else None


class UploadConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(default="uppy5-uploader")
    upload_url: str
    upload_id: str | None = Field(default=None)
    auto_proceed: bool = Field(default=False)
    auto_clear_on_complete: bool = Field(default=False)
    allow_multiple_upload_batches: bool = Field(default=True)
    disabled: bool = Field(default=False)
    theme: ThemeMode = Field(default="auto")
    size: SizeConfig = Field(default_factory=SizeConfig)
    restrictions: RestrictionsConfig = Field(default_factory=RestrictionsConfig)
    request: RequestConfig = Field(default_factory=RequestConfig)
    thumbnail: _ThumbnailToggle = Field(default=False)
    status_bar: _StatusBarToggle = Field(default=True)
    dashboard: DashboardConfig = Field(default_factory=DashboardConfig)
    locale: LocaleStringConfig | None = Field(default=None)

    @field_validator("size", "restrictions", "request", "dashboard", mode="before")
    @classmethod
    def default_when_none(cls, v: object) -> object:
        return {} if v is None else v

    @model_validator(mode="after")
    def validate_cross_options(self) -> Self:
        if (
            self.auto_proceed
            and isinstance(self.status_bar, StatusBarConfig)
            and self.status_bar.hide_upload_button
        ):
            raise ValueError(
                "`hide_upload_button=True` cannot be combined with `auto_proceed=True`."
            )
        if self.auto_clear_on_complete and self.dashboard.show_remove_button_after_complete:
            raise ValueError(
                "`show_remove_button_after_complete=True` cannot be combined with "
                "`auto_clear_on_complete=True`."
            )
        if not self.dashboard.show_selected_files and self.thumbnail is not False:
            raise ValueError("`thumbnail` cannot be enabled when `show_selected_files=False`.")
        if (
            self.dashboard.hide_drag_over_hint
            and self.locale is not None
            and self.locale.drop_hint is not None
        ):
            raise ValueError("`locale.drop_hint` cannot be set when `hide_drag_over_hint=True`.")
        return self

    def to_component_props(self) -> dict[str, Any]:
        r = self.restrictions
        req = self.request
        dash = self.dashboard
        # A disabled block (False) still sends its defaults so the flat props keep stable values.
        thumb = self.thumbnail if isinstance(self.thumbnail, ThumbnailConfig) else ThumbnailConfig()
        sb = self.status_bar if isinstance(self.status_bar, StatusBarConfig) else StatusBarConfig()
        locale = (
            self.locale.model_dump(by_alias=True, exclude_none=True)
            if self.locale is not None
            else {}
        )
        return {
            "id": self.id,
            "uploadUrl": self.upload_url,
            "uploadId": self.upload_id,
            "autoProceed": self.auto_proceed,
            "autoClearOnComplete": self.auto_clear_on_complete,
            "allowMultipleUploadBatches": self.allow_multiple_upload_batches,
            "disabled": self.disabled,
            "theme": self.theme,
            "size": self.size.model_dump(),
            "maxFileSize": _mb_to_bytes(r.max_file_size),
            "minFileSize": _mb_to_bytes(r.min_file_size),
            "maxTotalFileSize": _mb_to_bytes(r.max_total_file_size),
            "maxNumberOfFiles": r.max_number_of_files,
            "minNumberOfFiles": r.min_number_of_files,
            # Copy mutable values so later changes to a shared config block do not leak into
            # components that were already built from it.
            "allowedFileTypes": (
                list(r.allowed_file_types) if r.allowed_file_types is not None else None
            ),
            "timeout": req.timeout,
            "limit": req.limit,
            "headers": dict(req.headers) if req.headers is not None else None,
            "withCredentials": req.with_credentials,
            "disableThumbnailGenerator": self.thumbnail is False,
            "thumbnailWidth": thumb.width,
            "thumbnailHeight": thumb.height,
            "thumbnailType": thumb.type,
            "waitForThumbnailsBeforeUpload": thumb.wait_before_upload,
            "disableStatusBar": self.status_bar is False,
            "hideUploadButton": sb.hide_upload_button,
            "hideProgressDetails": sb.hide_progress_details,
            "hideProgressAfterFinish": sb.hide_progress_after_finish,
            "disableDoneButton": sb.disable_done_button,
            "fileManagerSelectionType": dash.selection_type,
            "showNativePhotoCameraButton": dash.native_camera in ("photo", "both"),
            "showNativeVideoCameraButton": dash.native_camera in ("video", "both"),
            "showSelectedFiles": dash.show_selected_files,
            "singleFileFullScreen": dash.single_file_full_screen,
            "showRemoveButtonAfterComplete": dash.show_remove_button_after_complete,
            "hideRetryButton": dash.hide_retry_button,
            "hideCancelButton": dash.hide_cancel_button,
            "note": dash.note,
            "disableInformer": dash.disable_informer,
            "hideDragOverHint": dash.hide_drag_over_hint,
            "localeString": locale or None,
        }
