#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT="$(dirname "$APP_DIR")"
EXPECTED_PYSIDE="6.12.1"
ABI="aarch64"
ANDROID_VENV="${JARVIS_ANDROID_VENV:-$HOME/.cache/jarvis/venvs/android-pyside6-$EXPECTED_PYSIDE}"
PY="${JARVIS_ANDROID_PYTHON:-$ANDROID_VENV/bin/python}"
HOST_PYTHON="${JARVIS_ANDROID_HOST_PYTHON:-python3}"

fail() { echo "ERROR: $*" >&2; exit 1; }

if [[ ! -x "$PY" ]]; then
  command -v "$HOST_PYTHON" >/dev/null 2>&1 || fail "Host Python not found: $HOST_PYTHON"
  mkdir -p "$(dirname "$ANDROID_VENV")"
  "$HOST_PYTHON" -m venv "$ANDROID_VENV"
  PY="$ANDROID_VENV/bin/python"
fi
PY_VERSION="$("$PY" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
PY_MAJOR="${PY_VERSION%%.*}"
PY_MINOR="${PY_VERSION#*.}"
[[ "$PY_MAJOR" -eq 3 && "$PY_MINOR" -ge 10 && "$PY_MINOR" -le 14 ]] || fail "Host Python 3.10–3.14 required; found $PY_VERSION."
PYSIDE_VERSION="$("$PY" -c 'import PySide6; print(PySide6.__version__)' 2>/dev/null || true)"
if [[ "$PYSIDE_VERSION" != "$EXPECTED_PYSIDE" ]]; then
  "$PY" -m pip install --upgrade pip setuptools wheel
  "$PY" -m pip install "PySide6==$EXPECTED_PYSIDE"
  PYSIDE_VERSION="$("$PY" -c 'import PySide6; print(PySide6.__version__)')"
fi
[[ "$PYSIDE_VERSION" == "$EXPECTED_PYSIDE" ]] || fail "Expected host PySide6 $EXPECTED_PYSIDE; found ${PYSIDE_VERSION:-not installed}."

# PySide6's Android deploy command checks these host-side packages before it
# starts provisioning/building. Install them into the exact venv that runs it.
ANDROID_REQUIREMENTS="$("$PY" -c 'from pathlib import Path; import PySide6; print(Path(PySide6.__file__).parent / "scripts" / "requirements-android.txt")')"
[[ -f "$ANDROID_REQUIREMENTS" ]] || fail "PySide6 Android requirements file not found: $ANDROID_REQUIREMENTS"
"$PY" -m pip install --disable-pip-version-check -r "$ANDROID_REQUIREMENTS"

DEPLOY="$(dirname "$PY")/pyside6-android-deploy"
[[ -x "$DEPLOY" ]] || fail "pyside6-android-deploy is missing from $ANDROID_VENV. Install PySide6==$EXPECTED_PYSIDE."

command -v java >/dev/null 2>&1 || fail "JDK 17+ is required."
JAVA_MAJOR="$(java -version 2>&1 | sed -n 's/.*version \"\([0-9][0-9]*\).*/\1/p' | head -1)"
[[ -n "$JAVA_MAJOR" && "$JAVA_MAJOR" -ge 17 ]] || fail "JDK 17+ is required; found Java ${JAVA_MAJOR:-unknown}."
for cmd in git curl sha256sum unzip; do command -v "$cmd" >/dev/null 2>&1 || fail "Missing command: $cmd"; done

[[ -f "$APP_DIR/main.py" && -f "$APP_DIR/android_backend.py" && -f "$APP_DIR/ui/qml/Android.qml" ]] || fail "Android app is incomplete. Required: main.py, android_backend.py, ui/qml/Android.qml."
[[ -f "$APP_DIR/pysidedeploy.spec" ]] || fail "Missing pysidedeploy.spec."

# Make sure Buildozer is already available for the wrapper below. The deploy tool
# also declares buildozer/Cython in pysidedeploy.spec; this is a safe preinstall.
if [[ ! -x "$(dirname "$PY")/buildozer" ]]; then
  "$PY" -m pip install --upgrade buildozer Cython
