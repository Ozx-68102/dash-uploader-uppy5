from typing import Literal, Self, TypedDict

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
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
    model_config = ConfigDict(extra="forbid")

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
    model_config = ConfigDict(extra="forbid", validate_by_name=True, validate_by_alias=True)

    drop_paste_files: str | None = Field(default=None, alias="dropPasteFiles")
    drop_paste_folders: str | None = Field(default=None, alias="dropPasteFolders")
    drop_paste_both: str | None = Field(default=None, alias="dropPasteBoth")
    browse_files: str | None = Field(default=None, alias="browseFiles")
    browse_folders: str | None = Field(default=None, alias="browseFolders")
    drop_hint: str | None = Field(default=None, alias="dropHint")


class RestrictionsDict(TypedDict, total=False):
    max_file_size: int | None
    min_file_size: int | None
    max_total_file_size: int | None
    max_number_of_files: int | None
    min_number_of_files: int | None
    allowed_file_types: list[str] | None


class RestrictionsConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_file_size: int | None = Field(default=1024, description="in Megabytes")
    min_file_size: int | None = Field(default=None, description="in Megabytes")
    max_total_file_size: int | None = Field(default=None, description="in Megabytes")
    max_number_of_files: int | None = Field(default=1)
    min_number_of_files: int | None = Field(default=None)
    allowed_file_types: list[str] | None = Field(default=None)

    @field_validator(
        "max_file_size",
        "min_file_size",
        "max_total_file_size",
        "max_number_of_files",
        "min_number_of_files",
    )
    @classmethod
    def validate_positive_int(cls, v: int | None, info: ValidationInfo) -> int | None:
        if v is not None and v <= 0:
            raise ValueError(f"{info.field_name} must be greater than 0 (use None for no limit).")
        return v

    @field_validator("allowed_file_types")
    @classmethod
    def validate_allowed_file_types(cls, v: list[str] | None) -> list[str] | None:
        if v is not None and len(v) == 0:
            raise ValueError("allowed_file_types cannot be empty; use None to allow all types.")
        return v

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
    model_config = ConfigDict(extra="forbid")

    timeout: int = Field(default=30_000)
    limit: int = Field(default=5)
    headers: dict[str, str] | None = Field(default=None)
    with_credentials: bool = Field(default=False)

    @field_validator("timeout", "limit")
    @classmethod
    def validate_non_negative_int(cls, v: int, info: ValidationInfo) -> int:
        if v < 0:
            raise ValueError(f"{info.field_name} cannot be negative.")
        return v


class ThumbnailDict(TypedDict, total=False):
    width: int | None
    height: int | None
    type: ThumbnailType
    wait_before_upload: bool


class ThumbnailConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    width: int | None = Field(default=280)
    height: int | None = Field(default=None)
    type: ThumbnailType = Field(default="image/jpeg")
    wait_before_upload: bool = Field(default=False)

    @field_validator("width", "height")
    @classmethod
    def validate_positive_int(cls, v: int | None, info: ValidationInfo) -> int | None:
        if v is not None and v <= 0:
            raise ValueError(f"{info.field_name} must be greater than 0.")
        return v

    @model_validator(mode="after")
    def resolve_dimensions(self) -> Self:
        if (
            "height" in self.model_fields_set
            and self.height is not None
            and "width" not in self.model_fields_set
        ):
            self.width = None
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
    model_config = ConfigDict(extra="forbid")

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
    model_config = ConfigDict(extra="forbid")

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


class UploadConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_by_name=True, validate_by_alias=True)

    id: str = Field(default="uppy5-uploader")
    upload_url: str = Field(alias="uploadUrl")
    upload_id: str | None = Field(default=None, alias="uploadId")
    auto_proceed: bool = Field(default=False, alias="autoProceed")
    auto_clear_on_complete: bool = Field(default=False, alias="autoClearOnComplete")
    allow_multiple_upload_batches: bool = Field(default=True, alias="allowMultipleUploadBatches")
    disabled: bool = Field(default=False)
    theme: ThemeMode = Field(default="auto")
    size: SizeConfig = Field(default_factory=SizeConfig)
    restrictions: RestrictionsConfig = Field(default_factory=RestrictionsConfig)
    request: RequestConfig = Field(default_factory=RequestConfig)
    thumbnail: Literal[False] | ThumbnailConfig = Field(default=False)
    status_bar: Literal[False] | StatusBarConfig = Field(default=True, validate_default=True)
    dashboard: DashboardConfig = Field(default_factory=DashboardConfig)
    locale: LocaleStringConfig | None = Field(default=None)

    @field_validator("size", "restrictions", "request", "dashboard", mode="before")
    @classmethod
    def default_when_none(cls, v: object) -> object:
        return {} if v is None else v

    @field_validator("thumbnail", mode="before")
    @classmethod
    def parse_thumbnail(cls, v: object) -> object:
        if isinstance(v, bool):
            return ThumbnailConfig() if v else False
        return v

    @field_validator("status_bar", mode="before")
    @classmethod
    def parse_status_bar(cls, v: object) -> object:
        if isinstance(v, bool):
            return StatusBarConfig() if v else False
        return v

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
        if not self.dashboard.show_selected_files and isinstance(self.thumbnail, ThumbnailConfig):
            raise ValueError("`thumbnail` cannot be enabled when `show_selected_files=False`.")
        if (
            self.dashboard.hide_drag_over_hint
            and self.locale is not None
            and self.locale.drop_hint is not None
        ):
            raise ValueError("`locale.drop_hint` cannot be set when `hide_drag_over_hint=True`.")
        return self

    def to_component_props(self) -> dict[str, object]:
        r = self.restrictions
        req = self.request
        dash = self.dashboard
        thumb = self.thumbnail
        sb = self.status_bar
        locale_payload = (
            self.locale.model_dump(by_alias=True, exclude_none=True) or None
            if self.locale is not None
            else None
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
            "maxFileSize": r.max_file_size * 1024**2 if r.max_file_size is not None else None,
            "minFileSize": r.min_file_size * 1024**2 if r.min_file_size is not None else None,
            "maxTotalFileSize": (
                r.max_total_file_size * 1024**2 if r.max_total_file_size is not None else None
            ),
            "maxNumberOfFiles": r.max_number_of_files,
            "minNumberOfFiles": r.min_number_of_files,
            "allowedFileTypes": r.allowed_file_types,
            "timeout": req.timeout,
            "limit": req.limit,
            "headers": req.headers,
            "withCredentials": req.with_credentials,
            "disableThumbnailGenerator": thumb is False,
            "thumbnailWidth": thumb.width if isinstance(thumb, ThumbnailConfig) else 280,
            "thumbnailHeight": thumb.height if isinstance(thumb, ThumbnailConfig) else None,
            "thumbnailType": thumb.type if isinstance(thumb, ThumbnailConfig) else "image/jpeg",
            "waitForThumbnailsBeforeUpload": (
                thumb.wait_before_upload if isinstance(thumb, ThumbnailConfig) else False
            ),
            "disableStatusBar": sb is False,
            "hideUploadButton": sb.hide_upload_button if isinstance(sb, StatusBarConfig) else False,
            "hideProgressDetails": (
                sb.hide_progress_details if isinstance(sb, StatusBarConfig) else False
            ),
            "hideProgressAfterFinish": (
                sb.hide_progress_after_finish if isinstance(sb, StatusBarConfig) else False
            ),
            "disableDoneButton": (
                sb.disable_done_button if isinstance(sb, StatusBarConfig) else False
            ),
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
            "localeString": locale_payload,
        }
