{ lib, python3Packages, qt6, pipewire, makeWrapper }:

python3Packages.buildPythonApplication {
  pname = "beamhold";
  version = "0.1.5";
  pyproject = true;
  src = lib.cleanSource ./.;
  build-system = [ python3Packages.setuptools ];
  dependencies = with python3Packages; [ pyside6 dbus-next python-xlib ];
  nativeBuildInputs = [ qt6.wrapQtAppsHook makeWrapper ];
  buildInputs = [ qt6.qtmultimedia qt6.qtwayland pipewire ];
  dontWrapQtApps = true;
  preFixup = ''
    makeWrapperArgs+=( "''${qtWrapperArgs[@]}" )
    makeWrapperArgs+=( --prefix LD_LIBRARY_PATH : "${lib.makeLibraryPath [ pipewire ]}" )
    makeWrapperArgs+=( --set QT_MEDIA_BACKEND ffmpeg )
  '';
  postInstall = ''
    install -Dm644 packaging/io.beamhold.BeamHold.desktop $out/share/applications/io.beamhold.BeamHold.desktop
    install -Dm644 packaging/io.beamhold.BeamHold.svg $out/share/icons/hicolor/scalable/apps/io.beamhold.BeamHold.svg
  '';
  nativeCheckInputs = [ python3Packages.pytestCheckHook ];
  preCheck = ''
    export QT_QPA_PLATFORM=offscreen
    export QT_PLUGIN_PATH=${qt6.qtbase}/${qt6.qtbase.qtPluginPrefix}:${qt6.qtmultimedia}/${qt6.qtbase.qtPluginPrefix}
    export QT_MEDIA_BACKEND=ffmpeg
    export HOME=$TMPDIR
  '';
  pythonImportsCheck = [ "beamhold" ];
  meta = {
    description = "Local projector mirroring with a freeze hotkey";
    license = lib.licenses.mit;
    platforms = lib.platforms.linux;
    mainProgram = "beamhold";
  };
}