fi

# python-for-android currently invokes pip with --user even when Buildozer is
# running inside this venv. Preinstall its complete host requirement set here;
# the later --user check then finds every requirement already satisfied and
# does not attempt an invalid user-site install from an isolated venv.
"$PY" -m pip install --disable-pip-version-check \
  appdirs "colorama>=0.3.3" jinja2 "sh>=2,<3.0; sys_platform!=\"win32\"" \
  meson ninja build toml packaging setuptools "wheel~=0.43.0"

# Official Qt for Python Android wheels, pinned by SHA-256.
WHEEL_DIR="$HOME/.cache/jarvis/android-wheels/$EXPECTED_PYSIDE/$ABI"
mkdir -p "$WHEEL_DIR"
PYSIDE_WHEEL="$WHEEL_DIR/pyside6-6.12.1-6.12.1-cp310-abi3-android_aarch64.whl"
SHIBOKEN_WHEEL="$WHEEL_DIR/shiboken6-6.12.1-6.12.1-cp310-abi3-android_aarch64.whl"
BASE="https://download.qt.io/official_releases/QtForPython"
PYSIDE_SHA="c6bc0410f327d26508e5ed906ae73b5d0bd665824237a79e7e83eff9da20dae5"
SHIBOKEN_SHA="4ebb902c62b73b24785f250b307130061b33af685c461a9c087f170af1c29fce"

fetch_verify() {
  local url="$1" out="$2" expected="$3" actual
  if [[ ! -s "$out" ]] || [[ "$(sha256sum "$out" | awk '{print $1}')" != "$expected" ]]; then
    rm -f "$out" "$out.tmp"
    echo "Downloading $(basename "$out") ..."
    curl --fail --location --retry 3 --connect-timeout 20 --output "$out.tmp" "$url"
    mv "$out.tmp" "$out"
  fi
  actual="$(sha256sum "$out" | awk '{print $1}')"
  [[ "$actual" == "$expected" ]] || fail "SHA-256 mismatch for $(basename "$out")."
  echo "SHA-256 OK: $(basename "$out")"
}
fetch_verify "$BASE/pyside6/$(basename "$PYSIDE_WHEEL")" "$PYSIDE_WHEEL" "$PYSIDE_SHA"
fetch_verify "$BASE/shiboken6/$(basename "$SHIBOKEN_WHEEL")" "$SHIBOKEN_WHEEL" "$SHIBOKEN_SHA"

# Qt's official helper provisions the SDK and NDK r28c into ~/.pyside6-android-deploy.
# It is safe to rerun: previously downloaded packages are reused.
SETUP="$HOME/.cache/jarvis/pyside-setup-6.12"
SETUP_VENV="$SETUP/.venv"
if [[ ! -d "$SETUP/.git" ]]; then
  mkdir -p "$(dirname "$SETUP")"
  git clone --depth 1 --branch 6.12 https://code.qt.io/pyside/pyside-setup.git "$SETUP"
fi
[[ -x "$SETUP_VENV/bin/python" ]] || "$PY" -m venv "$SETUP_VENV"
"$SETUP_VENV/bin/python" -m pip install --disable-pip-version-check --upgrade pip
"$SETUP_VENV/bin/python" -m pip install --disable-pip-version-check \
  -r "$SETUP/requirements.txt" \
  -r "$SETUP/tools/cross_compile_android/requirements.txt"
echo "Provisioning Android SDK and NDK through the Qt helper ..."
(cd "$SETUP" && "$SETUP_VENV/bin/python" tools/cross_compile_android/main.py \
  --download-only --skip-update --auto-accept-license)

