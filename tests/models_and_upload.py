import inspect
from uuid import UUID

import pytest
from pydantic import ValidationError

import dash_uploader_uppy5 as du
from dash_uploader_uppy5.models import (
    DashboardConfig,
    LocaleStringConfig,
    RequestConfig,
    RestrictionsConfig,
    SizeConfig,
    StatusBarConfig,
    ThumbnailConfig,
    UploadConfig,
)
from devscripts.gen_upload_stub import render_stub, stub_path


def test_submodel_defaults_and_component_prop_flattening() -> None:
    cfg = UploadConfig(uploadUrl="/api/uppy5-uploader", uploadId="u-1")
    assert cfg.id == "uppy5-uploader"
    assert cfg.restrictions == RestrictionsConfig(max_file_size=1024, max_number_of_files=1)
    assert cfg.request == RequestConfig(timeout=30_000, limit=5)
    assert cfg.size == SizeConfig(width="100%", height="100%")
    assert cfg.thumbnail is False
    assert cfg.status_bar == StatusBarConfig()
    assert cfg.dashboard == DashboardConfig()

    props = cfg.to_component_props()
    assert props["maxFileSize"] == 1024**3
    assert props["minFileSize"] is None
    assert props["maxTotalFileSize"] is None
    assert props["maxNumberOfFiles"] == 1
    assert props["disableThumbnailGenerator"] is True
    assert props["disableStatusBar"] is False
    assert props["showNativePhotoCameraButton"] is False
    assert props["showNativeVideoCameraButton"] is False

    sized = UploadConfig(
        upload_url="/api/uppy5-uploader",
        restrictions={
            "max_file_size": 50,
            "min_file_size": 2,
            "max_total_file_size": 200,
        },
    ).to_component_props()
    assert sized["maxFileSize"] == 50 * 1024**2
    assert sized["minFileSize"] == 2 * 1024**2
    assert sized["maxTotalFileSize"] == 200 * 1024**2

    # Aggregate cap smaller than the default 1024 MB per-file cap remains valid
    batch_capped = UploadConfig(
        upload_url="/api/uppy5-uploader",
        restrictions={"max_number_of_files": 5, "max_total_file_size": 100},
    ).to_component_props()
    assert batch_capped["maxFileSize"] == 1024**3
    assert batch_capped["maxTotalFileSize"] == 100 * 1024**2

    unlimited = UploadConfig(
        upload_url="/api/uppy5-uploader",
        restrictions={"max_file_size": None, "max_number_of_files": None},
    ).to_component_props()
    assert unlimited["maxFileSize"] is None
    assert unlimited["maxNumberOfFiles"] is None


def test_upload_and_upload_lite_default_parity_and_distinct_ids() -> None:
    full_props = dict(vars(du.Upload(upload_id="shared-session")))
    lite_props = dict(vars(du.UploadLite(upload_id="shared-session")))

    assert full_props.pop("id") == "uppy5-uploader"
    assert lite_props.pop("id") == "uppy5-uploader-lite"
    assert full_props == lite_props


def test_upload_lite_forwards_all_options_and_rejects_unknown_kwargs() -> None:
    comp = du.UploadLite(
        "lite-custom",
        upload_id="lite-session",
        max_file_size=None,
        max_number_of_files=5,
        allowed_file_types=[".csv", "image/*"],
        selection_type="folders",
        auto_proceed=True,
        size={"width": 420, "height": "55vh"},
        theme="dark",
        note="Drop CSV folders",
        disabled=True,
        locale={"drop_paste_folders": "Drop folder here"},
    )
    props = vars(comp)
    assert props["id"] == "lite-custom"
    assert props["uploadId"] == "lite-session"
    assert props["maxFileSize"] is None
    assert props["maxNumberOfFiles"] == 5
    assert props["allowedFileTypes"] == [".csv", "image/*"]
    assert props["fileManagerSelectionType"] == "folders"
    assert props["autoProceed"] is True
    assert props["size"] == {"width": 420, "height": "55vh"}
    assert props["theme"] == "dark"
    assert props["note"] == "Drop CSV folders"
    assert props["disabled"] is True
    assert props["localeString"] == {"dropPasteFolders": "Drop folder here"}

    with pytest.raises(TypeError, match="unexpected keyword argument"):
        du.UploadLite(status_bar=False)  # type: ignore[call-arg]


