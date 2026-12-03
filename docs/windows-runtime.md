# Windows runtime

ShallowImagine uses the dynamically loaded Qt 6.10.2 Widgets runtime, PySide6
Essentials 6.10.2, and Shiboken6 6.10.2 under LGPLv3. The app's own code remains
under the accompanying MIT license.

- [LGPLv3 text](https://www.gnu.org/licenses/lgpl-3.0.html)
- [Qt 6.10.2 source](https://download.qt.io/archive/qt/6.10/6.10.2/submodules/)
- [PySide6 and Shiboken6 v6.10.2 source](https://github.com/qtproject/pyside-pyside-setup/tree/v6.10.2)

The build uses the unmodified PyPI wheels. Their libraries are separate files
under `runtime/PySide6` and `runtime/shiboken6`. A compatible build of those
libraries can replace the installed files there. Keep the runtime folder next to
`ShallowImagine.exe`.
