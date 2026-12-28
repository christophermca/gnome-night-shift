"""Ask Geoclue for this computer's location over D-Bus, without PyGObject.

Geoclue drops a client when the D-Bus connection that created it closes,
so every step runs on one connection, held open until the end.
"""

import time

from jeepney import DBusAddress, Properties, new_method_call
from jeepney.io.blocking import open_dbus_connection
from jeepney.wrappers import unwrap_msg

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


def locate(
    accuracy: int = CITY, timeout: float = 30
) -> tuple[float, float] | None:
    """(latitude, longitude), or None if Geoclue gave none within `timeout`."""
    with open_dbus_connection(bus="SYSTEM") as bus:

        def call(message):
            return unwrap_msg(bus.send_and_get_reply(message, timeout=timeout))

        # 1. Ask the manager for a client of our own
        (client_path,) = call(new_method_call(MANAGER, "GetClient"))
        client = DBusAddress(
            client_path, bus_name=GEOCLUE, interface=f"{GEOCLUE}.Client"
        )
        client_props = Properties(client)

        # 2. Say who we are and how precise we need to be, then start it
        call(client_props.set("DesktopId", "s", DESKTOP_ID))
        call(client_props.set("RequestedAccuracyLevel", "u", accuracy))
        call(new_method_call(client, "Start"))

        try:
            # 3. Wait for Geoclue to point the client at a Location object
            deadline = time.monotonic() + timeout
            while True:
                ((_, location_path),) = call(client_props.get("Location"))
                if location_path != "/":  # "/" means no fix yet
                    break
                if time.monotonic() > deadline:
                    return None
                time.sleep(0.5)

            # 4. Read the coordinates from it
            location = Properties(
                DBusAddress(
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
    print(locate())
