# HTML for the WiFi setup portal only. Handlers import these strings; this file does not speak HTTP or WiFi.


# Wrap a body snippet in a full HTML document. Used for short status pages (success, error, 404).
def document(body):
    return """
            <!DOCTYPE html>
            <html lang="en">
                <head>
                    <title>WiFi Manager</title>
                    <meta charset="UTF-8">
                    <meta name="viewport" content="width=device-width, initial-scale=1">
                    <link rel="icon" href="data:,">
                </head>
                <body>
                    {0}
                </body>
            </html>
        """.format(body)


# Start of the network-picker page: heading and opening of the POST form. SSID rows are sent next.
def form_head():
    return """
            <!DOCTYPE html>
            <html lang="en">
                <head>
                    <title>WiFi Manager</title>
                    <meta charset="UTF-8">
                    <meta name="viewport" content="width=device-width, initial-scale=1">
                    <link rel="icon" href="data:,">
                </head>
                <body>
                    <h1>WiFi Manager</h1>
                    <form action="/configure" method="post" accept-charset="utf-8">
        """


# One scanned network as a radio button the user can select.
def ssid_radio(ssid):
    return """
                        <p><input type="radio" name="ssid" value="{0}" id="{0}"><label for="{0}">&nbsp;{0}</label></p>
            """.format(ssid)


# Password field, submit button, and closing tags for the network-picker page.
def form_tail():
    return """
                        <p><label for="password">Password:&nbsp;</label><input type="password" id="password" name="password"></p>
                        <p><input type="submit" value="Connect"></p>
                    </form>
                </body>
            </html>
        """


# Shown when the form is submitted with an empty SSID.
def ssid_required():
    return """
                    <p>SSID must be providaded!</p>
                    <p>Go back and try again!</p>
                """


# Shown after the station radio has joined the chosen network.
def connect_success(ssid, ip):
    return """
                    <p>Successfully connected to</p>
                    <h1>{0}</h1>
                    <p>IP address: {1}</p>
                """.format(ssid, ip)


# Shown when join was attempted but the radio did not get an IP in time.
def connect_failure(ssid):
    return """
                    <p>Could not connect to</p>
                    <h1>{0}</h1>
                    <p>Go back and try again!</p>
                """.format(ssid)


# Shown when the POST body has no ssid= and password= fields.
def params_missing():
    return """
                <p>Parameters not found!</p>
            """


# Shown for any path that is not / or /configure.
def not_found():
    return """
            <p>Page not found!</p>
        """
