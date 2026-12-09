# ruff: noqa: T201
import json
import msvcrt
import os
import shutil
import subprocess
import sys
import traceback
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path, PurePosixPath

import psutil


class UpdateManifestError(ValueError):
    """更新清单包含不能安全应用的内容。"""


class Updater:
    """应用程序更新器，负责检查、下载、解压和安装最新版本的应用程序。"""

    TOTAL_STEPS = 6

    def __init__(self, file_name):
        if not file_name or Path(file_name).name != file_name or Path(file_name).stem in (".", ".."):
            raise ValueError("请指定 update_temp 内的更新包文件名")
        self.updater_name = "AALC Updater.exe"

        self.temp_path = os.path.abspath("./update_temp")
        os.makedirs(self.temp_path, exist_ok=True)

        self.file_name = file_name

        self.cover_folder_path = os.path.abspath("./")

        self.exe_path = os.path.abspath("./assets/binary/7za.exe")
        self.delete_folder_path = os.path.abspath("./assets/images")
        self.changes_file_path = os.path.abspath("./update_temp/changes.json")

        self.download_file_path = os.path.join(self.temp_path, self.file_name)
        self.extract_folder_path = os.path.join(self.temp_path, Path(self.file_name).stem)
        if not Path(self.download_file_path).is_file():
            raise FileNotFoundError(f"更新包不存在: {self.file_name}")

        self._incremental_update_plan = None

    def extract_file(self):
        """解压下载的文件。"""
        print("开始解压...")
        self._reset_extraction_workspace()
        if os.path.exists(self.exe_path):
            subprocess.run(
                [self.exe_path, "x", self.download_file_path, f"-o{self.temp_path}", "-aoa", "-y", "-sccUTF-8"],
                check=True,
                stdin=subprocess.DEVNULL,
                stdout=sys.stdout,
                stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        else:
            shutil.unpack_archive(self.download_file_path, self.temp_path)
        print("解压完成")

    def _reset_extraction_workspace(self):
        """清理本次解压目标，避免复用上一次更新残留的载荷或清单。"""
        if os.path.isdir(self.extract_folder_path):
            shutil.rmtree(self.extract_folder_path)
        if os.path.exists(self.changes_file_path):
            os.remove(self.changes_file_path)

    def cover_folder(self):
        """覆盖安装最新版本的文件。"""
        if os.path.exists(self.changes_file_path):
            self._apply_incremental_update()
        else:
            try:
                shutil.rmtree(self.delete_folder_path)
            except FileNotFoundError:
                print("待删除目录不存在，跳过")
            print("开始覆盖安装...")
            shutil.copytree(self.extract_folder_path, self.cover_folder_path, dirs_exist_ok=True)
            print("覆盖安装完成")

    def _apply_incremental_update(self):
        """根据 changes.json 执行增量更新。"""
        changes = self._incremental_update_plan or self._load_incremental_update_plan()

        print("检测到增量更新清单，执行增量更新...")

        for dir_path, full_path in changes["deleted_dir"]:
            try:
                shutil.rmtree(full_path)
                print(f"删除目录: {dir_path}")
            except FileNotFoundError:
                print(f"删除目录不存在: {dir_path}")

        for file_path, full_path in changes["deleted"]:
            try:
                os.remove(full_path)
                print(f"删除文件: {file_path}")
            except FileNotFoundError:
                print(f"删除文件不存在: {file_path}")

        for dir_path, full_path in changes["added_dir"]:
            os.makedirs(full_path, exist_ok=True)
            print(f"创建目录: {dir_path}")

        for file_path, src, dst in changes["added"] + changes["modified"]:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            print(f"更新文件: {file_path}")

        print("增量更新完成")

    def _normalize_manifest_path(self, relative_path):
        """兼容带归档根目录前缀与普通相对路径的增量清单。"""
        if not isinstance(relative_path, str) or not relative_path or "\0" in relative_path:
            raise UpdateManifestError("更新清单包含空路径或非字符串路径")

        portable_path = relative_path.replace("\\", "/")
        if portable_path.startswith("/") or (len(portable_path) >= 2 and portable_path[1] == ":"):
            raise UpdateManifestError(f"更新清单包含绝对路径: {relative_path}")

        raw_parts = PurePosixPath(portable_path).parts
        if any(part == ".." or ":" in part for part in raw_parts):
            raise UpdateManifestError(f"更新清单包含非法相对路径: {relative_path}")

        parts = [part for part in raw_parts if part not in ("", ".")]
        if not parts:
            raise UpdateManifestError("更新清单包含空路径")

        archive_root_name = os.path.basename(os.path.normpath(self.extract_folder_path))
        if os.path.normcase(parts[0]) == os.path.normcase(archive_root_name):
            parts = parts[1:]

        if not parts:
            raise UpdateManifestError("更新清单不能指向归档根目录")

        return os.path.join(*parts)

    @staticmethod
    def _resolve_path_within_root(root_path, relative_path):
        """解析路径并拒绝经父目录或链接离开可信根目录的情况。"""
        try:
            root = Path(root_path).resolve()
            candidate = (root / relative_path).resolve()
        except OSError as exc:
            raise UpdateManifestError(f"无法解析更新清单路径: {relative_path}") from exc
        try:
            candidate.relative_to(root)
        except ValueError as exc:
            raise UpdateManifestError(f"更新清单路径逃离可信根目录: {relative_path}") from exc
        return os.fspath(candidate)

    def _load_incremental_update_plan(self):
        try:
            with open(self.changes_file_path, "r", encoding="utf-8") as f:
                raw_changes = json.load(f)
        except (OSError, json.JSONDecodeError) as exc:
            raise UpdateManifestError("无法读取更新清单") from exc

        if not isinstance(raw_changes, dict):
            raise UpdateManifestError("更新清单必须是对象")

        plan = {"deleted_dir": [], "deleted": [], "added_dir": [], "added": [], "modified": []}
        for operation, entries in raw_changes.items():
            if operation not in plan:
                raise UpdateManifestError(f"更新清单包含未知操作: {operation}")
            if not isinstance(entries, list):
                raise UpdateManifestError(f"更新清单操作 {operation} 必须是路径列表")

            for original_path in entries:
                normalized_path = self._normalize_manifest_path(original_path)
                target_path = self._resolve_path_within_root(self.cover_folder_path, normalized_path)
                if operation in {"added", "modified"}:
                    source_path = self._resolve_path_within_root(self.extract_folder_path, normalized_path)
                    plan[operation].append((original_path, source_path, target_path))
                else:
                    plan[operation].append((original_path, target_path))

        return plan

    def validate_update_payload(self):
        """在关闭应用前校验更新包。"""
        self._incremental_update_plan = None
        if not os.path.exists(self.changes_file_path):
            if not Path(self.extract_folder_path, "AALC.exe").is_file():
                raise UpdateManifestError("完整更新包缺少 AALC.exe")
            return
        self._incremental_update_plan = self._load_incremental_update_plan()
        for file_path, src, _ in self._incremental_update_plan["added"] + self._incremental_update_plan["modified"]:
            if not os.path.isfile(src):
                raise UpdateManifestError(f"更新包缺少文件: {file_path}")

    def _prepare_update_payload(self, apply_mode):
        # 旧版更新器可在解压后通过 --apply-update 将安装交给新版。
        if apply_mode and os.path.isdir(self.extract_folder_path) and os.listdir(self.extract_folder_path):
            print("复用引导进程的解压结果...")
            return
        self.extract_file()

    def terminate_processes(self):
        """终止相关进程以准备更新。"""
        print("开始终止进程...")
        install_root = os.path.normcase(os.path.abspath(self.cover_folder_path)) + os.sep
        temp_root = os.path.normcase(self.temp_path) + os.sep
        launcher = os.path.normcase(os.path.join(self.cover_folder_path, self.updater_name))
        for proc in psutil.process_iter():
            try:
                exe_path = os.path.normcase(proc.exe())
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                continue
            # 覆盖 AALC 及安装目录内的附属进程（如 adb 服务），否则其可执行文件会被占用无法覆盖
            if proc.pid == os.getpid() or not exe_path.startswith(install_root) or exe_path.startswith(temp_root):
                continue
            try:
                if exe_path == launcher:
                    try:
                        proc.wait(timeout=10)
                        continue
                    except psutil.TimeoutExpired:
                        pass
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except psutil.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)
            except psutil.AccessDenied:
                print(f"无权限关闭或等待进程 PID: {proc.pid}")
            except psutil.NoSuchProcess:
                pass
        print("终止进程完成")

    def cleanup(self):
        """清理下载和解压的临时文件。"""
        print("开始清理...")
        for path, label, remover in (
            (self.download_file_path, "下载文件", os.remove),
            (self.extract_folder_path, "提取目录", shutil.rmtree),
            (self.changes_file_path, "变更清单文件", os.remove),
        ):
            try:
                remover(path)
            except FileNotFoundError:
                print(f"{label}不存在，跳过")
            except Exception as e:
                print(f"清理{label}失败: {e}")
        print("清理完成")

    def run(self, apply_mode=False, report_status=None):
        """运行更新流程。"""

        def report(step, text):
            if report_status is not None:
                report_status(step, text)

        report(1, "正在解压更新包…")
        self._prepare_update_payload(apply_mode)
        report(2, "正在校验更新包…")
        self.validate_update_payload()
        report(3, "正在关闭 AALC…")
        self.terminate_processes()
        # 随包更新器作为普通文件覆盖，安装期间只运行当前更新器。
        report(4, "正在安装更新…")
        self.cover_folder()
        report(5, "正在清理临时文件…")
        self.cleanup()
        report(6, "正在启动 AALC…")
        os.startfile(os.path.abspath("AALC.exe"))
        print("更新完成，已启动 AALC")


