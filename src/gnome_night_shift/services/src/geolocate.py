import time

from dataclasses import dataclass
from jeepney import DBusAddress, Properties, new_method_call
from jeepney.io.blocking import open_dbus_connection
from jeepney.wrappers import unwrap_msg
from enum import IntEnum

SYSTEM_BUS = "SYSTEM"
GEOCLUE = "org.freedesktop.GeoClue2"
MANAGER = DBusAddress(
    "/org/freedesktop/GeoClue2/Manager",
    bus_name=GEOCLUE,
    interface=f"{GEOCLUE}.Manager",
)


CITY = 4  # GClueAccuracyLevel: COUNTRY=1, CITY=4, NEIGHBORHOOD=5, STREET=6, EXACT=8
DESKTOP_ID = (
    "gnome-night-shift"  # who's asking: Geoclue and the agent check it
)


@dataclass
class AccuracyLevel(IntEnum):
    """Geoclue's accuracy levels (GClueAccuracyLevel), for where-am-i."""

    COUNTRY = 1
    CITY = 4
    NEIGHBORHOOD = 5
    STREET = 6
    EXACT = 8


def geolocate(
    accuracy: int = AccuracyLevel.CITY, timeout: float = 30
) -> tuple[float, float] | None:
    with open_dbus_connection(bus=SYSTEM_BUS) as bus:

        def call(message):
            return unwrap_msg(bus.send_and_get_reply(message, timeout=timeout))

        # 1. Ask the managwr t=for a client of our own
        (client_path,) = call(new_method_call(MANAGER, "GetClient"))
        client = DBusAddress(
            client_path, bus_name=GEOCLUE, interface=f"{GEOCLUE}.Client"
        )
        client_props = Properties(client)

        # 2. Say who we are and how percise we need to be, then start it.
        call(client_props.set("DesktopId", "s", DESKTOP_ID))
        call(client_props.set("RequestedAccuracyLevel", "u", accuracy))
        call(new_method_call(client, "Start"))

        try:
            deadline = time.monotonic() + timeout
            while True:
                ((_, location_path),) = call(client_props.get("Location"))
                if location_path != "/":  # has not gotten location yet
                    break
                if time.monotonic() > deadline:
                    return None
                time.sleep(0.5)
            location = Properties(
                DBusAdress(
                    location_path,
                    bus_name=GEOCLUE,
                    interface=f"{GEOCLUE}.Location",
                )
            )
            ((_, lat),) = call(location.get("Latitude"))
            ((_, lng),) = call(location.get("Longitude"))
            return lat, lng
        finally:
            call(new_method_call(client, "Stop"))


if __name__ == "__main__":
    print(geolocate())
