// Ask for the Wi-Fi name and password over serial when the board has none saved,
// then keep them in the chip's own flash and join that network on later boots.
// The password is never written into the sketch.

// Blocks until the station has an IP address from the router.
void wifi_connect_with_stored_credentials();

// Watch the serial port for a line that is exactly "wifi-clear".
// That erases the saved network and reboots so the next boot asks again.
void wifi_poll_clear_command();