def test_thumbnail_and_status_bar_tri_state_resolution() -> None:
    thumb_true = vars(du.Upload(thumbnail=True))
    assert thumb_true["disableThumbnailGenerator"] is False
    assert thumb_true["thumbnailWidth"] == 280
    assert thumb_true["thumbnailHeight"] is None
    assert thumb_true["thumbnailType"] == "image/jpeg"
    assert thumb_true["waitForThumbnailsBeforeUpload"] is False

    thumb_height_only = vars(
        du.Upload(thumbnail={"height": 180, "type": "image/webp", "wait_before_upload": True})
    )
    assert thumb_height_only["disableThumbnailGenerator"] is False
    assert thumb_height_only["thumbnailWidth"] is None
    assert thumb_height_only["thumbnailHeight"] == 180
    assert thumb_height_only["thumbnailType"] == "image/webp"
    assert thumb_height_only["waitForThumbnailsBeforeUpload"] is True

    thumb_model = vars(du.Upload(thumbnail=ThumbnailConfig(width=360)))
    assert thumb_model["thumbnailWidth"] == 360
    assert thumb_model["thumbnailHeight"] is None

    no_status_bar = vars(du.Upload(status_bar=False))
    assert no_status_bar["disableStatusBar"] is True

    custom_status_bar = vars(
        du.Upload(
            status_bar=StatusBarConfig(
                hide_upload_button=True,
                hide_progress_details=True,
                hide_progress_after_finish=True,
                disable_done_button=True,
            )
        )
    )
    assert custom_status_bar["disableStatusBar"] is False
    assert custom_status_bar["hideUploadButton"] is True
    assert custom_status_bar["hideProgressDetails"] is True
    assert custom_status_bar["hideProgressAfterFinish"] is True
    assert custom_status_bar["disableDoneButton"] is True


@pytest.mark.parametrize(
    ("camera_mode", "expected_photo", "expected_video"),
    [
        (None, False, False),
        ("photo", True, False),
        ("video", False, True),
        ("both", True, True),
    ],
)
def test_dashboard_request_size_and_locale_blocks(
    camera_mode: str | None, expected_photo: bool, expected_video: bool
) -> None:
    from_models = du.Upload(
        upload_id="s1",
        size=SizeConfig(width=480, height="60vh"),
        request=RequestConfig(
            timeout=0,
            limit=2,
            headers={"Authorization": "Bearer secret"},
            with_credentials=True,
        ),
        dashboard=DashboardConfig(
            selection_type="both",
            native_camera=camera_mode,  # type: ignore[arg-type]
            single_file_full_screen=True,
            show_remove_button_after_complete=True,
            hide_retry_button=True,
            hide_cancel_button=True,
            note="Max 1 GB",
            disable_informer=True,
        ),
        locale=LocaleStringConfig(drop_paste_files="Drop here", drop_hint="Release files"),
    )
    from_dicts = du.Upload(
        upload_id="s1",
        size={"width": 480, "height": "60vh"},
        request={
            "timeout": 0,
            "limit": 2,
            "headers": {"Authorization": "Bearer secret"},
            "with_credentials": True,
        },
        dashboard={
            "selection_type": "both",
            "native_camera": camera_mode,  # type: ignore[typeddict-item]
            "single_file_full_screen": True,
            "show_remove_button_after_complete": True,
            "hide_retry_button": True,
            "hide_cancel_button": True,
            "note": "Max 1 GB",
            "disable_informer": True,
        },
        locale={"dropPasteFiles": "Drop here", "dropHint": "Release files"},  # type: ignore[typeddict-unknown-key]
    )
    assert vars(from_models) == vars(from_dicts)
    props = vars(from_models)
    assert props["timeout"] == 0
    assert props["limit"] == 2
    assert props["headers"] == {"Authorization": "Bearer secret"}
    assert props["withCredentials"] is True
    assert props["showNativePhotoCameraButton"] is expected_photo
    assert props["showNativeVideoCameraButton"] is expected_video
    assert props["localeString"] == {"dropPasteFiles": "Drop here", "dropHint": "Release files"}

    reset = vars(
        du.Upload(
            size=None,
            restrictions=None,
            request=None,
            dashboard=None,
            locale={},
        )
    )
    assert reset["size"] == {"width": "100%", "height": "100%"}
    assert reset["localeString"] is None


