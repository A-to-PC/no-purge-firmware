# Watching prints with Obico

[Obico](https://www.obico.io) lets you watch the printer from your phone or
another computer, sends you notifications as a print goes, and can spot a
print that has failed. Reforge ships the part that runs on the printer, so
there is nothing extra to install. You only link it to an Obico server.

Linking is optional. Until you link it, it does not run and nothing leaves the
printer.

## What you need

One of these:

- an account on **obico.io**, Obico's own service, or
- **your own Obico server** on your network.

The printer must be on your network, and for obico.io it must reach the
internet.

## Linking the printer

1. On the Obico website or your Obico server, choose **Link New Printer** and
   follow it until it shows a **6-digit code**.
2. On the touchscreen, open **Settings → Connection → Obico**.
3. Type the server's address in **Server**:
    - obico.io: `https://app.obico.io`
    - your own server: its address and port, for example `192.168.1.20:3334`
4. Type the 6-digit code in **Code**, and press **Link**.

The status line changes to **Linked to** and the address, and Obico then shows
the printer as online.

You can do the same from Mainsail's console:

```
OBICO_LINK SERVER=192.168.1.20:3334 CODE=123456
```

## If linking fails

The screen says why, under the buttons:

| Message | What to do |
|---|---|
| the code was not accepted -- it may have expired | Codes expire. Get a new one from **Link New Printer** and try again |
| cannot reach ... -- check the address and that the server is running | Check the address and port, and that the server is switched on and on the same network |
| ... answered HTTP ... -- is that an Obico server? | The address answers, but not as Obico. Check the port |

## Unlinking

Settings → Connection → Obico → **Unlink**, or `OBICO_UNLINK` in the console.
The printer stops reporting to Obico straight away. To link it again, get a new
code; the screen remembers the last server, so you only type the code.

## What goes to the server

- Print status: progress, temperatures, the file being printed.
- The camera, as a picture about every ten seconds. Obico's live video needs a
  program this printer does not have, so the camera view in Obico is a series
  of pictures, not a smooth video.

Crash reports to obico.io are switched off.
