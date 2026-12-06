import io
from pathlib import Path

import pytest
from dash import Dash
from flask import Response, jsonify

import dash_uploader_uppy5 as du
import dash_uploader_uppy5.settings as settings
from dash_uploader_uppy5.uploadhandler import UploadHandler


@pytest.mark.parametrize(
    ("use_upload_id", "raw_upload_id", "expected_sub", "filename", "expected_saved"),
    [
        (True, "abc", "abc", "a.csv", "a.csv"),
        (False, "abc", "", "a.csv", "a.csv"),
        (True, "a/b", "b", "a.csv", "a.csv"),
        (True, "x:y", "x_y", "a.csv", "a.csv"),
        (True, None, "", "a.csv", "a.csv"),
        (True, "", "", "a.csv", "a.csv"),
        (False, None, "", "a.csv", "a.csv"),
        (True, "abc", "abc", "../../evil.csv", "evil.csv"),
        (True, "abc", "abc", "dir/sub.csv", "sub.csv"),
    ],
)
def test_upload_handler_paths_and_response(
    tmp_path: Path,
    use_upload_id: bool,
    raw_upload_id: str | None,
    expected_sub: str,
    filename: str,
    expected_saved: str,
) -> None:
    app = Dash(__name__)
    app.layout = []
    du.configurator(app, tmp_path, use_upload_id=use_upload_id)

    form_data: dict[str, object] = {"file": (io.BytesIO(b"col1,col2\n1,2\n"), filename)}
    if raw_upload_id is not None:
        form_data["uploadId"] = raw_upload_id

    resp = app.server.test_client().post(
        "/api/uppy5-uploader",
        data=form_data,
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    assert resp.get_json() == {
        "status": "ok",
        "filename": expected_saved,
        "upload_id": expected_sub,
    }

    expected_file = (
        tmp_path / expected_sub / expected_saved if expected_sub else tmp_path / expected_saved
    )
    assert expected_file.read_bytes() == b"col1,col2\n1,2\n"


def test_upload_handler_rejects_missing_or_empty_file(tmp_path: Path) -> None:
    app = Dash(__name__)
    app.layout = []
    du.configurator(app, str(tmp_path))
    client = app.server.test_client()

    assert client.post("/api/uppy5-uploader", data={}).status_code == 400
    assert (
        client.post(
            "/api/uppy5-uploader",
            data={"file": (io.BytesIO(b""), "")},
            content_type="multipart/form-data",
        ).status_code
        == 400
    )


def test_configurator_preserves_custom_handler_and_prefixes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "upload_api", "/api/uppy5-uploader")
    monkeypatch.setattr(settings, "requests_pathname_prefix", "/")
    monkeypatch.setattr(settings, "routes_pathname_prefix", "/")

    class CustomHandler(UploadHandler):
        def upload(self) -> Response:
            return jsonify({"status": "ok", "filename": "from_custom.csv"})

    app = Dash(
        __name__,
        routes_pathname_prefix="/subapp/",
        requests_pathname_prefix="/proxy/subapp/",
    )
    app.layout = []
    du.configurator(
        app,
        tmp_path,
        upload_api="/custom-upload",
        upload_handler=CustomHandler,
    )

    comp = du.Upload()
    assert vars(comp)["uploadUrl"] == "/proxy/subapp/custom-upload"

    resp = app.server.test_client().post(
        "/subapp/custom-upload",
        data={"file": (io.BytesIO(b"data"), "input.csv")},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok", "filename": "from_custom.csv"}


def test_upload_handler_preserves_and_disables_last_modified(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "upload_api", "/api/uppy5-uploader")
    monkeypatch.setattr(settings, "requests_pathname_prefix", "/")
    monkeypatch.setattr(settings, "routes_pathname_prefix", "/")

    target_ms = 1_700_000_123_456  # 2023-11-14T22:15:23.456Z

    app = Dash(__name__)
    app.layout = []
    du.configurator(app, tmp_path, use_upload_id=False, preserve_last_modified=True)
    resp = app.server.test_client().post(
        "/api/uppy5-uploader",
        data={"file": (io.BytesIO(b"ts"), "preserved.csv"), "lastModified": str(target_ms)},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    saved = tmp_path / "preserved.csv"
    assert abs(saved.stat().st_mtime - (target_ms / 1000)) < 0.002

    app_disabled = Dash(__name__)
    app_disabled.layout = []
    du.configurator(app_disabled, tmp_path, use_upload_id=False, preserve_last_modified=False)
    resp_disabled = app_disabled.server.test_client().post(
        "/api/uppy5-uploader",
        data={"file": (io.BytesIO(b"ts"), "unmodified.csv"), "lastModified": str(target_ms)},
        content_type="multipart/form-data",
    )
    assert resp_disabled.status_code == 200
    saved_disabled = tmp_path / "unmodified.csv"
    assert abs(saved_disabled.stat().st_mtime - (target_ms / 1000)) > 10_000


@pytest.mark.parametrize(
    "invalid_last_modified",
    [
        "",
        "-1",
        "-1700000000000",
        "NaN",
        "inf",
        "1700000000000.5",
        "1e12",
        "253402300800000",
        "9" * 40,
        "१२३४५",
        "not-a-timestamp",
    ],
)
def test_upload_handler_ignores_invalid_last_modified(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, invalid_last_modified: str
) -> None:
    monkeypatch.setattr(settings, "upload_api", "/api/uppy5-uploader")
    monkeypatch.setattr(settings, "requests_pathname_prefix", "/")
    monkeypatch.setattr(settings, "routes_pathname_prefix", "/")

    app = Dash(__name__)
    app.layout = []
    du.configurator(app, tmp_path, use_upload_id=False)
    resp = app.server.test_client().post(
        "/api/uppy5-uploader",
        data={"file": (io.BytesIO(b"ok"), "safe.csv"), "lastModified": invalid_last_modified},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    assert (tmp_path / "safe.csv").read_bytes() == b"ok"


def test_configurator_supports_two_arg_custom_handler_subclass(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "upload_api", "/api/uppy5-uploader")
    monkeypatch.setattr(settings, "requests_pathname_prefix", "/")
    monkeypatch.setattr(settings, "routes_pathname_prefix", "/")

    class LegacySubHandler(UploadHandler):
        def __init__(self, folder: str | Path, use_upload_id: bool = True) -> None:
            super().__init__(folder=folder, use_upload_id=use_upload_id)

    app = Dash(__name__)
    app.layout = []
    du.configurator(
        app,
        tmp_path,
        use_upload_id=False,
        upload_handler=LegacySubHandler,
        preserve_last_modified=False,
    )
    resp = app.server.test_client().post(
        "/api/uppy5-uploader",
        data={"file": (io.BytesIO(b"legacy"), "legacy.csv"), "lastModified": "1700000123456"},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    assert abs((tmp_path / "legacy.csv").stat().st_mtime - 1_700_000_123.456) > 10_000


def test_upload_handler_preserves_and_disables_relative_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "upload_api", "/api/uppy5-uploader")
    monkeypatch.setattr(settings, "requests_pathname_prefix", "/")
    monkeypatch.setattr(settings, "routes_pathname_prefix", "/")

    target_ms = 1_700_000_555_000

    app = Dash(__name__)
    app.layout = []
    du.configurator(app, tmp_path, use_upload_id=True, preserve_relative_path=True)
    client = app.server.test_client()

    resp_a = client.post(
        "/api/uppy5-uploader",
        data={
            "file": (io.BytesIO(b"alpha"), "data.csv"),
            "uploadId": "batch1",
            "relativePath": "project/sub_a/data.csv",
            "lastModified": str(target_ms),
        },
        content_type="multipart/form-data",
    )
    resp_b = client.post(
        "/api/uppy5-uploader",
        data={
            "file": (io.BytesIO(b"beta"), "data.csv"),
            "uploadId": "batch1",
            "relativePath": "/project/sub:b/data.csv",
        },
        content_type="multipart/form-data",
    )
    assert resp_a.status_code == 200
    assert resp_a.get_json() == {
        "status": "ok",
        "filename": "project/sub_a/data.csv",
        "upload_id": "batch1",
    }
    assert resp_b.status_code == 200
    assert resp_b.get_json() == {
        "status": "ok",
        "filename": "project/sub_b/data.csv",
        "upload_id": "batch1",
    }

    file_a = tmp_path / "batch1" / "project" / "sub_a" / "data.csv"
    file_b = tmp_path / "batch1" / "project" / "sub_b" / "data.csv"
    assert file_a.read_bytes() == b"alpha"
    assert file_b.read_bytes() == b"beta"
    assert abs(file_a.stat().st_mtime - (target_ms / 1000)) < 0.002

    flat_dir = tmp_path / "flat"
    app_flat = Dash(__name__)
    app_flat.layout = []
    du.configurator(app_flat, flat_dir, use_upload_id=False, preserve_relative_path=False)
    resp_flat = app_flat.server.test_client().post(
        "/api/uppy5-uploader",
        data={
            "file": (io.BytesIO(b"gamma"), "data.csv"),
            "relativePath": "project/sub_a/data.csv",
        },
        content_type="multipart/form-data",
    )
    assert resp_flat.status_code == 200
    assert resp_flat.get_json() == {"status": "ok", "filename": "data.csv", "upload_id": ""}
    assert (flat_dir / "data.csv").read_bytes() == b"gamma"
    assert not (flat_dir / "project").exists()


@pytest.mark.parametrize(
    "ignored_or_unsafe_relative_path",
    [
        "",
        "null",
        "undefined",
        "plain.csv",
        "../../etc/passwd",
        "project/../../outside.csv",
        r"..\outside.csv",
        "C:/Windows/win.ini",
        r"D:\secret\win.ini",
        "//server/share/data.csv",
        "project//data.csv",
        "project/./data.csv",
        "project/sub/",
        "project\x00/data.csv",
        "/".join(["d"] * 65 + ["data.csv"]),
    ],
)
def test_upload_handler_ignores_non_nested_or_unsafe_relative_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ignored_or_unsafe_relative_path: str
) -> None:
    monkeypatch.setattr(settings, "upload_api", "/api/uppy5-uploader")
    monkeypatch.setattr(settings, "requests_pathname_prefix", "/")
    monkeypatch.setattr(settings, "routes_pathname_prefix", "/")

    target_dir = tmp_path / "uploads"
    app = Dash(__name__)
    app.layout = []
    du.configurator(app, target_dir, use_upload_id=False)
    resp = app.server.test_client().post(
        "/api/uppy5-uploader",
        data={
            "file": (io.BytesIO(b"safe"), "data.csv"),
            "relativePath": ignored_or_unsafe_relative_path,
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok", "filename": "data.csv", "upload_id": ""}
    assert (target_dir / "data.csv").read_bytes() == b"safe"
    assert list(target_dir.iterdir()) == [target_dir / "data.csv"]


def test_configurator_supports_three_arg_custom_handler_with_preserve_relative_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "upload_api", "/api/uppy5-uploader")
    monkeypatch.setattr(settings, "requests_pathname_prefix", "/")
    monkeypatch.setattr(settings, "routes_pathname_prefix", "/")

    class ThreeArgSubHandler(UploadHandler):
        def __init__(
            self,
            folder: str | Path,
            use_upload_id: bool = True,
            preserve_last_modified: bool = True,
        ) -> None:
            super().__init__(
                folder=folder,
                use_upload_id=use_upload_id,
                preserve_last_modified=preserve_last_modified,
            )

    app = Dash(__name__)
    app.layout = []
    du.configurator(
        app,
        tmp_path,
        use_upload_id=False,
        upload_handler=ThreeArgSubHandler,
        preserve_relative_path=False,
    )
    resp = app.server.test_client().post(
        "/api/uppy5-uploader",
        data={
            "file": (io.BytesIO(b"sub"), "report.csv"),
            "relativePath": "nested/report.csv",
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok", "filename": "report.csv", "upload_id": ""}
    assert (tmp_path / "report.csv").read_bytes() == b"sub"
