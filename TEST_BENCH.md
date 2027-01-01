# CJP Production Test Bench

Included in the standard AI release starting with **3.21.1-ai.54**. Use the normal `setup.sh` for a new installation or upgrade; no separate legacy ai.45 patch is needed.

1. Open **Examples > Test Benches > CJP Production Test Bench**.
2. Load the complete project, choose **Blocks** or **Python**, and connect the CJP.
3. Press **Run** and open **Dashboard** to inspect readings and test outputs.
4. Press **Stop** to finish. Hardware displays/LEDs can retain their last state.

The complete project is `blocks/examples/test-bench-cjp.codynick`; matching Python source is `blocks/examples/test-bench-cjp.py`. The archive includes both programs and the saved dashboard layout. Import the complete project to retain that layout; importing only Python creates the widgets when Run starts.

This is a manual test dashboard, without automatic pass/fail certification. Existing command protocols and firmware remain unchanged.

## Hardware and wiring

Use the usual shared gadget chain connected to the CJP and the correct gadget power/cables. Attach one of each listed gadget; this project does not add GPIO wiring or change addresses. Use the existing gadget wiring and rated power arrangement. Connect/disconnect physical gadgets with power removed, then reconnect CJP and Run again for a fresh startup check.

| Gadget | Selection or requirement |
| --- | --- |
| Temperature probe | Existing Temperature Sensor gadget |
| Ultrasonic | Standalone, device 0 (not UltraSeg); current bridge address 14 |
| Air Temp/Hum | Current gadget address 98 |
| Motion | Existing PIR gadget |
| Light | Standalone relative intensity, address 103; percent, not lux |
| Soil moisture | ID104 (0x68) only |
| Seven-segment | Standalone, device 0 (not UltraSeg) |
| LED matrix | Existing external 8x8 LED Matrix gadget; separate from CJP RGB LEDs |
| Sound Player | DFPlayer chain gadget, address 16, with the matching prerecorded SD-card layout |

## Bench operation

The bench has 37 cards for live readings, graphs and test controls. Bench notes, result cards, checklist controls and checklist instructions have been removed. Non-graph cards are three columns wide with 24-pixel value text; graphs keep their previous four-column width, two-row height, text size and 200-sample history. RGB and joystick remain the first two cards, side by side.


The seven monitored values are probe temperature, distance, air temperature, humidity, motion, relative light and soil moisture. Gauges/indicator and the latest 200 graph samples update continuously; motion counts rising edges. Graphs are bounded in memory, not permanent production logs. A cycle waits 0.5 seconds after serial work, so transport time determines the actual rate. A first missing reply may take 2.5 seconds; that command then has a five-second retry backoff. The onboard joystick instead waits 100 ms per attempt, retries once on timeout and allows the next poll immediately.

- 7seg Display: select a number and Apply 7seg Display. The digit test shows 888.8, 88.88 and 8.888 for one second each, leaving the last pattern displayed. Show 7SEG displays the four literal characters; Clear 7seg Display blanks it.
- LED matrix: **Matrix continuous test** (off initially) lights one new pixel per main-loop iteration, row by row, keeping earlier pixels lit. After all 64 are on, the following iteration clears the matrix; the next iteration starts again. No extra wait or long loop is added, so sensor polling continues; other blocking output tests can slow the animation. Manual matrix buttons are ignored and their clicks discarded while enabled. Switching it off clears the matrix once and restores manual controls. Pattern 0 clears, 1 draws corners, 2 draws a diagonal. Apply sends it; HELLO scrolls text; Clear blanks it.
- Sound Player: choose English, Arabic, German, French, Persian or All languages, then Play Hello. All languages plays each greeting sequentially in that order. Persian uses the existing Salam recording; other greetings use the existing Hello phrase mappings. The matching SD recordings must be installed. Audio recording and Play selected audio add 99 catalogue choices (folders 01, 03, 04 and English phrases other than Hello); unnamed tracks have folder/track labels. Selected audio starts without waiting for completion. Volume 0 maps to silence; other values map to 40 + 0.6 × slider percent. Existing pause, resume and stop controls remain. The program waits for greetings to finish, so sensor polling pauses during this short test.
- Test RGB LEDs: the only RGB control is the first button at the top, next to the single joystick card. One press sets all 16 LEDs to 100% red, waits two seconds after the fill, then 100% green for two seconds and 100% blue for two seconds. All LEDs turn off after the blue hold. Each LED write uses the superadmin command delay. Stop can interrupt the sequence. Sensor polling pauses during this short sequence. Serial transport and browser scheduling still take time; this is a rapid sequential change, not an atomic update. The command set and firmware are unchanged. No extra RGB controls or checklist card are shown.
- CJP joystick: the second card, beside Test RGB LEDs, is the only joystick card. Press Run, move up/down/left/right and diagonally, press the center and release. Its live text shows directions/combinations, click and neutral. No separate click indicator, counter or checklist result is created. Monitoring resumes after the RGB sequence if you run that test.
- CJP buzzer: select 50–1000 ms and press CJP buzzer test to play C4. Each test is bounded to the chosen duration; it is separate from the external Sound Player.