def _get_qt_app():
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    icon_path = Path("assets/logo/my_icon_256X256.ico")
    if icon_path.is_file():
        app.setWindowIcon(QIcon(str(icon_path)))
    return app


def run_with_progress(file_name, apply_mode):
    from PySide6.QtCore import Qt, QThread, Signal, Slot
    from PySide6.QtWidgets import QProgressBar, QProgressDialog

    class ProgressDialog(QProgressDialog):
        # 安装开始后不能通过关窗中断文件覆盖。
        def closeEvent(self, event):
            event.ignore()

        def reject(self):
            pass

        @Slot(int, str)
        def show_status(self, step, text):
            self.setValue(step)
            self.setLabelText(text)

    class InstallThread(QThread):
        status = Signal(int, str)
        error = None

        def run(self):
            try:
                Updater(file_name).run(apply_mode=apply_mode, report_status=self.status.emit)
            except Exception as exc:
                self.error = exc

    app = _get_qt_app()
    dialog = ProgressDialog()
    dialog.setWindowTitle("AALC 更新")
    dialog.setMinimumSize(520, 150)
    font = dialog.font()
    font.setPointSizeF(max(font.pointSizeF(), 14.0))
    dialog.setFont(font)
    dialog.setWindowFlag(Qt.WindowType.WindowCloseButtonHint, False)
    dialog.setCancelButton(None)
    dialog.setRange(0, Updater.TOTAL_STEPS)
    dialog.setValue(0)
    dialog.setAutoClose(False)
    dialog.setAutoReset(False)
    dialog.findChild(QProgressBar).setTextVisible(False)
    dialog.setLabelText("正在准备更新…")

    worker = InstallThread()
    worker.status.connect(dialog.show_status, Qt.ConnectionType.QueuedConnection)
    worker.finished.connect(app.exit, Qt.ConnectionType.QueuedConnection)
    dialog.show()
    worker.start()
    app.exec()
    worker.wait()
    dialog.hide()
    if worker.error is not None:
        raise worker.error


