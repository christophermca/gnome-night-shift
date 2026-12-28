import subprocess

TIMEOUT = 30
SYSTEMCTL = ["systemctl", "--user"]


class SystemdError(Exception):
    """systemctl failed or couldn't run"""


class SystemdManager:
    """
    runs `systemctl --user`
    """

    def _systemctl(self, *args: str) -> str:
        command = [*SYSTEMCTL, *args]
        try:
            return subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=TIMEOUT,
                check=True,
            ).stdout
        except FileNotFoundError:
            raise SystemdError("systemctl not found") from None
        except subprocess.TimeoutExpired:
            raise SystemdError(f"{' '.join(command)} timed out") from None
        except subprocess.CalledProcessError as e:
            message = e.stderr.strip() or f"exit code {e.returncode}"
            raise SystemdError(f"{' '.join(args)} failed: {message}") from e

    def reload(self) -> None:
        self._systemctl("daemon-reload")

    def enable(self, units: list[str]) -> None:
        self._systemctl("enable", *units)

    def disable(self, units: list[str]) -> None:
        self._systemctl("disable", *units)

    def start(self, unit: str) -> None:
        self._systemctl("start", "--no-block", unit)

    def stop(self, unit: str) -> None:
        self._systemctl("stop", "--no-block", unit)

    def restart(self, unit: str) -> None:
        self._systemctl("restart", "--no-block", unit)
