# The file where router SSIDs and passwords are stored.
# There is no encryption, it's just a plain text archive. Be aware of this security problem!
WIFI_CREDENTIALS = 'wifi.dat'


# Overwrite wifi.dat with SSID;password lines. Passwords are stored in plain text.
def write_credentials(profiles):
    lines = []
    for ssid, password in profiles.items():
        lines.append('{0};{1}\n'.format(ssid, password))
    with open(WIFI_CREDENTIALS, 'w') as file:
        file.write(''.join(lines))


# Load saved networks from wifi.dat into a dict. Missing file means "no profiles yet".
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
        ssid, password = line.strip().split(';')
        profiles[ssid] = password
    return profiles
