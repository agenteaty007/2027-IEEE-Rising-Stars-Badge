"""Button events and screen navigation, independent of the badge hardware."""

BUTTONS = (1, 2, 3, 4)
ACTIONS = ("up", "down", "back", "select")


def validate_bindings(bindings):
    if set(bindings) != set(ACTIONS):
        raise ValueError("Button bindings must define up, down, back, and select")
    if set(bindings.values()) != set(BUTTONS):
        raise ValueError("Button bindings must use each physical button exactly once")


class ButtonEvents:
    def __init__(self, debounce_seconds, hold_seconds):
        if debounce_seconds < 0 or hold_seconds <= 0:
            raise ValueError("Invalid button timing")
        self.debounce_seconds = debounce_seconds
        self.hold_seconds = hold_seconds
        self.raw = {button: False for button in BUTTONS}
        self.pressed = {button: False for button in BUTTONS}
        self.changed_at = {button: 0 for button in BUTTONS}
        self.pressed_at = {button: 0 for button in BUTTONS}
        self.held = {button: False for button in BUTTONS}

    def update(self, readings, now):
        events = []
        for button in BUTTONS:
            raw = readings[button]
            if raw != self.raw[button]:
                self.raw[button] = raw
                self.changed_at[button] = now
            if (self.pressed[button] and not self.held[button]
                    and now - self.pressed_at[button] >= self.hold_seconds):
                self.held[button] = True
                events.append((button, "held"))
            if (raw != self.pressed[button]
                    and now - self.changed_at[button] >= self.debounce_seconds):
                self.pressed[button] = raw
                if raw:
                    self.pressed_at[button] = now
                    self.held[button] = False
                    events.append((button, "pressed"))
                else:
                    events.append((button, "released"))
                    if not self.held[button]:
                        events.append((button, "short"))
        return events


class Navigation:
    def __init__(self, screens, bindings, interactive_screens=()):
        validate_bindings(bindings)
        if not screens or "menu" in screens or len(set(screens)) != len(screens):
            raise ValueError("Screens must be nonempty, unique, and not named menu")
        if not set(interactive_screens).issubset(screens):
            raise ValueError("Interactive screens must be registered")
        self.screens = screens
        self.bindings = bindings
        self.interactive_screens = interactive_screens
        self.screen = screens[0]
        self.previous_screen = self.screen
        self.selected = 0

    def handle(self, button, event):
        previous = self.screen
        if self.screen == "menu":
            if event == "pressed" and button == self.bindings["up"]:
                self.selected = (self.selected - 1) % len(self.screens)
            elif event == "pressed" and button == self.bindings["down"]:
                self.selected = (self.selected + 1) % len(self.screens)
            elif event == "pressed" and button == self.bindings["select"]:
                self.screen = self.screens[self.selected]
            elif event == "short" and button == self.bindings["back"]:
                self.screen = self.previous_screen
        else:
            exit_event = "held" if self.screen in self.interactive_screens else "short"
            if button == self.bindings["back"] and event == exit_event:
                self.previous_screen = self.screen
                self.selected = self.screens.index(self.screen)
                self.screen = "menu"
        return self.screen != previous


class HardwareTest:
    def __init__(self):
        self.rainbow = True

    def handle(self, button, event):
        if button == 1 and event == "pressed":
            self.rainbow = not self.rainbow

    def rgb(self, pressed, rainbow_color, brightness):
        if pressed[2]:
            return (0, brightness, 0), "green"
        if pressed[3]:
            return (brightness, 0, 0), "red"
        if pressed[4]:
            return (0, 0, brightness), "blue"
        if self.rainbow:
            return rainbow_color, "rainbow"
        return (0, 0, 0), "off"
