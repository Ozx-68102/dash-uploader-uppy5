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
