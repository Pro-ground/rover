# HTML for the desktop camera viewer only. Not the WiFi setup portal.


# Page the browser loads at /. The image URL is fetched again on a timer.
def viewer():
    return """<!DOCTYPE html>
<html lang="en">
    <head>
        <title>Rover camera</title>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <link rel="icon" href="data:,">
    </head>
    <body>
        <h1>Rover camera</h1>
        <img id="frame" src="/capture" alt="camera">
        <script>
            setInterval(function () {
                document.getElementById("frame").src = "/capture?" + Date.now();
            }, 500);
        </script>
    </body>
</html>
"""
