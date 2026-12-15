# Known issues

## A waiting update is not announced on the touchscreen

**Status: planned.**

The printer checks for updates twice a day, but the result only reaches the
console and the Settings → Updates screen. Nothing appears on the
touchscreen's notification bell, so an update can sit unnoticed.

The plan: when an update is waiting, the bell shows a count; tapping the
notification offers Update, which installs it the same way `UPDATE_FIRMWARE`
does (never mid-print).

Until then, open **Settings → Updates**, or run `CHECK_FIRMWARE_UPDATES` from
the macro list or Mainsail's console. See [Updating](upgrading.md).

## OrcaSlicer sends a 3MF file instead of G-code

Some OrcaSlicer-family profiles (the FlashForge/Kobra machines among them)
upload a `.gcode.3mf` project rather than a plain `.gcode`, and expose no way
to turn that off. A `.3mf` is a ZIP whose toolpath lives in
`Metadata/plate_<n>.gcode`; the stock `virtual_sdcard` only accepts a
recognised G-code extension, so starting one over Moonraker/Mainsail used to
fail with `Unable to open file`, and Moonraker's file list hides it (wrong
extension) even though it is sitting in `gcodes`.

`[ff_print]` now unwraps it automatically: when `SDCARD_PRINT_FILE`/`M23` name
a `.3mf`, it extracts the plate G-code to a sibling `.gcode` and prints that,
before anything heats or homes. Nothing to configure — upload and print as
usual. Set `unwrap_3mf: False` in the `[ff_print]` section to require plain
G-code instead.

Alternatively, stop the slicer wrapping in the first place: in **Printer
Settings**, with the upload protocol set to **Moonraker**, uncheck

> Use 3MF instead of G-code

(the preset key is `use_3mf`), and it will upload a plain `.gcode`.

## Tool pickup fails at some docks (E0051-E0054)

**Status: fixed in the 1.1.0 build of 2026-12-13 and validated on hardware
over the following two days: four pressure-advance calibrations chained back
to back the same night, a first-try T0 pickup after a cold overnight
power-off, a full day of calibration grabs and prints, a 2 h 38 m
single-head print on T3 (the worst dock), and a four-head multi-colour job
swapping tools every 15-25 seconds — 78 toolchanges observed, zero
failures, every dock latching first try throughout.**

Symptom: a toolchange reaches the dock, the grab runs, and verification fails
with `T<n> pickup could not be verified: in_dock=True grab_sensor=False`
(firmware error E0051+n). The print pauses. A failed grab also leaves the
clamp closed on nothing, which makes every later pickup fail too — see the
recovery note at the end.

Six distinct causes were found on hardware, each masking the next:

1. **The 20 mm bed-in pull-back was missing.** Stock draws the just-caught
   head 20 mm out of the dock between the two lock stages so the ball beds
   into the cam's catch; fully seated, the ball sits too deep. The near docks
   tolerated it, the far ones (T2/T3) did not. Restored as
   `lock_bed_distance` (default 20).
2. **T3's factory dock_x is 0.39 mm short.** The factory calibration stores
   296.643 for T3 where T0/T2 sit at 297.034, and at that X the head never
   seats far enough to latch. An earlier revision of this page said the docks
   "differ only in Y" and dock_x was "the wrong lever" — that was exactly
   wrong, and the 0.39 mm was visible in the imported numbers all along.
   Fixed by `dock_x_offset` (per-dock X added on top of the imported dock_x;
   ships as `0, 0, 0, 0.391388`), leaving the factory values intact.
3. **The second lock stage ran asynchronously.** `FF_MOTOR_GRAB2`'s 1.5 s
   gear tighten was fired `SYNC=0`, overlapped with the withdraw — the
   carriage dragged the head out while the cam was still closing. Stock
   supervises this stage. Now `SYNC=1`: the tighten completes at the bed-in
   stop before any move.
4. **The release was unsupervised.** `FF_MOTOR_RELEASE` was also fired
   `SYNC=0`, so when the unlock stroke missed its endstop the error surfaced
   where nothing was listening: the firmware's 3-send retry (the port of the
   stock application's supervision) never ran, and the lock gear was left at
   an arbitrary angle. From there every pickup on every dock fails, and
   power cycling does not help — the angle is mechanical. One missed release
   followed by all-dock failures is exactly the cascade recorded in
   printer.log on 2026-12-13. Now `SYNC=1`: a missed endstop is caught and
   re-sent up to three times, as stock did.
5. **The lock motor braked 25 % harder than stock.** The fork raised the
   lock-stroke accelerations to save time. On the release's stop-on-endstop
   stroke a harder brake stops shorter past the trigger, parking the cam
   nearer the spring side of its open detent — warmed up after a couple of
   calibration prints, the clamp could creep shut in the seconds between
   docking one head and picking up the next, and that pickup then pushed the
   head against the dock wall with the balls locked. Stock's accelerations
   (1.5 / 1.0 / 1.5) are restored.