def show_update_error(exc):
    from PySide6.QtWidgets import QMessageBox

    app = _get_qt_app()
    log_path = Path("update_temp/updater.log").resolve()
    reason = str(exc)
    if isinstance(exc, subprocess.CalledProcessError):
        reason = f"解压更新包失败（7-Zip 退出码 {exc.returncode}）"
    QMessageBox.critical(app.activeWindow(), "AALC 更新失败", f"{reason}\n\n日志位置：{log_path}")


def check_temp_dir_and_run(temp_path):
    """从临时目录安装，使安装时可以覆盖原位置的更新器。"""
    file_path = Path(sys.executable).resolve()
    if file_path.parent != temp_path:
        destination_path = temp_path / file_path.name
        shutil.copy2(file_path, destination_path)
        subprocess.Popen([destination_path, *sys.argv[1:]], creationflags=subprocess.CREATE_NO_WINDOW)
        return

    args = sys.argv[1:]
    apply_mode = args[:1] == ["--apply-update"]
    file_args = args[1:] if apply_mode else args
    if len(file_args) != 1:
        raise ValueError("请通过 AALC 启动更新程序")
    file_name = file_args[0]
    # 多个确认共用下载和解压目录，只允许一个进程安装。
    with (temp_path / "updater.lock").open("a+b") as lock_file:
        lock_file.seek(0)
        try:
            msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            print("已有更新进程正在运行，跳过重复启动")
            return
        run_with_progress(file_name, apply_mode)


if __name__ == "__main__":
    if not getattr(sys, "frozen", False):
        sys.exit("更新程序只支持打包成 exe 后运行")

    try:
        temp_path = Path("update_temp").resolve()
        temp_path.mkdir(exist_ok=True)
        with (temp_path / "updater.log").open("a", encoding="utf-8", buffering=1) as stream:
            with redirect_stdout(stream), redirect_stderr(stream):
                try:
                    check_temp_dir_and_run(temp_path)
                except Exception:
                    traceback.print_exc()
                    raise
    except Exception as exc:
        show_update_error(exc)
        sys.exit(1)
