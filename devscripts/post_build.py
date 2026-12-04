import shutil
from pathlib import Path

project_root = Path(__file__).resolve().parents[1]
package_root = project_root / "dash_uploader_uppy5"
build_dir = package_root / "build"

build_dir.mkdir(exist_ok=True)
(build_dir / "__init__.py").touch(exist_ok=True)

# Files emitted into package_root by dash-generate-components and relocated into build_dir.
# Webpack already writes dash_uploader_uppy5.js(.map/.LICENSE.txt) straight to build_dir.
generated_files = [
    "_imports_.py",
    "DashUploaderUppy5.py",
    "metadata.json",
    "package-info.json",
    "proptypes.js",
]

print(f"Moving generated files to {build_dir}...")

for file in generated_files:
    src = package_root / file
    dst = build_dir / file

    if src.exists():
        if dst.exists():
            dst.unlink()
        shutil.move(src, dst)
        print(f"  Moved {file}")
    else:
        print(f"  Warning: Expected file {file} not found in {package_root}.")
