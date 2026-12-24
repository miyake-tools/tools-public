"""SilentShutter の ADB 操作部分（GUI から切り離して単体で試せるようにしたもの）。

Galaxy（日本版）は、システム設定 csc_pref_camera_forced_shuttersound_key が 1 のとき
標準カメラのシャッター音を強制的に鳴らす。0 にすると、マナーモード／音量 0 で鳴らなくなる。
"""
from __future__ import annotations

import os
import shutil
import subprocess
import urllib.request
import zipfile
from dataclasses import dataclass

SHUTTER_KEY = "csc_pref_camera_forced_shuttersound_key"
CAMERA_PACKAGE = "com.sec.android.app.camera"
PLATFORM_TOOLS_URL = (
    "https://dl.google.com/android/repository/platform-tools-latest-windows.zip"
)
PLATFORM_TOOLS_DIR = "platform-tools"
ADB_TIMEOUT_SEC = 15
DOWNLOAD_TIMEOUT_SEC = 60
DOWNLOAD_CHUNK = 64 * 1024
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# settings get の結果 → 画面に出す言葉
STATE_FORCED = "forced"      # 1：強制で鳴る
STATE_SILENT = "silent"      # 0：強制しない（消音できる）
STATE_UNSET = "unset"        # null：項目なし（機種の既定どおり）
STATE_UNKNOWN = "unknown"    # 読めなかった


@dataclass(frozen=True)
class AdbResult:
    code: int
    out: str
    err: str

    @property
    def ok(self) -> bool:
        return self.code == 0

    @property
    def message(self) -> str:
        return (self.err or self.out).strip()


@dataclass(frozen=True)
class Device:
    serial: str
    state: str          # device / unauthorized / offline など
    model: str = ""


def local_adb_path(base_dir: str) -> str:
    return os.path.join(base_dir, PLATFORM_TOOLS_DIR, "adb.exe")


def find_adb(base_dir: str) -> str | None:
    """ツールフォルダの platform-tools\\adb.exe を優先し、無ければ PATH から探す。"""
    local = local_adb_path(base_dir)
    if os.path.isfile(local):
        return local
    return shutil.which("adb")


def run_adb(adb: str, args: list[str], serial: str | None = None,
            timeout: int = ADB_TIMEOUT_SEC) -> AdbResult:
    cmd = [adb, *(["-s", serial] if serial else []), *args]
    try:
        cp = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                            errors="replace", timeout=timeout, creationflags=_NO_WINDOW)
    except subprocess.TimeoutExpired:
        return AdbResult(-1, "", f"ADB の応答がありません（{timeout}秒）")
    except OSError as e:
        return AdbResult(-1, "", f"ADB を起動できませんでした: {e}")
    return AdbResult(cp.returncode, cp.stdout or "", cp.stderr or "")


def parse_devices(text: str) -> list[Device]:
    """`adb devices -l` の出力を Device の一覧にする。"""
    devices = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("List of devices") or line.startswith("*"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        model = ""
        for p in parts[2:]:
            if p.startswith("model:"):
                model = p.split(":", 1)[1].replace("_", " ")
        devices.append(Device(serial=parts[0], state=parts[1], model=model))
    return devices


def list_devices(adb: str) -> tuple[list[Device], str]:
    r = run_adb(adb, ["devices", "-l"], timeout=ADB_TIMEOUT_SEC + 10)
    if not r.ok:
        return [], r.message or "adb devices に失敗しました"
    return parse_devices(r.out), ""


def get_prop(adb: str, serial: str, name: str) -> str:
    r = run_adb(adb, ["shell", "getprop", name], serial=serial)
    return r.out.strip() if r.ok else ""


def classify_value(raw: str) -> str:
    value = raw.strip()
    if value == "1":
        return STATE_FORCED
    if value == "0":
        return STATE_SILENT
    if value in ("", "null"):
        return STATE_UNSET
    return STATE_UNKNOWN


def read_shutter_state(adb: str, serial: str) -> tuple[str, str]:
    """(状態, 生の値) を返す。"""
    r = run_adb(adb, ["shell", "settings", "get", "system", SHUTTER_KEY], serial=serial)
    if not r.ok:
        return STATE_UNKNOWN, r.message
    raw = r.out.strip()
    return classify_value(raw), raw


def write_shutter_value(adb: str, serial: str, value: int) -> AdbResult:
    if value not in (0, 1):
        raise ValueError("value は 0 か 1")
    return run_adb(adb, ["shell", "settings", "put", "system", SHUTTER_KEY, str(value)],
                   serial=serial)


def restart_camera(adb: str, serial: str) -> AdbResult:
    """設定を読み直させるため、標準カメラを止める（次に開いたとき新しい設定で動く）。"""
    return run_adb(adb, ["shell", "am", "force-stop", CAMERA_PACKAGE], serial=serial)


def kill_server(adb: str) -> None:
    run_adb(adb, ["kill-server"], timeout=5)


def _safe_extract(zf: zipfile.ZipFile, dest: str) -> None:
    """zip の中に dest の外へ出る名前があれば止める（zip slip 対策）。"""
    root = os.path.realpath(dest)
    for name in zf.namelist():
        target = os.path.realpath(os.path.join(root, name))
        if target != root and not target.startswith(root + os.sep):
            raise RuntimeError(f"zip に不正なパスがあります: {name}")
    zf.extractall(root)


def download_platform_tools(base_dir: str, progress=None) -> str:
    """Google の platform-tools を base_dir に展開し、adb.exe のパスを返す。
    progress(受信バイト, 全体バイト) を途中で呼ぶ（全体が不明なら 0）。"""
    zip_path = os.path.join(base_dir, "platform-tools-download.zip")
    req = urllib.request.Request(PLATFORM_TOOLS_URL,
                                 headers={"User-Agent": "SilentShutter"})
    try:
        with urllib.request.urlopen(req, timeout=DOWNLOAD_TIMEOUT_SEC) as resp, \
                open(zip_path, "wb") as f:
            total = int(resp.headers.get("Content-Length") or 0)
            got = 0
            while True:
                chunk = resp.read(DOWNLOAD_CHUNK)
                if not chunk:
                    break
                f.write(chunk)
                got += len(chunk)
                if progress:
                    progress(got, total)
        with zipfile.ZipFile(zip_path) as zf:
            _safe_extract(zf, base_dir)
    finally:
        try:
            os.remove(zip_path)
        except OSError:
            pass
    adb = local_adb_path(base_dir)
    if not os.path.isfile(adb):
        raise RuntimeError("展開しましたが adb.exe が見つかりませんでした。")
    return adb
