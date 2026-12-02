# Router names and passwords on the board, at a fixed path.
# A relative name would follow the current directory, so a mounted REPL and a
# flash boot would open two different files. Plain text, not encrypted.
WIFI_CREDENTIALS = "/wifi.dat"


# Overwrite /wifi.dat with SSID;password lines. Passwords are stored in plain text.
def write_credentials(profiles):
    lines = []
    for ssid, password in profiles.items():
        lines.append(f"{ssid};{password}\n")
    with open(WIFI_CREDENTIALS, "w") as file:
        file.write("".join(lines))


# Load saved networks from /wifi.dat into a dict. A missing file means no profiles yet.
def read_credentials(debug=False):
    lines = []
    try:
        with open(WIFI_CREDENTIALS) as file:
            lines = file.readlines()
    except Exception as error:
        if debug:
            print(error)
    profiles = {}
    for line in lines:
        ssid, password = line.strip().split(";")
        profiles[ssid] = password
    return profiles