6. **Pressure-advance calibration bent the ruler.** The PA sweep parks over
   the chute and hard-disables the X/Y drivers while the extruder runs its
   sweeps — and the dead carriage drifts under the hammering (3.25 mm
   measured). The sweep's exit only *replayed* the position it believed,
   so every dock was ~3 mm off until the next homing: the first pickup after
   a PA run seated shallow and clamped air. The sweep now re-homes X and Y
   as it hands the machine back. On top of that, the grab gained a depth
   gate: the grab sensor is a contact plate that is pressed well before full
   seat on an honest ruler, so the firmware now checks it 5 mm out — not
   pressed there means the position is wrong or the dock is obstructed, and
   the carriage backs off, re-homes once and retries rather than locking at
   a fake depth.

Note that no firmware can grab a head whose mating face carries a solid PLA
blob: if pickups fail on one head only, inspect and clean its face and the
carriage plate first.

**Recovery: clamp left closed on nothing.** After any failed grab the clamp
balls are locked with no head held, and they stay locked through power
cycles. To reopen, run in the console:

```
SET_PIN PIN=A4988_REF VALUE=0.35
MANUAL_STEPPER STEPPER=gear_stepper ENABLE=1 SET_POSITION=0 MOVE=-0.02 SPEED=0.25 ACCEL=1.5 SYNC=1
QUERY_ENDSTOPS
```

Repeat the second and third lines until `manual_stepper gear_stepper` reads
`TRIGGERED` — that is the open reference (typically five repeats). Finish
with `UPDATE_DELAYED_GCODE ID=LOW_VREF DURATION=1`, and toolchanges work
again immediately.

## Clock shows UTC whatever timezone is picked

**Status: fixed in 1.0.1 -- confirmed on the clock face itself, 15 Dec
2026, after a clean 1.0.1 install: multiple timezones picked from the
dropdown, each showing correctly on the lock screen.** The 1.0.0 "fix"
(pointing TZDIR at
HelixScreen's bundled timezone database) did not work, and the reason it
passed its ssh check is instructive: the screen app is a fully static
binary whose C library (musl) never reads TZDIR -- it searches only three
fixed paths, none of which exist on this printer -- while the ssh test used
the system's other C library (glibc), which does read TZDIR. Backend
verified, screen broken.
The timezone setting always saved and re-applied correctly -- the log
proves it on every boot -- but with no database on any path the screen app
searches, every choice fell back silently to UTC. On a 12-hour face UTC is
11 hours behind Sydney, which reads as "one hour fast" when the AM/PM goes
unnoticed: that is how this page first misreported it.
The working fix: `/etc` on this printer is a writable partition, and
`/etc/zoneinfo` is one of the three paths the static binary does search, so
the UI service now links it to the timezone database HelixScreen already
ships. Applied live on 15 Dec, the screen process immediately began
stamping its log in local time, and the clock face showed local time --
seen and confirmed. The system clock stays UTC (no battery-backed clock;
time comes from the network each boot) -- web interfaces already convert
it and are unaffected.

## Input shaper Calibrate X/Y/All buttons do nothing

**Status: open, cause located.** The Input Shaper screen is one shared object
built once per boot of the screen app. Opened first from Settings →
Accelerometer it is built without its printer connection: the buttons
silently do nothing and the screen says "Not yet calibrated" despite values
in `[input_shaper]`. Opened first from Advanced → Input Shaping it works —
and then both entries work until the next restart. Klipper's side
(`SHAPER_CALIBRATE`, the lis2dw, the prep macro) is verified working. Fix:
the screen connects itself whichever menu opens it.

Until then, run resonance calibration from the browser instead: open
Mainsail (the printer's address, port 81) and run the `SHAPER_CALIBRATE`
macro from the console or the macro buttons. The same goes for the
stepper-level resonance damping, which has no touchscreen flow at all:
run `STEPPER_RESONANCE_FACTORY_CALIBRATE`, then `SAVE_CONFIG` when it
finishes. Both were validated this way on a real machine (14/12/2026);
the touchscreen is the only thing missing, not the calibration.

## Door and top-cover switches do nothing (stock paused the print)

**Status: open.** Both switches are wired and configured
(`[gcode_button topDoor/frontDoor]`) but with empty `press_gcode`. Stock's
app polled them and paused when its `openDoorPause` setting was on; that
layer was never ported. Fix: pause-on-open in the Klipper config behind a
setting, like the runout port.

## Timelapse never records

**Status: open, cause located.** The recorder (moonraker-timelapse) ships
enabled in `layermacro` mode, which captures a frame only when the print's
G-code calls `TIMELAPSE_TAKE_FRAME` at each layer — and no slicer profile
emits it. Either the slicer's layer-change G-code gains that line, or the
recorder is switched to time-based `hyperlapse` mode.

## USB stick is not reachable over the LAN

**Status: by design, for now.** Moonraker serves only the roots it is given
(gcodes, timelapse, config, logs); the USB mount is not among them, so no
LAN client can list the stick — only the printer's own screen can. Exposing
the mount as a Moonraker root is the fix if it is ever wanted.