Run recreates the current compact widgets. Stop interrupts serial waiting and leaves display outputs at their last commanded values. Existing DFPlayer Stop cleanup is retained. No commands replay automatically when an absent actuator returns; press its control again. Reconnect CJP through the normal Connect flow after USB loss; hardware programs stop with an error; reconnect and press Run again.

## Shared fallback behavior

Both browser Python and Blocks require a connected CJP for hardware execution. Blocks checks hardware blocks before running; browser Python checks standard hardware references/aliases before executing user code, and every actual hardware operation checks again. Dynamic Python references are caught at the first hardware operation. Disconnecting CJP stops a hardware program, shows an error, restores Run, and returns the USB button to Connect once the port is disconnected. Simulation-only programs remain usable without CJP.

At startup, existing sensor reads and the Sound Player busy query check gadgets referenced by the program. One popup lists confirmed unavailable gadgets and the program continues. A zero reading alone is never treated as proof of absence. Legacy sensors may return normal-looking zero when absent; matrix and 7seg writes have no presence acknowledgement. These cannot reliably be listed without changing the existing protocol, which this patch does not do. The check sends no actuator output/playback commands.

Individual gadget failures still return 0 (False for Boolean, empty text for string reporters) and missing output errors are skipped while CJP remains connected. Per-gadget failures continue to be logged once per run; there are no repeated failure popups during the loop. Successful later operations recover. Programming errors and Stop remain effective.

`await hardware.status('soil')` and the Sensors **hardware status** reporter return the last operation status for a device in the current run. This API remains available to custom programs; the bench does not create availability status cards. Keys: temperature, ultrasonic, air, motion, light, soil, seven, matrix, dfplayer, cjp. Status is informational: Air/Light/Sound Player replies can report errors, but older sensors can return a normal-looking zero even when absent. Seven-segment and matrix commands have no presence acknowledgement. Consequently **Reading received; presence unverified** and **Command sent; verify output** do not prove physical presence. Zero is never automatically marked PASS. No new firmware or chain discovery protocol is required.

This test bench affects browser programs, not the older standalone desktop Python preview/export libraries. Dashboard views share state within the same browser/profile/site, not across separate computers.

## Validation

Automated checks execute the actual Blockly bench and the shipped Python source with the real codynick API and mocked hardware/browser bridges. They cover every sensor and actuator control including RGB LEDs 0–15, single-card joystick states and buzzer, absence of availability cards, compact layout at desktop/tablet/mobile widths, absence of notes/results/checklist, unavailable defaults, CJP disconnect enforcement, warning deduplication, recovery, timeout backoff, argument validation, startup popup aggregation, decimal patterns, 7SEG text, all six language choices and Stop. Existing hardware, light, air and DFPlayer regressions are included. Physical CJP, real sensor accuracy, audio/SD behavior and live server installation remain pending.
