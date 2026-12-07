# dash-uploader-uppy

![PyPI](https://img.shields.io/pypi/v/dash-uploader-uppy?style=flat-square&logo=pypi&logoColor=white)
![Python](https://img.shields.io/pypi/pyversions/dash-uploader-uppy?style=flat-square&logo=python&logoColor=white)
![Downloads](https://img.shields.io/pypi/dm/dash-uploader-uppy?style=flat-square&color=blueviolet)
![Static Badge](https://img.shields.io/badge/license-MIT-green)

A modern [Dash](https://dash.plotly.com) file uploader component powered by [Uppy](https://uppy.io/).

## Features

- **Blazing Fast**: Validated to upload **almost 1.4GB in seconds**. Uses binary streaming (XHR) to bypass legacy chunking overheads.
- **Modern UI**: Built with [Uppy](https://uppy.io/) `Dashboard` with a sleek, responsive interface and automatic Dark Mode.
- **Large File Support**: Handles large file uploads efficiently via Flask streaming (`Werkzeug`).
- **Customizable**: Configurable file restrictions (size, type, count) directly from Python.

## Installation
```bash
pip install dash-uploader-uppy
```

## Usage

See [usage.py](https://github.com/Ozx-68102/dash-uploader-uppy/blob/main/usage.py) or example below.

```python
import dash
from dash import html, Input, Output, no_update

import dash_uploader_uppy as du

app = dash.Dash(__name__)

# Configure the upload folder
du.configurator(app, folder='uploads')

app.layout = html.Div([
    html.H1('Dash Application'),
    du.UploadLite(
        id='uploader',
        max_file_size=1024,  # in Megabyte, 1GB
        allowed_file_types=['.csv'],
        theme='auto',
        upload_id='files'
    ),
    html.Div(id="output-zone")
])


# Handle the callback
@app.callback(
    Output("output-zone", "children"),
    [
        Input("uploader", "uploadedFiles"),
        Input("uploader", "failedFiles")
    ],
    prevent_initial_call=True
)
def handle_upload(uploaded_files, failed_files):
    if uploaded_files:
        last_file = uploaded_files[-1]
        server_name = last_file['response']['filename']
        return f"Uploaded: {server_name}"

    if failed_files:
        return f"Error: {failed_files[0]['error']}"

    return no_update


if __name__ == '__main__':
    app.run()
```

## `du.configurator`

| Parameter                | Type in Python                | Default    | Description                                                                                                                                     |
|--------------------------|-------------------------------|------------|-------------------------------------------------------------------------------------------------------------------------------------------------|
| `app`                    | `dash.Dash`                   | (Required) | The Dash application instance.                                                                                                                  |
| `folder`                 | `str \| os.PathLike[str]`     | (Required) | Destination directory where uploaded files are stored.                                                                                          |
| `use_upload_id`          | `bool`                        | `True`     | Save files inside `<folder>/<upload_id>/` when `True`, or directly inside `<folder>/` when `False`.                                             |
| `upload_api`             | `str \| None`                 | `None`     | Custom route path for the upload endpoint. `None` uses `settings.upload_api` (`"/api/uppy-uploader"`).                                          |
| `upload_handler`         | `type[UploadHandler] \| None` | `None`     | Custom `UploadHandler` subclass to override filename sanitization, path resolution or upload handling.                                          |
| `preserve_last_modified` | `bool`                        | `True`     | Set the saved file's disk `mtime` to the client file's `File.lastModified` timestamp via `os.utime`. Set `False` to keep the server write time. |
| `preserve_relative_path` | `bool`                        | `True`     | Recreate sanitized client subdirectories under the upload target when uploading folders (`file.meta.relativePath`). Set `False` to save flat.   |

## API Parameters

`du.UploadLite` exposes common options directly for everyday setups. `du.Upload` groups full Uppy controls into modular config blocks (`restrictions`, `request`, `thumbnail`, `status_bar`, `dashboard`, `locale`), accepting either a Pydantic `*Config` instance or a `dict`. Both functions render the same Uppy `Dashboard`, share identical defaults, and support the same callback and trigger properties. Config blocks are frozen Pydantic models, so one instance can be passed to several uploaders.

### `du.UploadLite`

| Parameter             | Type in Python                                  | Default                 | Description                                                                                                                |
|-----------------------|-------------------------------------------------|-------------------------|----------------------------------------------------------------------------------------------------------------------------|
| `id`                  | `str`                                           | `"uppy-uploader-lite"`  | Component ID used in Dash callbacks.                                                                                       |
| `upload_id`           | `str \| None`                                   | `None` (UUID4)          | Custom upload session identifier. Used as the subfolder name when `use_upload_id=True` in `du.configurator()`.             |
| `max_file_size`       | `int \| None`                                   | `1024`                  | Maximum file size in **Megabytes** per file (`None` for no limit).                                                         |
| `max_number_of_files` | `int \| None`                                   | `1`                     | Maximum number of files that can be selected (`None` for no limit).                                                        |
| `allowed_file_types`  | `list[str] \| None`                             | `None`                  | Wildcards (`["image/*"]`), exact MIME types (`["image/jpeg"]`), or extensions (`[".csv"]`).                                |
| `selection_type`      | `Literal["files", "folders", "both"]`           | `"files"`               | File manager selection mode when browsing local files.                                                                     |
| `auto_proceed`        | `bool`                                          | `False`                 | Start uploading as soon as files are added. Incompatible with `uploadTrigger` (returns error via `uploadStatus`).          |
| `size`                | `SizeConfig \| SizeDict \| None`                | `None`                  | Dashboard dimensions (`width`, `height`). `None` expands to `{"width": "100%", "height": "100%"}` to fill the container.   |
| `theme`               | `Literal["auto", "light", "dark"]`              | `"auto"`                | Dashboard color theme (`"auto"` follows system preference).                                                                |
| `note`                | `str \| None`                                   | `None`                  | Helper text displayed inside the Dashboard UI.                                                                             |
| `disabled`            | `bool`                                          | `False`                 | Gray out the Dashboard and disable user interaction.                                                                       |
| `locale`              | `LocaleStringConfig \| LocaleStringDict \| None`| `None`                  | Partial Dashboard label overrides. Omitted keys keep Uppy defaults.                                                        |

### `du.Upload`

```python
du.Upload(
    id="uploader",
    auto_proceed=False,
    restrictions=du.RestrictionsConfig(max_file_size=500, max_number_of_files=5),
    request=du.RequestConfig(timeout=60_000, headers={"X-Requested-With": "XMLHttpRequest"}),
    thumbnail=True,
    status_bar=du.StatusBarConfig(hide_progress_after_finish=True),
    dashboard=du.DashboardConfig(selection_type="both", show_remove_button_after_complete=True),
)
```

When `app.layout` is a component tree, Dash builds it once at startup and serves the same tree to every visitor. Do not put per-user values such as CSRF or session tokens into `headers` there. Build the layout in a function (`app.layout = serve_layout`) or set `headers` from a callback (see [Updating options from callbacks](#updating-options-from-callbacks)).

| Parameter                       | Type in Python                                   | Default            | Description                                                                                                                                      |
|---------------------------------|--------------------------------------------------|--------------------|--------------------------------------------------------------------------------------------------------------------------------------------------|
| `id`                            | `str`                                            | `"uppy-uploader"`  | Component ID used in Dash callbacks.                                                                                                             |
| `upload_id`                     | `str \| None`                                    | `None` (UUID4)     | Custom upload session identifier. Affects subfolder creation via `use_upload_id` in `du.configurator()`.                                         |
| `auto_proceed`                  | `bool`                                           | `False`            | Start uploading as soon as files are added. Incompatible with `uploadTrigger` and `hide_upload_button=True`.                                     |
| `auto_clear_on_complete`        | `bool`                                           | `False`            | Clear all files when an upload batch completes, after reporting `uploadedFiles` and `failedFiles`. Incompatible with retry and per-file remove.  |
| `allow_multiple_upload_batches` | `bool`                                           | `True`             | Allow selecting and uploading additional batches after one finishes.                                                                             |
| `disabled`                      | `bool`                                           | `False`            | Gray out the Dashboard and disable user interaction.                                                                                             |
| `theme`                         | `Literal["auto", "light", "dark"]`               | `"auto"`           | Dashboard color theme (`"auto"` follows system preference).                                                                                      |
| `size`                          | `SizeConfig \| SizeDict \| None`                 | `None`             | Dashboard dimensions (`width`, `height`). `None` expands to `{"width": "100%", "height": "100%"}` (accepts `int` pixels or CSS length strings).  |
| `restrictions`                  | `RestrictionsConfig \| RestrictionsDict \| None` | `None`             | Client-side file size, count, and type rules. `None` uses `RestrictionsConfig()` defaults (`1024` MB max size, `1` file).                        |
| `request`                       | `RequestConfig \| RequestDict \| None`           | `None`             | Upload request timeout, concurrency limit, custom headers, and credentials. `None` uses `RequestConfig()` defaults.                              |
| `thumbnail`                     | `bool \| ThumbnailConfig \| ThumbnailDict`       | `False`            | `False` disables thumbnail generation, `True` enables default 280px JPEG thumbnails, or pass `ThumbnailConfig` / `dict` to customize.            |
| `status_bar`                    | `bool \| StatusBarConfig \| StatusBarDict`       | `True`             | `False` disables the status bar completely, `True` enables defaults, or pass `StatusBarConfig` / `dict` to customize status bar controls.        |
| `dashboard`                     | `DashboardConfig \| DashboardDict \| None`       | `None`             | Selection mode, mobile camera buttons, file list options, retry/cancel buttons, note, notification bar, and drag-over hint.                      |
| `locale`                        | `LocaleStringConfig \| LocaleStringDict \| None` | `None`             | Partial Dashboard label overrides.                                                                                                               |

### Config Blocks

#### `du.RestrictionsConfig`

All size fields are positive integers in **Megabytes** (`None` removes the limit).

| Field                 | Type                | Default | Description                                                                          |
|-----------------------|---------------------|---------|--------------------------------------------------------------------------------------|
| `max_file_size`       | `int \| None`       | `1024`  | Maximum size in MB for each individual file.                                         |
| `min_file_size`       | `int \| None`       | `None`  | Minimum size in MB for each individual file.                                         |
| `max_total_file_size` | `int \| None`       | `None`  | Maximum combined size in MB across all selected files.                               |
| `max_number_of_files` | `int \| None`       | `1`     | Maximum number of files that can be selected.                                        |
| `min_number_of_files` | `int \| None`       | `None`  | Minimum number of files required before starting upload.                             |
| `allowed_file_types`  | `list[str] \| None` | `None`  | Non-empty list of MIME wildcards (`"image/*"`), MIME types, or extensions (`".jpg"`).|

#### `du.RequestConfig`

| Field              | Type                      | Default | Description                                                                         |
|--------------------|---------------------------|---------|-------------------------------------------------------------------------------------|
| `timeout`          | `int`                     | `30000` | Upload stall timeout in milliseconds (`0` disables timeout).                        |
| `limit`            | `int`                     | `5`     | Maximum concurrent file uploads (`0` for no limit). Applied when component mounts.  |
| `headers`          | `dict[str, str] \| None`  | `None`  | Custom HTTP headers sent with each upload request.                                  |
| `with_credentials` | `bool`                    | `False` | Send cookies and authorization headers on cross-origin upload requests.             |

#### `du.ThumbnailConfig`

Pass to `thumbnail=...` on `du.Upload` (requires `show_selected_files=True`). Uppy scales thumbnails proportionally from a single dimension: passing `height` alone clears the default `width=280`, while setting both `width` and `height` raises `ValidationError`.

| Field                | Type                                              | Default        | Description                                                             |
|----------------------|---------------------------------------------------|----------------|-------------------------------------------------------------------------|
| `width`              | `int \| None`                                     | `280`          | Target thumbnail width in pixels (`> 0`, or `None` to scale by height). |
| `height`             | `int \| None`                                     | `None`         | Target thumbnail height in pixels (`> 0`).                              |
| `type`               | `Literal["image/jpeg", "image/png", "image/webp"]`| `"image/jpeg"` | Output MIME type for generated thumbnails.                              |
| `wait_before_upload` | `bool`                                            | `False`        | Wait for all thumbnails to finish generating before starting upload.    |

#### `du.StatusBarConfig`

Pass to `status_bar=...` on `du.Upload`. To disable the status bar completely, pass `status_bar=False`.

| Field                        | Type   | Default | Description                                                                                            |
|------------------------------|--------|---------|--------------------------------------------------------------------------------------------------------|
| `hide_upload_button`         | `bool` | `False` | Hide the status bar upload button (pair with `uploadTrigger` when `auto_proceed=False`).               |
| `hide_progress_details`      | `bool` | `False` | Hide detailed byte counts and ETA in the status bar.                                                   |
| `hide_progress_after_finish` | `bool` | `False` | Hide the status bar progress indicator once the upload finishes.                                       |
| `disable_done_button`        | `bool` | `False` | Hide the Done button after upload completes.                                                           |

#### `du.DashboardConfig`

| Field                              | Type                                    | Default   | Description                                                                                                                  |
|------------------------------------|-----------------------------------------|-----------|------------------------------------------------------------------------------------------------------------------------------|
| `selection_type`                   | `Literal["files", "folders", "both"]`   | `"files"` | Selection mode when browsing local files via the system file picker.                                                         |
| `native_camera`                    | `Literal["photo", "video", "both"] \| None` | `None` | Show mobile native camera button(s) for photos, video, or both.                                                              |
| `show_selected_files`              | `bool`                                  | `True`    | Render the selected file list with previews and file metadata.                                                               |
| `single_file_full_screen`          | `bool`                                  | `False`   | Center and enlarge the preview when a single file is selected (requires `show_selected_files=True`).                         |
| `show_remove_button_after_complete`| `bool`                                  | `False`   | Keep a remove button on each file card after upload completes (requires `show_selected_files=True` and `auto_clear_on_complete=False`). |
| `hide_retry_button`                | `bool`                                  | `False`   | Hide retry buttons in the status bar and on individual file cards (pair with `retryTrigger`).                                |
| `hide_cancel_button`               | `bool`                                  | `False`   | Hide cancel buttons in the status bar and on individual file cards (pair with `cancelTrigger`).                              |
| `note`                             | `str \| None`                           | `None`    | Helper text displayed inside the Dashboard UI.                                                                               |
| `disable_informer`                 | `bool`                                  | `False`   | Turn off the built-in notification bar that shows upload and restriction errors.                                             |
| `hide_drag_over_hint`              | `bool`                                  | `False`   | **EXPERIMENTAL**: Hide the dashed border and upward arrow shown while files are dragged over the uploader.                   |

#### `du.SizeConfig`

| Field    | Type         | Default  | Description                                                                       |
|----------|--------------|----------|-----------------------------------------------------------------------------------|
| `width`  | `int \| str` | `"100%"` | Container width in pixels (`500`) or CSS length (`"100%"`, `"50vw"`, `"20rem"`).  |
| `height` | `int \| str` | `"100%"` | Container height in pixels (`300`) or CSS length (`"100%"`, `"75px"`, `"50vh"`).  |

### About `locale` (`du.LocaleStringConfig`)

`locale` overrides a subset of Uppy Dashboard drop/paste and browse labels from Python. Keys you omit keep Uppy's built-in English defaults.

| Field                | Uppy default                                          |
|----------------------|-------------------------------------------------------|
| `drop_paste_files`   | `Drop files here or %{browseFiles}`                   |
| `drop_paste_folders` | `Drop files here or %{browseFolders}`                 |
| `drop_paste_both`    | `Drop files here, %{browseFiles} or %{browseFolders}` |
| `browse_files`       | `browse files`                                        |
| `browse_folders`     | `browse folders`                                      |
| `drop_hint`          | `Drop your files here`                                |

#### Placeholders

Some default strings embed placeholders that Uppy replaces at render time:

- `%{browseFiles}`: replaced with the text of `browse_files` (rendered as a clickable browse link).
- `%{browseFolders}`: replaced with the text of `browse_folders`.

You may include these placeholders in your custom strings, or supply plain text instead:

```python
# With placeholders (Uppy default style)
du.UploadLite(
    locale={
        "drop_paste_files": "Drop files here or %{browseFiles}",
        "browse_files": "browse files",
    }
)

# Without placeholders (plain text)
du.UploadLite(
    locale={
        "drop_paste_files": "Drop your files here",
    }
)
```

If you use placeholders, override the matching `browse_files` or `browse_folders` key when you want to customize the link text; otherwise Uppy keeps its default labels. Setting `drop_hint` while `hide_drag_over_hint=True` raises `ValidationError`.

#### Which keys are shown?

The visible drop/paste tagline depends on `selection_type`:

| `selection_type`    | Keys used in the UI                                   |
|---------------------|-------------------------------------------------------|
| `"files"` (default) | `drop_paste_files`, `browse_files`                    |
| `"folders"`         | `drop_paste_folders`, `browse_folders`                |
| `"both"`            | `drop_paste_both`, `browse_files`, `browse_folders`   |

You only need to override the keys that match your selection mode. Supplying unused keys is harmless because Uppy only displays the active tagline.

### Updating options from callbacks

A callback can change these props on a live uploader, for example `Output("uploader", "disabled")`. Values written from a callback skip the Python validation, and the three size props are in bytes instead of megabytes. Other options are set when the layout is built.

| Prop                                                                   | Python option                                     |
|------------------------------------------------------------------------|---------------------------------------------------|
| `disabled`                                                             | `disabled`                                        |
| `note`                                                                 | `dashboard.note`                                  |
| `uploadId`                                                             | `upload_id`                                       |
| `autoProceed`                                                          | `auto_proceed`                                    |
| `maxFileSize`, `minFileSize`, `maxTotalFileSize` (bytes)               | `restrictions.*_file_size` (MB)                   |
| `maxNumberOfFiles`, `minNumberOfFiles`, `allowedFileTypes`             | the same fields in `restrictions`                 |
| `headers`, `withCredentials`, `timeout`                                | the same fields in `request`                      |

### Migrating from 0.4

Versions before 0.5 were published as `dash-uploader-uppy5`. Replace the package and update imports to `import dash_uploader_uppy as du` (default component `id` is now `"uppy-uploader"` and `settings.upload_api` is `"/api/uppy-uploader"`):

```bash
pip uninstall dash-uploader-uppy5
pip install dash-uploader-uppy
```

`du.Upload()` now groups the flat 0.4 options into config blocks. `id`, `upload_id`, `auto_proceed`, `auto_clear_on_complete`, `allow_multiple_upload_batches`, `disabled`, `theme` and `size` keep their names. Any other 0.4 option name raises `TypeError: Upload() got unexpected keyword argument(s)`. For simple setups, `du.UploadLite()` still takes `max_file_size`, `max_number_of_files`, `allowed_file_types`, `selection_type` and `note` directly.

| 0.4 option                                                                                                                       | 0.5 equivalent                                       |
|----------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------------|
| `max_file_size`, `min_file_size`, `max_total_file_size`, `max_number_of_files`, `min_number_of_files`, `allowed_file_types`       | Same names inside `restrictions={...}`               |
| `disable_status_bar=True`                                                                                                        | `status_bar=False`                                   |
| `hide_upload_button`, `hide_progress_details`, `disable_done_button`                                                             | Same names inside `status_bar={...}`                 |
| `disable_thumbnail_generator=False`                                                                                              | `thumbnail=True`                                     |
| `wait_for_thumbnails_before_upload`                                                                                              | `thumbnail={"wait_before_upload": ...}`              |
| `file_manager_selection_type`                                                                                                    | `dashboard={"selection_type": ...}`                  |
| `show_selected_files`, `single_file_full_screen`, `hide_retry_button`, `hide_cancel_button`, `note`, `hide_drag_over_hint`       | Same names inside `dashboard={...}`                  |
| `locale_string={"dropPasteFiles": ...}`                                                                                          | `locale={"drop_paste_files": ...}` (`snake_case` keys only) |

## Callback Variables

Read-only properties updated by the component when upload state changes. Use them as `Input` in Dash callbacks.

### `isUploading`

Indicates whether an upload is currently in progress. It reverts to False upon completion, regardless of success or failure.

**Type:** `bool`

### `uploadedFiles`

A list of dictionaries representing successfully uploaded files in the current batch.

**Type:** `list[dict[str, str | int | float | None | dict[str, str | int]]]`

**Structure:**
```json
[
  {
    "name": "example.csv",
    "size": 1048576,
    "type": "text/csv",
    "last_modified": 1764921600.123,
    "relative_path": null,
    "upload_id": "files",
    "response": {
      "status": 200,
      "filename": "example.csv"
    }
  }
]
```

- **name:** Original filename on user's disk.
- **size:** File size in bytes.
- **type:** MIME type.
- **last_modified:** Client file's last-modified Unix timestamp in seconds (`File.lastModified / 1000`), or `None` if unavailable.
- **relative_path:** Normalized client relative path when uploading a folder (for example `"my_folder/sub/example.csv"`), or `None` for standalone files.
- **upload_id:** Sanitized subfolder name used on the server, or `""` when `use_upload_id=False` in `du.configurator()`.
- **response.filename:** Sanitized filename saved on the server, or sanitized POSIX relative path (such as `"my_folder/sub/example.csv"`) when `preserve_relative_path=True` and a folder is uploaded.

### `failedFiles`

A list of dictionaries representing files that failed to upload.

**Type:** `list[dict[str, str]]`

**Structure:**

```json
[
  {
    "name": "example.exe",
    "error": "File type not allowed"
  }
]
```

- **name:** Original filename on user's disk.
- **error:** Error message from the component or upload server.

### `rejectedFiles`

A list of dictionaries representing files or selection batches rejected by client-side restrictions (`max_file_size`, `min_file_size`, `max_total_file_size`, `max_number_of_files`, `min_number_of_files`, `allowed_file_types`, or duplicate selection) before upload starts.

**Type:** `list[dict[str, str | int | None]]`

**Structure:**

```json
[
  {
    "name": "Win11.iso",
    "size": 8589934592,
    "type": "application/x-iso9660-image",
    "error": "Win11.iso exceeds maximum allowed size of 1 GB"
  }
]
```

- **name:** Original filename on user's disk, or `None` for batch-level restrictions (such as `max_number_of_files` or `max_total_file_size`).
- **size:** File size in bytes, or `None` if unavailable or batch-level.
- **type:** MIME type, or `None` if unavailable or batch-level.
- **error:** Restriction message generated by Uppy.

## Trigger Properties

Use these properties to drive uploader actions from your own buttons or other Dash callbacks.

| Role              | Dash direction                   | Properties                                                       |
|-------------------|----------------------------------|------------------------------------------------------------------|
| Send a command    | `Output("uploader", "*Trigger")` | `clearTrigger`, `uploadTrigger`, `cancelTrigger`, `retryTrigger` |
| Receive a receipt | `Input("uploader", "*Status")`   | `clearStatus`, `uploadStatus`, `cancelStatus`, `retryStatus`     |

Increment or change the trigger value on each request (a button's `n_clicks` works well). The value `0` does not
trigger an action. Add `prevent_initial_call=True` on trigger callbacks so the initial `n_clicks=None` does not fire on
page load.

Component setup when pairing `du.Upload()` options with a trigger:

```python
# Manual upload button (uploadTrigger)
du.Upload(id="uploader", auto_proceed=False, status_bar={"hide_upload_button": True})

# Custom cancel button (cancelTrigger)
du.Upload(id="uploader", dashboard={"hide_cancel_button": True})

# Custom retry button (retryTrigger); requires auto_clear_on_complete=False
du.Upload(
    id="uploader",
    auto_clear_on_complete=False,
    dashboard={"hide_retry_button": True},
)
```

`clearTrigger` works with default `du.Upload()` settings; no extra options required.

**Status error conditions** — when `status` is `"error"`, check `errorMessage`:

| Status prop                   | Cause                                                              |
|-------------------------------|--------------------------------------------------------------------|
| `uploadStatus`                | `auto_proceed=True` on the uploader, or no files queued for upload |
| `retryStatus`                 | `auto_clear_on_complete=True` on the uploader                      |
| `clearStatus`, `cancelStatus` | Unexpected failure only (no validation rules)                      |

**Status receipt structure** (all `*Status` properties share this shape):

```json
{
  "status": "success",
  "errorMessage": null,
  "attempt": 1
}
```

- **status:** `"success"` or `"error"`.
- **errorMessage:** Error details when `status` is `"error"`, otherwise `null`.
- **attempt:** The trigger value that produced this receipt. Echoes your `*Trigger` value so Dash fires the status
  callback even when `status` is unchanged.

A `*Status` receipt confirms whether the command was accepted, not the final upload or retry outcome. For per-file
results, use `uploadedFiles` / `failedFiles`. For in-progress state, use `isUploading`.

If several callbacks write to the same `Output` (e.g. multiple `*Status` handlers updating one `html.Div`), add
`allow_duplicate=True` on that `Output`, as in the examples below.

### `clearTrigger`

Write to this property from a Dash callback to clear all files in the uploader. Increment or change the value on each
clear request (for example, use a button's `n_clicks`).

**Type:** `int`

**Usage:**

```python
@app.callback(
    Output("uploader", "clearTrigger"),
    Input("clear-btn", "n_clicks"),
  prevent_initial_call=True,
)
def clear_uploader(n_clicks):
    return n_clicks
```

### `clearStatus`

Receipt returned after `clearTrigger` is processed. Use as `Input` to react when a clear command is handled.
`status: "success"` means the uploader was cleared.

**Type:** `dict[str, str | int | None]`

**Structure:** See [Status receipt structure](#trigger-properties) above.

**Usage:**

```python
@app.callback(
  Output("output-zone", "children", allow_duplicate=True),
  Input("uploader", "clearStatus"),
  prevent_initial_call=True,
)
def on_clear_status(clear_status: dict | None):
  return clear_status["errorMessage"] if clear_status and clear_status["status"] == "error" else no_update
```

### `uploadTrigger`

Write to this property from a Dash callback to manually start an upload. Only works when `auto_proceed=False` (see
[Component setup](#trigger-properties) above). Increment or change the value on each trigger request.

**Type:** `int`

**Usage:**

```python
@app.callback(
    Output("uploader", "uploadTrigger"),
    Input("upload-btn", "n_clicks"),
  prevent_initial_call=True,
)
def trigger_manual_upload(n_clicks):
    return n_clicks
```

### `uploadStatus`

Receipt returned after `uploadTrigger` is processed. Use as `Input` to react to whether the upload command was accepted
(e.g. `auto_proceed=True` or no files queued returns `error`). A `success` receipt means the upload was started, not
that it finished.

Per-file upload outcomes are reported via `uploadedFiles` / `failedFiles` when the upload batch completes. Use
`isUploading` to track progress.

**Type:** `dict[str, str | int | None]`

**Structure:** See [Status receipt structure](#trigger-properties) above.

**Usage:**

```python
@app.callback(
  Output("output-zone", "children", allow_duplicate=True),
  Input("uploader", "uploadStatus"),
  prevent_initial_call=True,
)
def on_upload_status(upload_status: dict | None):
  return upload_status["errorMessage"] if upload_status and upload_status["status"] == "error" else no_update
```

### `cancelTrigger`

Write to this property from a Dash callback to cancel all uploads. Typically paired with `dashboard={"hide_cancel_button": True}` when
using a custom cancel button (see [Component setup](#trigger-properties) above). Increment or change the value on each
cancel request.

**Type:** `int`

**Usage:**

```python
@app.callback(
  Output("uploader", "cancelTrigger"),
  Input("cancel-btn", "n_clicks"),
  prevent_initial_call=True,
)
def trigger_cancel(n_clicks):
  return n_clicks
```

### `cancelStatus`

Receipt returned after `cancelTrigger` is processed. Use as `Input` to react when a cancel command is handled.

**Type:** `dict[str, str | int | None]`

**Structure:** See [Status receipt structure](#trigger-properties) above.

**Usage:**

```python
@app.callback(
  Output("output-zone", "children", allow_duplicate=True),
  Input("uploader", "cancelStatus"),
  prevent_initial_call=True,
)
def on_cancel_status(cancel_status: dict | None):
  return cancel_status["errorMessage"] if cancel_status and cancel_status["status"] == "error" else no_update
```

### `retryTrigger`

Write to this property from a Dash callback to retry all failed uploads. Typically paired with `dashboard={"hide_retry_button": True}` when
using a custom retry button (see [Component setup](#trigger-properties) above). Only retries files that failed in the
previous batch. Cannot be used when `auto_clear_on_complete=True` (returns error via `retryStatus`; see
[Status error conditions](#trigger-properties) above).

**Type:** `int`

**Usage:**

```python
@app.callback(
  Output("uploader", "retryTrigger"),
  Input("retry-btn", "n_clicks"),
  prevent_initial_call=True,
)
def trigger_retry(n_clicks):
  return n_clicks
```

### `retryStatus`

Receipt returned after `retryTrigger` is processed. Use as `Input` to react to whether the retry command was accepted
(e.g. `auto_clear_on_complete=True` returns `error`). A `success` receipt means the retry was started, not that it
finished.

Per-file retry outcomes are reported via `uploadedFiles` / `failedFiles` when the upload batch completes. Use
`isUploading` to track progress.

**Type:** `dict[str, str | int | None]`

**Structure:** See [Status receipt structure](#trigger-properties) above.

**Usage:**

```python
@app.callback(
  Output("output-zone", "children", allow_duplicate=True),
  Input("uploader", "retryStatus"),
  prevent_initial_call=True,
)
def on_retry_status(retry_status: dict | None):
  return retry_status["errorMessage"] if retry_status and retry_status["status"] == "error" else no_update
```

## Changelog

See [CHANGELOG.md](https://github.com/Ozx-68102/dash-uploader-uppy/blob/main/CHANGELOG.md) for the full changelog.

## Credits & Inspiration

This project is a spiritual successor to the excellent [dash-uploader](https://github.com/fohrloop/dash-uploader) (now archived).
We adopted some parts of its proven Python wrapper patterns and configuration logic but replaced the underlying 
`flow.js` / `Resumable.js` with the more modern and active [Uppy](https://uppy.io/).  
  
Special thanks to the original authors for all their groundwork on Dash integration.

## License
MIT License © 2025 Ozx-68102