import json
import sys as _sys
from pathlib import Path as _Path

import dash as _dash

from dash_uploader_uppy5.configurator import configurator
from dash_uploader_uppy5.models import (
    DashboardConfig,
    DashboardDict,
    LocaleStringConfig,
    LocaleStringDict,
    RequestConfig,
    RequestDict,
    RestrictionsConfig,
    RestrictionsDict,
    SizeConfig,
    SizeDict,
    StatusBarConfig,
    StatusBarDict,
    ThumbnailConfig,
    ThumbnailDict,
    UploadConfig,
)
from dash_uploader_uppy5.upload import Upload, UploadLite
from dash_uploader_uppy5.uploadhandler import UploadHandler

# noinspection PyUnresolvedReferences
from .build._imports_ import *  # noqa: F403
from .build._imports_ import __all__ as build_all

# Defines all exposed APIs of this package.
__all__ = [
    "DashboardConfig",
    "DashboardDict",
    "LocaleStringConfig",
    "LocaleStringDict",
    "RequestConfig",
    "RequestDict",
    "RestrictionsConfig",
    "RestrictionsDict",
    "SizeConfig",
    "SizeDict",
    "StatusBarConfig",
    "StatusBarDict",
    "ThumbnailConfig",
    "ThumbnailDict",
    "Upload",
    "UploadConfig",
    "UploadHandler",
    "UploadLite",
    "configurator",
]

if not hasattr(_dash, "development"):
    print(
        "Dash was not successfully imported. "
        "Make sure you don't have a file "
        'named \n"dash.py" in your current directory.',
        file=_sys.stderr,
    )
    _sys.exit(1)

_filepath = _Path(__file__).resolve().parent / "build" / "package-info.json"
package = json.loads(_filepath.read_text())

package_name = package["name"].replace(" ", "_").replace("-", "_")
__version__ = package["version"]

_this_module = _sys.modules[__name__]
_js_dist = [
    {"relative_package_path": "build/dash_uploader_uppy5.js", "namespace": package_name},
    {
        "relative_package_path": "build/dash_uploader_uppy5.js.map",
        "namespace": package_name,
        "dynamic": True,
    },
    {"dev_package_path": "build/proptypes.js", "dev_only": True, "namespace": package_name},
]

_css_dist = []

for _component in build_all:
    setattr(locals()[_component], "_js_dist", _js_dist)
    setattr(locals()[_component], "_css_dist", _css_dist)
