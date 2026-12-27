import subprocess

TIMEOUT = 3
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
            result = subprocess.run(
                command,
                captured_output=True,
                text=True,
                timeout=TIMEOUT,
                check=True,
            )
        except FileNotFoundError:
            raise SystemErorr("systemctl not found") from None
        except subprocess.CalledProcessError as e:
            message = e.stderr.strip() or f"exit code {e.returncode}"

    def reload(self) -> None:
        self._systemctl("daemon-reload")

    def enable(self, units: list[str]) -> None:
        self._systemctl("enable", *units)

    def disable(self, units: list[str]) -> None:
        self._systemctl("disable", *units)

    def start(self, unit: str) -> str:
        self._systemctl("start", unit)

    def stop(self, unit: str) -> str:
        self._systemctl("stop", unit)

    def restart(self, unit: str) -> str:
        self._systemctl("restart", unit)