# Intercept the deploy tool's Buildozer invocation so the Android application
# metadata is deterministic (package id, portrait, INTERNET permission, API levels).
WRAPPER_DIR="$HOME/.cache/jarvis/android-build-tools"
mkdir -p "$WRAPPER_DIR"
cat > "$WRAPPER_DIR/buildozer" <<'WRAPPER'
#!/usr/bin/env bash
set -euo pipefail
SPEC="$PWD/buildozer.spec"
REAL_BUILDOZER="${JARVIS_REAL_BUILDOZER:-}"
if [[ -z "$REAL_BUILDOZER" || ! -x "$REAL_BUILDOZER" ]]; then
  echo "Real Buildozer executable not found: $REAL_BUILDOZER" >&2
  exit 127
fi
if [[ -f "$SPEC" ]]; then
  python3 - "$SPEC" <<'PATCH'
from configparser import ConfigParser
from pathlib import Path
import sys
p = Path(sys.argv[1])
config = ConfigParser(interpolation=None)
config.read(p, encoding="utf-8")
if not config.has_section("app"):
    config.add_section("app")
app = config["app"]
app["title"] = "Jarvis"
app["package.name"] = "jarvis"
app["package.domain"] = "org.jarvis"
app["orientation"] = "portrait"
app["android.api"] = "35"
app["android.minapi"] = "28"
perms = [x.strip() for x in app.get("android.permissions", "").split(",") if x.strip()]
if "INTERNET" not in perms:
    perms.append("INTERNET")
app["android.permissions"] = ",".join(perms)
exts = [x.strip() for x in app.get("source.include_exts", "py,png,jpg,kv,atlas").split(",") if x.strip()]
for ext in ("qml", "js", "json", "svg", "webp", "ttf", "otf", "txt"):
    if ext not in exts:
        exts.append(ext)
app["source.include_exts"] = ",".join(exts)
with p.open("w", encoding="utf-8") as f:
    config.write(f)
print("Prepared Jarvis Buildozer metadata: org.jarvis.jarvis, portrait, INTERNET")
PATCH
fi
exec "$REAL_BUILDOZER" "$@"
WRAPPER
chmod +x "$WRAPPER_DIR/buildozer"
export JARVIS_REAL_BUILDOZER="$(dirname "$PY")/buildozer"
export PATH="$WRAPPER_DIR:$(dirname "$PY"):$PATH"

if grep -Eiq '(^|[[:space:]])(from[[:space:]]+brain[[:space:]]+import|import[[:space:]]+(sounddevice|faster_whisper|piper))' "$APP_DIR/main.py" "$APP_DIR/android_backend.py"; then
  fail "Desktop-only audio/Brain dependency found in the Android entry point or backend."
fi

cd "$APP_DIR"
"$PY" -m py_compile main.py android_backend.py
"$DEPLOY" --config-file "$APP_DIR/pysidedeploy.spec" \
  --name Jarvis \
  --wheel-pyside="$PYSIDE_WHEEL" \
  --wheel-shiboken="$SHIBOKEN_WHEEL" \
  --extra-modules=QuickControls2,QuickLayouts,Network \
  --force \
  --keep-deployment-files \
  --verbose

APK="$(find "$APP_DIR" -type f -name '*.apk' -printf '%T@ %p\n' 2>/dev/null | sort -nr | head -1 | cut -d' ' -f2-)"
if [[ -z "$APK" ]]; then
  APK="$(find "$PROJECT" -maxdepth 6 -type f -name '*.apk' -printf '%T@ %p\n' 2>/dev/null | sort -nr | head -1 | cut -d' ' -f2-)"
fi
[[ -n "$APK" && -f "$APK" ]] || fail "pyside6-android-deploy completed without an APK. See the deployment log above."

OUT_DIR="$PROJECT/dist/android"
mkdir -p "$OUT_DIR"
OUT="$OUT_DIR/Jarvis-Android-arm64-debug.apk"
cp -f "$APK" "$OUT"
unzip -t "$OUT" >/dev/null || fail "APK ZIP integrity check failed."
echo
echo "[OK] APK ready: $OUT"
sha256sum "$OUT"
if command -v adb >/dev/null 2>&1; then
  echo "Install on a connected device with: adb install -r '$OUT'"
fi