@pytest.mark.parametrize(
    "invalid_kwargs",
    [
        {"uploadUrl": "/api", "restrictions": {"max_file_size": 0}},
        {"uploadUrl": "/api", "restrictions": {"min_file_size": 0}},
        {"uploadUrl": "/api", "restrictions": {"max_total_file_size": -1}},
        {"uploadUrl": "/api", "restrictions": {"max_number_of_files": 0}},
        {"uploadUrl": "/api", "restrictions": {"min_number_of_files": -2}},
        {"uploadUrl": "/api", "restrictions": {"allowed_file_types": []}},
        {"uploadUrl": "/api", "restrictions": {"max_file_size": 5, "min_file_size": 10}},
        {"uploadUrl": "/api", "restrictions": {"max_total_file_size": 5, "min_file_size": 10}},
        {
            "uploadUrl": "/api",
            "restrictions": {"max_number_of_files": 1, "min_number_of_files": 3},
        },
        {
            "uploadUrl": "/api",
            "restrictions": {
                "min_number_of_files": 3,
                "min_file_size": 50,
                "max_total_file_size": 100,
            },
        },
        {"uploadUrl": "/api", "request": {"timeout": -1}},
        {"uploadUrl": "/api", "request": {"limit": -1}},
        {"uploadUrl": "/api", "request": {"headers": {"X-Token": 123}}},
        {"uploadUrl": "/api", "thumbnail": {"width": 0}},
        {"uploadUrl": "/api", "thumbnail": {"height": -5}},
        {"uploadUrl": "/api", "thumbnail": {"type": "image/gif"}},
        {"uploadUrl": "/api", "thumbnail": {"width": 300, "height": 180}},
        {"uploadUrl": "/api", "thumbnail": None},
        {"uploadUrl": "/api", "thumbnail": 123},
        {"uploadUrl": "/api", "status_bar": None},
        {"uploadUrl": "/api", "status_bar": 123},
        {"uploadUrl": "/api", "auto_proceed": True, "status_bar": {"hide_upload_button": True}},
        {
            "uploadUrl": "/api",
            "auto_clear_on_complete": True,
            "dashboard": {"show_remove_button_after_complete": True},
        },
        {
            "uploadUrl": "/api",
            "dashboard": {"show_selected_files": False, "single_file_full_screen": True},
        },
        {
            "uploadUrl": "/api",
            "dashboard": {"show_selected_files": False, "show_remove_button_after_complete": True},
        },
        {"uploadUrl": "/api", "dashboard": {"show_selected_files": False}, "thumbnail": True},
        {
            "uploadUrl": "/api",
            "dashboard": {"hide_drag_over_hint": True},
            "locale": {"drop_hint": "Drop here"},
        },
        {"uploadUrl": "/api", "unknown_option": True},
        {"uploadUrl": "/api", "size": {"invalid_key": 100}},
        {"uploadUrl": "/api", "locale": {"invalidKey": "text"}},
        {"uploadUrl": "/api", "dashboard": {"unknown_flag": True}},
    ],
)
def test_upload_config_rejects_invalid_and_conflicting_inputs(
    invalid_kwargs: dict[str, object],
) -> None:
    with pytest.raises(ValidationError):
        UploadConfig.model_validate(invalid_kwargs)


def test_upload_component_id_and_upload_id_generation() -> None:
    default_comp = du.Upload()
    assert vars(default_comp)["id"] == "uppy5-uploader"
    UUID(vars(default_comp)["uploadId"])

    default_lite = du.UploadLite()
    assert vars(default_lite)["id"] == "uppy5-uploader-lite"
    UUID(vars(default_lite)["uploadId"])

    none_id_comp = du.Upload("positional-id", upload_id=None)
    assert vars(none_id_comp)["id"] == "positional-id"
    UUID(vars(none_id_comp)["uploadId"])

    explicit_comp = du.UploadLite(id="keyword-id", upload_id="session-42")
    assert vars(explicit_comp)["id"] == "keyword-id"
    assert vars(explicit_comp)["uploadId"] == "session-42"


def test_signatures_exports_and_stub_stay_in_sync() -> None:
    upload_sig = inspect.signature(du.Upload)
    expected_upload_fields = [k for k in UploadConfig.model_fields if k != "upload_url"]
    assert list(upload_sig.parameters.keys()) == expected_upload_fields
    assert upload_sig.parameters["status_bar"].default is True
    assert upload_sig.parameters["thumbnail"].default is False

    lite_sig = inspect.signature(du.UploadLite)
    assert lite_sig.parameters["id"].default == "uppy5-uploader-lite"
    assert lite_sig.parameters["max_file_size"].default == 1024
    assert lite_sig.parameters["max_number_of_files"].default == 1

    assert {
        "Upload",
        "UploadLite",
        "UploadConfig",
        "SizeConfig",
        "LocaleStringConfig",
        "RestrictionsConfig",
        "RequestConfig",
        "ThumbnailConfig",
        "StatusBarConfig",
        "DashboardConfig",
    } <= set(du.__all__)
    assert stub_path.read_text(encoding="utf-8") == render_stub()


def test_component_exposes_callback_props() -> None:
    comp = du.Upload()
    prop_names = set(comp._prop_names)
    assert {"uploadedFiles", "failedFiles", "rejectedFiles", "isUploading"} <= prop_names
