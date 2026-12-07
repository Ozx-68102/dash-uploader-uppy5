import importlib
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
    from_snake = UploadConfig(upload_url="/api", auto_proceed=True, max_file_size=10)
    from_camel = UploadConfig(uploadUrl="/api", autoProceed=True, maxFileSize=10)
    assert from_snake.model_dump(by_alias=True) == from_camel.model_dump(by_alias=True)


@pytest.mark.parametrize(
    "invalid_kwargs",
    [
        {"uploadUrl": "/api", "max_number_of_files": -1},
        {"uploadUrl": "/api", "min_number_of_files": -2},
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
        locale_string=LocaleStringConfig(dropPasteFiles="Drop here"),
    )
    from_dicts = du.Upload(
        size={"width": 480, "height": "60vh"},
        locale_string={"dropPasteFiles": "Drop here"},
    )
    assert vars(from_instances)["size"] == {"width": 480, "height": "60vh"}
    assert vars(from_dicts)["size"] == {"width": 480, "height": "60vh"}
    assert vars(from_instances)["localeString"] == {"dropPasteFiles": "Drop here"}
    assert vars(from_dicts)["localeString"] == {"dropPasteFiles": "Drop here"}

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


def test_upload_signature_exports_and_stub_stay_in_sync() -> None:
    sig = inspect.signature(du.Upload)
    expected_fields = [k for k in UploadConfig.model_fields if k != "upload_url"]
    assert list(sig.parameters.keys()) == expected_fields
    assert set(du.__all__) == {
        "LocaleStringConfig",
        "SizeConfig",
        "Upload",
        "UploadHandler",
        "configurator",
    }
    assert not hasattr(du, "UploadConfig")
    assert stub_path.read_text(encoding="utf-8") == render_stub()


def test_import_emits_future_warning() -> None:
    with pytest.warns(FutureWarning, match=r"pip install dash-uploader-uppy"):
        importlib.reload(du)
