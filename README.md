# 2027 IEEE Rising Stars Badge

CircuitPython software for the Rising Stars badge.

## Setup and personalization

The board runs the files in the [`code`](code) directory. To install an update,
copy `badge_ui.py`, `badge_games.py`, and `risingstars_logo_globe_48px.bmp` to
the root of the CIRCUITPY drive, then copy `code.py` last. Keep the existing
`lib` directory and badge logo bitmap from this repository's `code` directory
on the drive. CircuitPython normally
restarts when files are changed. Back up any personal changes on the drive
before copying.

Edit the configuration near the top of [`code.py`](code/code.py) to set
`first_name`, `last_name`, `title`, and `organization`. The contact QR uses
`qr_linkedin_url` when provided, or `qr_email` otherwise; the name QR uses
`qr_first_name` and `qr_last_name`. Add a `.gif` file to the drive's root to
use the GIF screen. As in the original software, the first GIF found is played;
use one GIF if you need to choose which file plays.

## Navigating the badge

The badge starts on the name screen. The default controls are:

| Position | Button | Menu action |
| --- | --- | --- |
| Top left | 1 | Up |
| Bottom left | 2 | Down |
| Top right | 3 | Back |
| Bottom right | 4 | Select |

From the badge, QR, GIF, or example screen, **press and release Back** to open
the menu. Move through the list with Up and Down; it wraps at either end.
Select opens the highlighted screen. Back from the menu returns to the screen
that opened it. The labels at the sides of the menu follow the configured
physical buttons. The menu's hold hint reminds you that some interactive
screens require holding Back instead of briefly pressing it.

The green and red LEDs normally alternate, and the RGB LED cycles through
colors. Menu navigation does not change the RGB mode.

### Hardware test

Choose **Hardware** from the menu to see the physical button states, green and
red LED states, and RGB mode and color. The green and red LEDs continue to
alternate. The test uses physical button numbers, regardless of remapping:

- Press button 1 to toggle the RGB rainbow.
- Hold button 2, 3, or 4 for green, red, or blue, respectively. If more than
  one is held, button 2 takes priority, then 3, then 4.
- To leave, hold the configured Back button for two seconds. The display shows
  progress; a short press remains available to the test. The normal RGB
  animation resumes when the test ends.

If Back is remapped, holding that physical button both performs its test
function and exits after the configured hold time.

### Games

Choose **Reaction** or **Dodge** from the menu. Use the configured Up and Down
buttons to choose Easy, Medium, or Hard, then choose Shapes or Logo. Select
confirms each choice. The logo mode uses the supplied 48×48 logo; if its bitmap
is missing, the game displays an error instead. Hold Back to leave a game.

- **Reaction:** Release Select, wait for GO, then press Select. You get three
  attempts. Pressing early or missing the response window consumes an attempt.
  The response windows are 2 seconds on Easy, 1.5 on Medium, and 1 on Hard.
- **Dodge:** Hold Down to move left or Select to move right. Avoid the falling
  obstacles; each one avoided earns a point. The game ends after 30 seconds or
  three collisions. Higher difficulties use faster, more frequent obstacles.

On the result screen, press Select to replay or briefly press Back to change the
appearance or difficulty. Each game's best result per difficulty is shared
between visual modes and kept only until the badge restarts. No scores are
written to the drive or nonvolatile memory. Game-specific LED feedback gives
way to the usual animation after leaving the game.

### Remapping buttons

Change `BUTTON_BINDINGS` near the top of `code.py`. Each physical button number
must appear exactly once; invalid bindings raise an error instead of silently
choosing a control. For example:

```python
BUTTON_BINDINGS = {"up": 1, "down": 2, "back": 3, "select": 4}
BUTTON_DEBOUNCE_SECONDS = 0.03
BUTTON_HOLD_SECONDS = 2.0
```

Adjust the hold duration to change the interactive-screen exit gesture.
Debouncing filters out the rapid electrical transitions of a single press.
The physical pin constants are separate from these action bindings.

## Add your own screen

The menu already contains **Example**, implemented as `ExampleScreen` in
`code.py`. Change its text to try a simple customization. To add another
screen, define a `Screen` subclass before `screen_entries`. This example uses
the helpers and imports already in `code.py`:

```python
class GreetingScreen(Screen):
    def enter(self, now):
        # Build a display group whenever this screen opens.
        self.group = displayio.Group()
        self.group.append(text_label("Welcome!", 70, 90, 2))
        self.group.append(text_label("Press Back for menu", 55, 140))
        show_group(self.group)

    def exit(self):
        # Release references to objects created for this screen.
        self.group = None
```

Add an entry inside `screen_entries`:

```python
    ("greeting", "Greeting", GreetingScreen()),
```

Use a unique ID other than `menu` and a short menu title (at most 12
characters). The first entry is the startup screen. To keep the interface
responsive, do not put a `while True` loop or a long `time.sleep()` inside a
screen. Instead, optionally override these hooks:

- `enter(now)`: prepare and display the screen when it opens.
- `update(now)`: perform a small animation or periodic update; `now` is
  `time.monotonic()` in seconds.
- `handle_event(button, event, now)`: react to a physical button number and an
  event named `pressed`, `released`, `short`, or `held`. A short press produces
  `pressed`, `released`, then `short`; a long press produces `pressed`, `held`,
  then `released`.
- `exit()`: release files, GIF decoders, and other screen-specific resources.

Ordinary screens open the menu on a short Back press. To use all four buttons
in a future game, add its ID to `interactive_screens` in the `Navigation`
constructor alongside `hardware`. Interactive screens exit to the menu on a
long Back press; show that gesture and its progress in the screen, as the
hardware test does. Navigation consumes the exit event before the screen sees
it. Keep updates short so the hold gesture and LED animation remain responsive.
The hardware test also demonstrates writing `rgb_led.color` and reading the
other two LEDs. The normal RGB animation resumes when a screen is left.

## Development checks

On a computer with Python installed, run `python -m unittest discover -s tests
-v` from the repository root. These tests cover the hardware-independent button,
navigation, and LED-test logic; they do not replace testing the display, LEDs,
GIF timing, and physical buttons on the badge.
