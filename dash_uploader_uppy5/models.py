from typing import Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_serializer,
    field_validator,
    model_validator,
)


class SizeConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    width: int | str = Field(default="100%")
    height: int | str = Field(default="100%")


class LocaleStringConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    drop_paste_files: str | None = Field(default=None, alias="dropPasteFiles")
    drop_paste_folders: str | None = Field(default=None, alias="dropPasteFolders")
    drop_paste_both: str | None = Field(default=None, alias="dropPasteBoth")
    browse_files: str | None = Field(default=None, alias="browseFiles")
    browse_folders: str | None = Field(default=None, alias="browseFolders")
    drop_hint: str | None = Field(default=None, alias="dropHint")


class UploadConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_by_name=True, validate_by_alias=True)

    id: str = Field(default="uppy5-uploader")
    upload_url: str = Field(alias="uploadUrl")
    allow_multiple_upload_batches: bool = Field(default=True, alias="allowMultipleUploadBatches")
    allowed_file_types: list[str] | None = Field(default=None, alias="allowedFileTypes")
    disable_done_button: bool = Field(default=False, alias="disableDoneButton")
    disable_status_bar: bool = Field(default=False, alias="disableStatusBar")
    auto_proceed: bool = Field(default=False, alias="autoProceed")
    max_file_size: int | None = Field(default=1024**3, alias="maxFileSize", description="in Bytes")
    min_file_size: int | None = Field(default=None, alias="minFileSize", description="in Bytes")
    max_total_file_size: int | None = Field(
        default=None, alias="maxTotalFileSize", description="in Bytes"
    )
    max_number_of_files: int | None = Field(default=1, alias="maxNumberOfFiles")
    min_number_of_files: int | None = Field(default=None, alias="minNumberOfFiles")
    upload_id: str | None = Field(default=None, alias="uploadId")
    disabled: bool = Field(default=False)
    theme: Literal["auto", "light", "dark"] = Field(default="auto")
    note: str | None = Field(default=None)
    size: SizeConfig = Field(default_factory=SizeConfig)
    hide_progress_details: bool = Field(default=False, alias="hideProgressDetails")
    disable_thumbnail_generator: bool = Field(default=True, alias="disableThumbnailGenerator")
    wait_for_thumbnails_before_upload: bool = Field(
        default=False, alias="waitForThumbnailsBeforeUpload"
    )
    show_selected_files: bool = Field(default=True, alias="showSelectedFiles")
    single_file_full_screen: bool = Field(default=False, alias="singleFileFullScreen")
    locale_string: LocaleStringConfig | None = Field(default=None, alias="localeString")
    file_manager_selection_type: Literal["files", "folders", "both"] = Field(
        default="files", alias="fileManagerSelectionType"
    )
    hide_upload_button: bool = Field(default=False, alias="hideUploadButton")
    hide_retry_button: bool = Field(default=False, alias="hideRetryButton")
    hide_cancel_button: bool = Field(default=False, alias="hideCancelButton")
    auto_clear_on_complete: bool = Field(default=False, alias="autoClearOnComplete")
    hide_drag_over_hint: bool = Field(
        default=False, alias="hideDragOverHint", description="EXPERIMENTAL"
    )
    timeout: int = Field(default=30_000)
    limit: int = Field(default=5)
    headers: dict[str, str] | None = Field(default=None)
    with_credentials: bool = Field(default=False, alias="withCredentials")
    show_remove_button_after_complete: bool = Field(
        default=False, alias="showRemoveButtonAfterComplete"
    )
    disable_informer: bool = Field(default=False, alias="disableInformer")
    hide_progress_after_finish: bool = Field(default=False, alias="hideProgressAfterFinish")
    thumbnail_width: int | None = Field(default=280, alias="thumbnailWidth")
    thumbnail_height: int | None = Field(default=None, alias="thumbnailHeight")
    thumbnail_type: Literal["image/jpeg", "image/png", "image/webp"] = Field(
        default="image/jpeg", alias="thumbnailType"
    )
    show_native_photo_camera_button: bool = Field(
        default=False, alias="showNativePhotoCameraButton"
    )
    show_native_video_camera_button: bool = Field(
        default=False, alias="showNativeVideoCameraButton"
    )

    @field_validator("max_file_size", "min_file_size", "max_total_file_size", mode="before")
    @classmethod
    def convert_mb_to_bytes(cls, v: int | None) -> int | None:
        return v * 1024**2 if v is not None else None

    @field_validator("max_number_of_files", "min_number_of_files", "timeout", "limit")
    @classmethod
    def validate_non_negative_int(cls, v: int | None, info: ValidationInfo) -> int | None:
        field_name = info.field_name
        if v is not None and v < 0:
            raise ValueError(f"{field_name} cannot be negative.")

        return v

    @field_validator("thumbnail_width", "thumbnail_height")
    @classmethod
    def validate_positive_int(cls, v: int | None, info: ValidationInfo) -> int | None:
        field_name = info.field_name
        if v is not None and v <= 0:
            raise ValueError(f"{field_name} must be greater than 0.")

        return v

    @model_validator(mode="after")
    def validate_file_count_range(self) -> Self:
        if (
            self.max_number_of_files is not None
            and self.min_number_of_files is not None
            and self.max_number_of_files < self.min_number_of_files
        ):
            raise ValueError(
                "`max_number_of_files` must be greater than or equal to `min_number_of_files`."
            )

        return self

    @field_validator("size", mode="before")
    @classmethod
    def parse_size(
        cls, v: SizeConfig | dict[str, int | str] | None
    ) -> SizeConfig | dict[str, int | str]:
        return SizeConfig() if v is None else v

    @field_serializer("size")
    def serialize_size(self, v: SizeConfig) -> dict[str, int | str]:
        return v.model_dump()

    @field_serializer("locale_string")
    def serialize_locale_string(self, v: LocaleStringConfig | None) -> dict[str, str] | None:
        return v.model_dump(by_alias=True, exclude_none=True) if v is not None else None
