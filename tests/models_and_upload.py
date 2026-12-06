import inspect
from uuid import UUID

import pytest
from pydantic import ValidationError

import dash_uploader_uppy5 as du
from dash_uploader_uppy5.models import LocaleStringConfig, SizeConfig, UploadConfig
from devscripts.gen_upload_stub import render_stub, stub_path


def test_upload_config_defaults_and_mb_conversion() -> None:
    cfg = UploadConfig(uploadUrl="/api/uppy5-uploader")
    assert cfg.id == "uppy5-uploader"
    assert cfg.max_file_size == 1024**3
    assert cfg.min_file_size is None
    assert cfg.max_total_file_size is None
    assert cfg.max_number_of_files == 1
    assert cfg.size == SizeConfig(width="100%", height="100%")
    assert cfg.timeout == 30_000
    assert cfg.limit == 5
    assert cfg.headers is None
    assert cfg.with_credentials is False
    assert cfg.show_remove_button_after_complete is False
    assert cfg.disable_informer is False
    assert cfg.hide_progress_after_finish is False
    assert cfg.thumbnail_width == 280
    assert cfg.thumbnail_height is None
    assert cfg.thumbnail_type == "image/jpeg"
    assert cfg.show_native_photo_camera_button is False
    assert cfg.show_native_video_camera_button is False

    sized = UploadConfig(
        upload_url="/api/uppy5-uploader",
        max_file_size=50,
        min_file_size=2,
        max_total_file_size=200,
    )
    assert sized.max_file_size == 50 * 1024**2
    assert sized.min_file_size == 2 * 1024**2
    assert sized.max_total_file_size == 200 * 1024**2

    unlimited = UploadConfig(upload_url="/api/uppy5-uploader", max_file_size=None)
    assert unlimited.max_file_size is None


def test_upload_config_accepts_snake_case_and_camel_case() -> None:
    from_snake = UploadConfig(
        upload_url="/api",
        auto_proceed=True,
        max_file_size=10,
        with_credentials=True,
        show_remove_button_after_complete=True,
        thumbnail_width=320,
    )
    from_camel = UploadConfig(
        uploadUrl="/api",
        autoProceed=True,
        maxFileSize=10,
        withCredentials=True,
        showRemoveButtonAfterComplete=True,
        thumbnailWidth=320,
    )
    assert from_snake.model_dump(by_alias=True) == from_camel.model_dump(by_alias=True)


@pytest.mark.parametrize(
    "invalid_kwargs",
    [
        {"uploadUrl": "/api", "max_number_of_files": -1},
        {"uploadUrl": "/api", "min_number_of_files": -2},
        {"uploadUrl": "/api", "timeout": -1},
        {"uploadUrl": "/api", "limit": -1},
        {"uploadUrl": "/api", "headers": {"X-Token": 123}},
        {"uploadUrl": "/api", "thumbnail_width": 0},
        {"uploadUrl": "/api", "thumbnail_width": -10},
        {"uploadUrl": "/api", "thumbnail_height": 0},
        {"uploadUrl": "/api", "thumbnail_height": -5},
        {"uploadUrl": "/api", "thumbnail_type": "image/gif"},
        {"uploadUrl": "/api", "max_number_of_files": 1, "min_number_of_files": 3},
        {"uploadUrl": "/api", "unknown_option": True},
        {"uploadUrl": "/api", "size": {"invalid_key": 100}},
        {"uploadUrl": "/api", "localeString": {"invalidKey": "text"}},
    ],
)
def test_upload_config_rejects_invalid_inputs(invalid_kwargs: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        UploadConfig.model_validate(invalid_kwargs)


def test_nested_models_and_serializers() -> None:
    from_instances = du.Upload(
        size=SizeConfig(width=480, height="60vh"),
        locale_string=LocaleStringConfig(dropPasteFiles="Drop here", dropHint="Release files"),
    )
    from_dicts = du.Upload(
        size={"width": 480, "height": "60vh"},
        locale_string={"dropPasteFiles": "Drop here", "dropHint": "Release files"},
    )
    assert vars(from_instances)["size"] == {"width": 480, "height": "60vh"}
    assert vars(from_dicts)["size"] == {"width": 480, "height": "60vh"}
    assert vars(from_instances)["localeString"] == {
        "dropPasteFiles": "Drop here",
        "dropHint": "Release files",
    }
    assert vars(from_dicts)["localeString"] == {
        "dropPasteFiles": "Drop here",
        "dropHint": "Release files",
    }

    reset_defaults = du.Upload(size=None, locale_string=None)
    assert vars(reset_defaults)["size"] == {"width": "100%", "height": "100%"}
    assert vars(reset_defaults)["localeString"] is None


def test_upload_component_id_and_upload_id_generation() -> None:
    default_comp = du.Upload()
    assert vars(default_comp)["id"] == "uppy5-uploader"
    UUID(vars(default_comp)["uploadId"])

    none_id_comp = du.Upload("positional-id", upload_id=None)
    assert vars(none_id_comp)["id"] == "positional-id"
    UUID(vars(none_id_comp)["uploadId"])

    explicit_comp = du.Upload(id="keyword-id", upload_id="session-42")
    assert vars(explicit_comp)["id"] == "keyword-id"
    assert vars(explicit_comp)["uploadId"] == "session-42"


def test_upload_signature_and_stub_stay_in_sync() -> None:
    sig = inspect.signature(du.Upload)
    expected_fields = [k for k in UploadConfig.model_fields if k != "upload_url"]
    assert list(sig.parameters.keys()) == expected_fields
    assert stub_path.read_text(encoding="utf-8") == render_stub()


def test_xhr_upload_options_passed_to_component() -> None:
    comp = du.Upload(
        timeout=0,
        limit=2,
        headers={"Authorization": "Bearer secret", "X-CSRF-Token": "abc"},
        with_credentials=True,
    )
    props = vars(comp)
    assert props["timeout"] == 0
    assert props["limit"] == 2
    assert props["headers"] == {"Authorization": "Bearer secret", "X-CSRF-Token": "abc"}
    assert props["withCredentials"] is True


def test_dashboard_ui_options_passed_to_component() -> None:
    comp = du.Upload(
        disable_thumbnail_generator=False,
        thumbnail_width=None,
        thumbnail_height=180,
        thumbnail_type="image/webp",
        show_remove_button_after_complete=True,
        disable_informer=True,
        hide_progress_after_finish=True,
        show_native_photo_camera_button=True,
        show_native_video_camera_button=True,
    )
    props = vars(comp)
    assert props["thumbnailWidth"] is None
    assert props["thumbnailHeight"] == 180
    assert props["thumbnailType"] == "image/webp"
    assert props["showRemoveButtonAfterComplete"] is True
    assert props["disableInformer"] is True
    assert props["hideProgressAfterFinish"] is True
    assert props["showNativePhotoCameraButton"] is True
    assert props["showNativeVideoCameraButton"] is True


def test_component_exposes_callback_props() -> None:
    comp = du.Upload()
    prop_names = set(comp._prop_names)
    assert {"uploadedFiles", "failedFiles", "rejectedFiles", "isUploading"} <= prop_names
