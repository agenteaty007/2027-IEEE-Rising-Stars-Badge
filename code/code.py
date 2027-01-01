import time
import board
import microcontroller
import digitalio
import busio
import displayio
import fourwire
import terminalio
import adafruit_rgbled
from rainbowio import colorwheel
import adafruit_miniqr

from adafruit_display_text import label
import adafruit_ili9341

import gc
import os
import struct
import gifio
import pwmio
import random
from badge_ui import ButtonEvents, HardwareTest, Navigation
from badge_games import (
    DIFFICULTIES, MAX_OBSTACLES, OBSTACLE_SIZE, PLAYER_Y,
    DodgeGame, ReactionGame,
)

# --- Config ---
# customize for your badge main screen info
first_name = 'YourFirstName'
last_name = 'YourLastName'
title = 'YourTitle'
organization = 'YourOrganization'
# for QR codes, do not change qr_first_name and qr_last_name
qr_first_name = 'YourFirstName'
qr_last_name = 'YourLastName'
# change email and linkedin url, if you like
qr_email = 'youremail@ieee.org'
qr_linkedin_url = ''

# Physical buttons: 1 = upper left, 2 = lower left,
# 3 = upper right, 4 = lower right. Use each number exactly once.
BUTTON_BINDINGS = {"up": 1, "down": 2, "back": 3, "select": 4}
BUTTON_DEBOUNCE_SECONDS = 0.03
BUTTON_HOLD_SECONDS = 1.0

# --- Version ---
version = '1.0.1'

# --- Hardware ---
TFT_DC = microcontroller.pin.GPIO14
TFT_CS = microcontroller.pin.GPIO10
TFT_RST = microcontroller.pin.GPIO11
TFT_CLK = microcontroller.pin.GPIO12
TFT_MOSI = microcontroller.pin.GPIO13
TFT_LED = microcontroller.pin.GPIO9

RED_LED = microcontroller.pin.GPIO6
GREEN_LED = microcontroller.pin.GPIO5
BLUE_LED = microcontroller.pin.GPIO4

LED1_GREEN = microcontroller.pin.GPIO45
LED2_RED = microcontroller.pin.GPIO46

BUTTON_S1 = microcontroller.pin.GPIO2
BUTTON_S2 = microcontroller.pin.GPIO1
BUTTON_S3 = microcontroller.pin.GPIO42
BUTTON_S4 = microcontroller.pin.GPIO41

button_s1 = digitalio.DigitalInOut(BUTTON_S1)
button_s2 = digitalio.DigitalInOut(BUTTON_S2)
button_s3 = digitalio.DigitalInOut(BUTTON_S3)
button_s4 = digitalio.DigitalInOut(BUTTON_S4)

# --- Configure pins ---
# digital io
green_led1 = digitalio.DigitalInOut(LED1_GREEN)
green_led1.direction = digitalio.Direction.OUTPUT

red_led2 = digitalio.DigitalInOut(LED2_RED)
red_led2.direction = digitalio.Direction.OUTPUT

rgb_led = adafruit_rgbled.RGBLED(RED_LED, GREEN_LED, BLUE_LED, invert_pwm=True)
# rgb_led.color = (255, 0, 0)

# wait a bit for powerup
time.sleep(0.5)

# Used to ensure the display is free in CircuitPython
displayio.release_displays()

#*** TFT Display ***
# TFT display configuration
spi0 = busio.SPI(clock=TFT_CLK, MOSI=TFT_MOSI)

tft_cs = TFT_CS
tft_dc = TFT_DC
tft_rst = TFT_RST

# TFT display backlight
# pwm = pwmio.PWMOut(TFT_LED, frequency=1000)
# pwm.duty_cycle = 2 ** 16  # Cycles the pin with 50% duty cycle (half of 2 ** 16) at 50hz
tft_led_out = digitalio.DigitalInOut(TFT_LED)
tft_led_out.direction = digitalio.Direction.OUTPUT
tft_led_out.value = 1

# TFT display size
DISPLAY_WIDTH = 320
DISPLAY_HEIGHT = 240

# TFT display init
display_bus = fourwire.FourWire(spi0, command=tft_dc, chip_select=tft_cs, reset=tft_rst)
display = adafruit_ili9341.ILI9341(display_bus, width=DISPLAY_WIDTH, height=DISPLAY_HEIGHT, rotation=0 )

time.sleep(0.1)  # Wait a bit

# Create a display group for our screen objects
g = displayio.Group()
mtt = displayio.Group()

font = terminalio.FONT
color = 0xFFFFFF
color_black = 0x000000

# Font assistance parameters
FONT_X_SIZE = 6                 # number of x-pixels per character, 5 + 1
FONT_Y_SIZE = 8                 # number of y-pixels per character, 7 + 1

# Get a dictionary of GIF filenames at the passed base directory
def get_files(base):
    allfiles = os.listdir(base)
    file_names = []
    for _, filetext in enumerate(allfiles):
        if not filetext.startswith("."):
            if filetext not in ('boot_out.txt', 'System Volume Information'):
                if filetext.endswith(".gif"):
                    file_names.append(filetext)
    return file_names

# ------------------ END OF SETUP --------------------

# print("Hello World!")

blink_speed = 0.5
green_led1_status = 0
initial_time = time.monotonic()
def green_led1_blink():
    global blink_speed, green_led1_status, initial_time
    current_time = time.monotonic()
    if current_time - initial_time > blink_speed:
        initial_time = current_time
        green_led1_status = not green_led1_status
        green_led1.value = green_led1_status
        red_led2.value = not green_led1_status
    #print(current_time," ",initial_time," ",green_led1_status)


def custom_wheel(pos):
    # Input a value 0 to 255 to get a color value.
    # The colours are a transition r - g - b - back to r.
    if pos < 0 or pos > 255:
        return 0, 0, 0
    if pos < 85:
        return int(255 - pos*3), int(pos*3), 0
    if pos < 170:
        pos -= 85
        return 0, int(255 - pos*3), int(pos*3)
    pos -= 170
    return int(pos * 3), 0, int(255 - (pos*3))

def custom_wheel2(pos,max_brightness=255):
    # Input a value 0 to 255 to get a color value.
    # The colours are a transition r - g - b - back to r.
    # Added max_brightness
    const_transition1 = (max_brightness/3)
    const_transition2 = (2*max_brightness/3)
    if pos < 0 or pos > max_brightness:
        return 0, 0, 0
    if pos < const_transition1:
        return int(max_brightness - pos*3), int(pos*3), 0
    if pos < const_transition2:
        pos -= const_transition1
        return 0, int(max_brightness - pos*3), int(pos*3)
    pos -= const_transition2
    return int(pos * 3), 0, int(max_brightness - (pos*3))


def generate_name_screen(fname, lname, text_title, text_organization, logo_file="Full Logo 2027 Shine 320x100.bmp"):
    screenvar = displayio.Group()
    # f = open(logo_file, "rb")
    # pic = displayio.OnDiskBitmap(f)
    pic = displayio.OnDiskBitmap(logo_file)
    # Create a Tilegrid with the bitmap and put in the displayio group
    # CircuitPython 6 & 7 compatible
    t = displayio.TileGrid(pic, pixel_shader=getattr(pic, "pixel_shader", displayio.ColorConverter()))

    # CircuitPython 7 compatible only
    # t = displayio.TileGrid(pic, pixel_shader=pic.pixel_shader)
    screenvar.append(t)

    # add text - name
    # above bitmap is 320x100 on a 320x240 display
    text_name = fname + " " + lname
    # self-centering and scalar selection
    text_name_scale = 3
    text_name_size = len(text_name)
    text_name_xpixels = text_name_scale * text_name_size * FONT_X_SIZE    # total pixel width of the string
    if text_name_xpixels < DISPLAY_WIDTH:
        x_off_center_calc = int((DISPLAY_WIDTH/2) - (text_name_xpixels/2))
        text_group_name = displayio.Group(scale=text_name_scale, x=x_off_center_calc, y=130)
        text_area_name = label.Label(font, text=text_name, color=color)
        text_group_name.append(text_area_name) # subgroup for text scaling
        screenvar.append(text_group_name)
    else:
        # Maybe make into 2 lines, large first name and smaller last name
        # First name
        text_name = first_name
        text_name_scale = 3
        text_name_size = len(text_name)
        text_name_xpixels = text_name_scale * text_name_size * FONT_X_SIZE    # total pixel width of the string
        x_off_center_calc = int((DISPLAY_WIDTH/2) - (text_name_xpixels/2))
        text_group_name = displayio.Group(scale=text_name_scale, x=x_off_center_calc, y=130)
        text_area_name = label.Label(font, text=text_name, color=color)
        text_group_name.append(text_area_name) # subgroup for text scaling
        screenvar.append(text_group_name)

        # Last name
        y_off_calc = text_name_scale * FONT_Y_SIZE
        text_name = last_name
        text_name_scale = 2
        text_name_size = len(text_name)
        text_name_xpixels = text_name_scale * text_name_size * FONT_X_SIZE    # total pixel width of the string
        x_off_center_calc = int((DISPLAY_WIDTH/2) - (text_name_xpixels/2))
        text_group_name = displayio.Group(scale=text_name_scale, x=x_off_center_calc, y=(130 + y_off_calc))
        text_area_name = label.Label(font, text=text_name, color=color)
        text_group_name.append(text_area_name) # subgroup for text scaling
        screenvar.append(text_group_name)


    # add text - title
    if len(text_title) > 0:
        text_title_scale = 2 if len(text_organization) > 0 else 3
        text_title_size = len(text_title)
        text_title_xpixels = text_title_scale * text_title_size * FONT_X_SIZE    # total pixel width of the string
        x_off_center_calc = int((DISPLAY_WIDTH/2) - (text_title_xpixels/2))
        text_group_title = displayio.Group(scale=text_title_scale, x=x_off_center_calc, y=185)
        text_area_title = label.Label(font, text=text_title, color=color)
        text_group_title.append(text_area_title) # subgroup for text scaling
        screenvar.append(text_group_title)

    # add text - organization
    if len(text_organization) > 0:
        text_organization_scale = 2 if len(text_title) > 0 else 3
        text_organization_size = len(text_organization)
        text_organization_xpixels = text_organization_scale * text_organization_size * FONT_X_SIZE    # total pixel width of the string
        x_off_center_calc = int((DISPLAY_WIDTH/2) - (text_organization_xpixels/2))
        text_group_organization = displayio.Group(scale=text_organization_scale, x=x_off_center_calc, y=215)
        text_area_organization = label.Label(font, text=text_organization, color=color)
        text_group_organization.append(text_area_organization) # subgroup for text scaling
        screenvar.append(text_group_organization)
    return screenvar


COL_OFFSET = 0
ROW_OFFSET = 30
def img_qr_func(img_file, img_size_x, img_size_y, img_caption):
    screenvar = displayio.Group()

    # Set black background to clear screen
    bg_gif = displayio.Bitmap(320,240,1)
    bg_black = displayio.Palette(1)
    bg_black[0] = color_black
    bg_sprite = displayio.TileGrid(bg_gif,pixel_shader=bg_black,x=0,y=0)
    screenvar.append(bg_sprite)

    # Add image
    x_off_center_calc = int((DISPLAY_WIDTH/2) - (img_size_x/2))
    # f = open(img_file, "rb")
    # pic = displayio.OnDiskBitmap(f)
    pic = displayio.OnDiskBitmap(img_file)
    # Create a Tilegrid with the bitmap and put in the displayio group
    # CircuitPython 6 & 7 compatible
    t = displayio.TileGrid(pic, pixel_shader=getattr(pic, "pixel_shader", displayio.ColorConverter()), x=x_off_center_calc, y=0)

    # CircuitPython 7 compatible only
    # t = displayio.TileGrid(pic, pixel_shader=pic.pixel_shader)
    screenvar.append(t)

    # Add caption
    # add text - img caption
    if len(img_caption) > 0:
        img_caption_scale = 2 if len(img_caption) < 26 else 1
        img_caption_size = len(img_caption)
        img_caption_xpixels = img_caption_scale * img_caption_size * FONT_X_SIZE    # total pixel width of the string
        x_off_center_calc = int((DISPLAY_WIDTH/2) - (img_caption_xpixels/2))
        y_off_calc = int(img_size_y+(FONT_Y_SIZE*img_caption_scale))
        text_group_img_caption = displayio.Group(scale=img_caption_scale, x=x_off_center_calc, y=y_off_calc)
        text_area_img_caption = label.Label(font, text=img_caption, color=color)
        text_group_img_caption.append(text_area_img_caption) # subgroup for text scaling
        screenvar.append(text_group_img_caption)
    img_caption

    return screenvar

#--- Strings to Mini QR on-board ---
def make_qr_bitmap(qr_matrix, border=2):
    """Convert a miniqr matrix into a 1-bit displayio.Bitmap with a border."""
    width = qr_matrix.width + border * 2
    height = qr_matrix.height + border * 2
    bitmap = displayio.Bitmap(width, height, 2)

    # Fill background with palette index 0 (White)
    bitmap.fill(0)

    # Set QR modules to palette index 1 (Black)
    for y in range(qr_matrix.height):
        for x in range(qr_matrix.width):
            if qr_matrix[x, y]:
                bitmap[x + border, y + border] = 1

    return bitmap

# 1. Generate the QR code
#qr = adafruit_miniqr.QRCode(qr_type=3, error_correct=adafruit_miniqr.L)
#qr.add_data(b"https://www.ieee-risingstars.org")
#qr.make()

# 2. Create the bitmap and high-contrast palette
#qr_bitmap = make_qr_bitmap(qr.matrix, border=2)
#palette = displayio.Palette(2)
#palette[0] = 0xFFFFFF  # White background
#palette[1] = 0x000000  # Black QR modules

# 3. Scale to fit the screen and center it
#qrdisplay = board.DISPLAY
#scale = min(qrdisplay.width // qr_bitmap.width, qrdisplay.height // qr_bitmap.height)

#qr_group = displayio.Group(scale=scale)
#qr_tilegrid = displayio.TileGrid(qr_bitmap, pixel_shader=palette)
#qr_group.append(qr_tilegrid)

# Center the scaled QR code on the display
#qr_group.x = (display.width - qr_bitmap.width * scale) // 2
#qr_group.y = (display.height - qr_bitmap.height * scale) // 2

# 4. Show on screen
#root_group = displayio.Group()
#root_group.append(qr_group)
#qrdisplay.root_group = root_group

def img_text_to_qr_func(text_to_qr, img_size_x, img_size_y, img_caption):
    screenvar = displayio.Group()

    # 1. Generate the QR code
    qr = adafruit_miniqr.QRCode(qr_type=3, error_correct=adafruit_miniqr.L)
    #qr.add_data(b"https://www.ieee-risingstars.org")
    qr.add_data(text_to_qr.encode("utf-8"))
    qr.make()

    # 2. Create the bitmap and high-contrast palette
    qr_bitmap = make_qr_bitmap(qr.matrix, border=2)
    palette = displayio.Palette(2)
    palette[0] = 0xFFFFFF  # White background
    palette[1] = 0x000000  # Black QR modules

    # 3. Scale to fit the screen and center it
    #qrdisplay = board.DISPLAY
    #scale = min(DISPLAY_WIDTH // qr_bitmap.width, DISPLAY_HEIGHT // qr_bitmap.height)
    scale = min(img_size_x // qr_bitmap.width, img_size_y // qr_bitmap.height)

    qr_group = displayio.Group(scale=scale)
    qr_tilegrid = displayio.TileGrid(qr_bitmap, pixel_shader=palette)
    qr_group.append(qr_tilegrid)

    # Center the scaled QR code on the display
    qr_group.x = (display.width - qr_bitmap.width * scale) // 2
    #qr_group.y = (display.height - qr_bitmap.height * scale) // 2
    qr_group.y = 0

    # 4. Show on screen
    #root_group = displayio.Group()
    #root_group.append(qr_group)
    #qrdisplay.root_group = root_group
    screenvar.append(qr_group)

    # Add caption
    # add text - img caption
    if len(img_caption) > 0:
        img_caption_scale = 2 if len(img_caption) < 26 else 1
        img_caption_size = len(img_caption)
        img_caption_xpixels = img_caption_scale * img_caption_size * FONT_X_SIZE    # total pixel width of the string
        x_off_center_calc = int((DISPLAY_WIDTH/2) - (img_caption_xpixels/2))
        y_off_calc = int(img_size_y+(FONT_Y_SIZE*img_caption_scale))
        text_group_img_caption = displayio.Group(scale=img_caption_scale, x=x_off_center_calc, y=y_off_calc)
        text_area_img_caption = label.Label(font, text=img_caption, color=color)
        text_group_img_caption.append(text_area_img_caption) # subgroup for text scaling
        screenvar.append(text_group_img_caption)
    img_caption

    return screenvar
#------

class Screen:
    """Override the hooks your screen needs; keep each hook non-blocking."""

    def enter(self, now):
        pass

    def handle_event(self, button, event, now):
        pass

    def update(self, now):
        pass

    def exit(self):
        pass


def show_group(group):
    display.root_group = group
    display.refresh()


def text_label(text, x, y, scale=1):
    return label.Label(font, text=text, color=color, x=x, y=y, scale=scale)


def update_text(item, text):
    if item.text != text:
        item.text = text


class StaticScreen(Screen):
    def __init__(self, group):
        self.group = group

    def enter(self, now):
        show_group(self.group)


class MenuScreen(Screen):
    def __init__(self, navigation, titles):
        self.navigation = navigation
        self.titles = titles

    def enter(self, now):
        self.group = displayio.Group()
        heading = text_label("MENU", 136, 20, 2)
        heading.color = 0x3399FF
        self.group.append(heading)
        positions = {1: (3, 65), 2: (3, 175), 3: (258, 65), 4: (258, 175)}
        for action, button in self.navigation.bindings.items():
            x, y = positions[button]
            self.group.append(text_label(action.upper(), x, y))
            if action == "back":
                self.group.append(text_label("(hold)", x, y + 13))
        self.rows = []
        for row in range(min(5, len(self.titles))):
            item = text_label("", 80, 65 + row * 28, 2)
            self.rows.append(item)
            self.group.append(item)
        self.group.append(text_label("(hold) BACK on some screens", 3, 220))
        self.counter = text_label("", 0, 220)
        self.group.append(self.counter)
        self.last_selected = -1
        self.update(now)
        show_group(self.group)

    def update(self, now):
        selected = self.navigation.selected
        if selected == self.last_selected:
            return
        self.last_selected = selected
        start = max(0, min(selected - 2, len(self.titles) - len(self.rows)))
        for row, item in enumerate(self.rows):
            index = start + row
            prefix = "> " if index == selected else "  "
            item.text = prefix + self.titles[index]
        counter_text = "{}/{}".format(selected + 1, len(self.titles))
        self.counter.text = counter_text
        self.counter.x = DISPLAY_WIDTH - 2 - len(counter_text) * FONT_X_SIZE

    def exit(self):
        self.rows = None
        self.counter = None
        self.group = None


class GifScreen(Screen):
    def enter(self, now):
        self.gif = None
        self.previous_auto_refresh = display.auto_refresh
        files = get_files("/")
        if not files:
            group = displayio.Group()
            group.append(text_label("No GIF files found", 45, 100, 2))
            group.append(text_label("Press Back for menu", 55, 140))
            show_group(group)
            return
        show_group(displayio.Group())
        self.gif = gifio.OnDiskGif(files[0])
        display.auto_refresh = False
        self.next_frame_at = now

    def update(self, now):
        if self.gif is None or now < self.next_frame_at:
            return
        delay = self.gif.next_frame()
        display_bus.send(42, struct.pack(">hh", COL_OFFSET, self.gif.bitmap.width - 1 + COL_OFFSET))
        display_bus.send(43, struct.pack(">hh", ROW_OFFSET, self.gif.bitmap.height - 1 + ROW_OFFSET))
        display_bus.send(44, self.gif.bitmap)
        self.next_frame_at = time.monotonic() + max(0.01, delay)

    def exit(self):
        if self.gif is not None:
            self.gif.deinit()
            self.gif = None
            display.auto_refresh = self.previous_auto_refresh


class HardwareScreen(Screen):
    def __init__(self, buttons):
        self.buttons = buttons

    def enter(self, now):
        self.test = HardwareTest()
        self.group = displayio.Group()
        self.group.append(text_label("HARDWARE TEST", 8, 20, 2))
        self.button_text = text_label("", 8, 55)
        self.led_text = text_label("", 8, 80)
        self.rgb_text = text_label("", 8, 105)
        self.hold_text = text_label("", 8, 200)
        self.group.append(self.button_text)
        self.group.append(self.led_text)
        self.group.append(self.rgb_text)
        self.group.append(text_label("B1 rainbow | B2 green", 8, 145))
        self.group.append(text_label("B3 red     | B4 blue", 8, 165))
        self.group.append(self.hold_text)
        show_group(self.group)

    def handle_event(self, button, event, now):
        self.test.handle(button, event)

    def update(self, now):
        pressed = self.buttons.pressed
        wheel = int(now * 10) % 17
        rgb, mode = self.test.rgb(pressed, custom_wheel2(wheel, 16), 16)
        rgb_led.color = rgb
        button_text = "BUTTONS: " + " ".join(
            "{}:{}".format(button, "DOWN" if pressed[button] else "UP")
            for button in (1, 2, 3, 4)
        )
        led_text = "LED1 GREEN: {}  LED2 RED: {}".format(
            "ON" if green_led1.value else "OFF",
            "ON" if red_led2.value else "OFF",
        )
        rgb_text = "RGB: {} {}".format(mode.upper(), rgb)
        back = BUTTON_BINDINGS["back"]
        held = min(BUTTON_HOLD_SECONDS, now - self.buttons.pressed_at[back]) if pressed[back] else 0
        hold_text = "Hold B{} for menu: {:.1f}/{:.1f}s".format(
            back, held, BUTTON_HOLD_SECONDS
        )
        update_text(self.button_text, button_text)
        update_text(self.led_text, led_text)
        update_text(self.rgb_text, rgb_text)
        update_text(self.hold_text, hold_text)

    def exit(self):
        self.group = None
        self.button_text = None
        self.led_text = None
        self.rgb_text = None
        self.hold_text = None


class ExampleScreen(Screen):
    """A small starting point for a custom screen."""

    def enter(self, now):
        self.group = displayio.Group()
        self.group.append(text_label("Hello, badge!", 40, 90, 2))
        self.group.append(text_label("Edit ExampleScreen in code.py", 32, 130))
        self.group.append(text_label("Press Back for menu", 56, 160))
        show_group(self.group)

    def exit(self):
        self.group = None


GAME_LOGO = "risingstars_logo_globe_48px.bmp"


def game_shape():
    bitmap = displayio.Bitmap(48, 48, 2)
    palette = displayio.Palette(2)
    palette.make_transparent(0)
    palette[1] = 0x33CCFF
    for y in range(48):
        for x in range(48):
            if (x - 24) ** 2 + (y - 24) ** 2 < 23 ** 2:
                bitmap[x, y] = 1
    return bitmap, palette


class GameScreen(Screen):
    def __init__(self, kind, buttons):
        self.kind = kind
        self.buttons = buttons
        self.best_scores = [None, None, None]

    def enter(self, now):
        self.difficulty = 0
        self.style = 0
        self.game = None
        self.bitmap = None
        self.sprite = None
        self.obstacle_sprites = None
        self.show_setup("difficulty")

    def show_setup(self, phase):
        self.phase = phase
        self.group = displayio.Group()
        self.group.append(text_label(self.kind.upper(), 16, 25, 2))
        heading = "Difficulty" if phase == "difficulty" else "Appearance"
        self.group.append(text_label(heading, 32, 75, 2))
        self.choice_text = text_label("", 55, 120, 2)
        self.group.append(self.choice_text)
        self.group.append(text_label(
            "B{}/B{} change  B{} select".format(
                BUTTON_BINDINGS["up"], BUTTON_BINDINGS["down"], BUTTON_BINDINGS["select"]
            ), 12, 180
        ))
        self.group.append(text_label("Hold B{}: menu".format(BUTTON_BINDINGS["back"]), 12, 220))
        self.update_choice()
        show_group(self.group)

    def update_choice(self):
        if self.phase == "difficulty":
            self.choice_text.text = "< {} >".format(DIFFICULTIES[self.difficulty])
        else:
            self.choice_text.text = "< {} >".format(("Shapes", "Logo")[self.style])

    def start_game(self, now):
        if self.style == 0:
            bitmap, palette = game_shape()
        else:
            try:
                bitmap = displayio.OnDiskBitmap(GAME_LOGO)
                palette = bitmap.pixel_shader
                if not isinstance(palette, displayio.Palette):
                    raise ValueError("Game logo must be an indexed bitmap")
                if bitmap.width != 48 or bitmap.height != 48:
                    raise ValueError("Game logo must be 48x48 pixels")
                palette.make_transparent(0)
            except (OSError, ValueError) as error:
                print("Game logo unavailable:", error)
                self.phase = "error"
                self.group = displayio.Group()
                self.group.append(text_label("Logo unavailable", 25, 70, 2))
                self.group.append(text_label("Check " + GAME_LOGO, 8, 110))
                self.group.append(text_label("B{}: setup  Hold B{}: menu".format(
                    BUTTON_BINDINGS["back"], BUTTON_BINDINGS["back"]
                ), 8, 210))
                show_group(self.group)
                return

        self.bitmap = bitmap
        self.game = (ReactionGame(self.difficulty, random.random) if self.kind == "Reaction"
                     else DodgeGame(self.difficulty, random.random))
        self.phase = "play"
        self.group = displayio.Group()
        if self.kind == "Reaction":
            self.group.append(text_label("REACTION", 10, 20, 2))
            self.hud = text_label("", 190, 20)
            self.status = text_label("", 28, 65, 2)
            self.detail = text_label("", 16, 180)
            self.sprite = displayio.TileGrid(bitmap, pixel_shader=palette, x=136, y=95)
            self.sprite.hidden = True
            self.group.append(self.sprite)
            footer = "B{}: react  Hold B{}: menu".format(
                BUTTON_BINDINGS["select"], BUTTON_BINDINGS["back"]
            )
        else:
            self.hud = text_label("", 8, 18)
            self.status = text_label("", 45, 70, 2)
            self.detail = text_label("", 8, 205)
            obstacle_bitmap = displayio.Bitmap(OBSTACLE_SIZE, OBSTACLE_SIZE, 1)
            obstacle_palette = displayio.Palette(1)
            obstacle_palette[0] = 0xFF5533
            self.obstacle_sprites = []
            for _ in range(MAX_OBSTACLES):
                obstacle = displayio.TileGrid(obstacle_bitmap, pixel_shader=obstacle_palette)
                obstacle.hidden = True
                self.obstacle_sprites.append(obstacle)
                self.group.append(obstacle)
            self.sprite = displayio.TileGrid(bitmap, pixel_shader=palette, x=136, y=PLAYER_Y)
            self.group.append(self.sprite)
            footer = "B{}:left B{}:right Hold B{}:menu".format(
                BUTTON_BINDINGS["down"], BUTTON_BINDINGS["select"], BUTTON_BINDINGS["back"]
            )
        self.group.append(self.hud)
        self.group.append(self.status)
        self.group.append(self.detail)
        self.group.append(text_label(footer, 8, 230))
        show_group(self.group)

    def show_result(self):
        result = self.game.best if self.kind == "Reaction" else self.game.score
        best = self.best_scores[self.difficulty]
        if result is not None and (best is None or
                (result < best if self.kind == "Reaction" else result > best)):
            self.best_scores[self.difficulty] = result
            best = result
        self.phase = "result"
        self.group = displayio.Group()
        self.group.append(text_label("RESULT", 65, 28, 2))
        if self.kind == "Reaction":
            value = "No valid time" if result is None else "{:.0f} ms".format(result * 1000)
            best_text = "--" if best is None else "{:.0f} ms".format(best * 1000)
        else:
            value = "{} points".format(result)
            best_text = "{} points".format(best)
        self.group.append(text_label(value, 38, 78, 2))
        self.group.append(text_label("Best: " + best_text, 38, 125))
        self.group.append(text_label("B{}: replay  B{}: setup".format(
            BUTTON_BINDINGS["select"], BUTTON_BINDINGS["back"]
        ), 12, 180))
        self.group.append(text_label("Hold B{}: menu".format(BUTTON_BINDINGS["back"]), 12, 220))
        show_group(self.group)
        self.bitmap = None
        self.sprite = None
        self.obstacle_sprites = None

    def handle_event(self, button, event, now):
        if event == "short" and button == BUTTON_BINDINGS["back"]:
            if self.phase == "style":
                self.show_setup("difficulty")
            elif self.phase in ("error", "result"):
                self.show_setup("style")
        if event != "pressed":
            return
        if self.phase in ("difficulty", "style"):
            if button in (BUTTON_BINDINGS["up"], BUTTON_BINDINGS["down"]):
                step = -1 if button == BUTTON_BINDINGS["up"] else 1
                if self.phase == "difficulty":
                    self.difficulty = (self.difficulty + step) % len(DIFFICULTIES)
                else:
                    self.style = (self.style + step) % 2
                self.update_choice()
            elif button == BUTTON_BINDINGS["select"]:
                if self.phase == "difficulty":
                    self.show_setup("style")
                else:
                    self.start_game(now)
        elif self.phase == "play" and self.kind == "Reaction":
            if button == BUTTON_BINDINGS["select"]:
                self.game.press(now)
        elif self.phase == "result" and button == BUTTON_BINDINGS["select"]:
            self.start_game(now)

    def update(self, now):
        green = False
        red = False
        if self.phase == "play":
            if self.kind == "Reaction":
                self.game.update(now, self.buttons.pressed[BUTTON_BINDINGS["select"]])
                state = self.game.state
                attempt = self.game.attempts if state == "feedback" else self.game.attempts + 1
                update_text(self.hud, "Attempt {}/3".format(min(3, attempt)))
                messages = {"release": "RELEASE", "wait": "WAIT...", "go": "GO!",
                            "feedback": self.game.message, "result": ""}
                update_text(self.status, messages[state])
                if state == "feedback" and self.game.message == "GOOD":
                    detail = "{:.0f} ms".format(self.game.last_time * 1000)
                else:
                    detail = "Press when GO appears"
                update_text(self.detail, detail)
                self.sprite.hidden = state != "go"
                green = state == "go" or (state == "feedback" and self.game.message == "GOOD")
                red = state == "feedback" and self.game.message != "GOOD"
            else:
                self.game.update(now, self.buttons.pressed[BUTTON_BINDINGS["down"]],
                                 self.buttons.pressed[BUTTON_BINDINGS["select"]])
                update_text(self.hud, "Score: {}  Lives: {}  Time: {:02d}".format(
                    self.game.score, self.game.lives, int(self.game.remaining + 0.999)
                ))
                update_text(self.status, "RELEASE" if self.game.state == "release" else "")
                update_text(self.detail, "")
                self.sprite.x = int(self.game.player_x)
                for index, sprite in enumerate(self.obstacle_sprites):
                    obstacle = self.game.obstacles[index]
                    sprite.hidden = obstacle is None
                    if obstacle is not None:
                        sprite.x, sprite.y = int(obstacle[0]), int(obstacle[1])
                red = now < self.game.hit_until
                green = self.game.state == "play" and not red
            if self.game.state == "result":
                self.show_result()
        green_led1.value = green
        red_led2.value = red
        rgb_led.color = (16 if red else 0, 16 if green else 0, 0)

    def exit(self):
        self.group = None
        self.bitmap = None
        self.sprite = None
        self.obstacle_sprites = None
        self.game = None
        green_led1.value = green_led1_status
        red_led2.value = not green_led1_status


badge_screen = generate_name_screen(first_name, last_name, title, organization)
qr_screen1_string = qr_linkedin_url if qr_linkedin_url != '' else qr_email
qr_screen1 = img_text_to_qr_func(qr_screen1_string, 200, 200, qr_screen1_string)
qr_screen2_string = qr_first_name + ", " + qr_last_name
qr_screen2 = img_text_to_qr_func(qr_screen2_string, 200, 200, qr_screen2_string)

buttons = ButtonEvents(BUTTON_DEBOUNCE_SECONDS, BUTTON_HOLD_SECONDS)
# Add a screen ID, a short menu title, and its Screen instance here.
screen_entries = (
    ("badge", "Badge", StaticScreen(badge_screen)),
    ("contact_qr", "Contact QR", StaticScreen(qr_screen1)),
    ("name_qr", "Name QR", StaticScreen(qr_screen2)),
    ("gif", "GIF", GifScreen()),
    ("hardware", "Hardware", HardwareScreen(buttons)),
    ("example", "Example", ExampleScreen()),
    ("reaction", "Reaction", GameScreen("Reaction", buttons)),
    ("dodge", "Dodge", GameScreen("Dodge", buttons)),
)
navigation = Navigation(
    tuple(entry[0] for entry in screen_entries),
    BUTTON_BINDINGS,
    interactive_screens=("hardware", "reaction", "dodge"),
)
screens = {entry[0]: entry[2] for entry in screen_entries}
screens["menu"] = MenuScreen(navigation, tuple(entry[1] for entry in screen_entries))

now = time.monotonic()
screens[navigation.screen].enter(now)
while True:
    now = time.monotonic()
    readings = {
        1: not button_s1.value,
        2: not button_s2.value,
        3: not button_s3.value,
        4: not button_s4.value,
    }
    for button, event in buttons.update(readings, now):
        previous = navigation.screen
        if navigation.handle(button, event):
            screens[previous].exit()
            gc.collect()
            screens[navigation.screen].enter(now)
            gc.collect()
        else:
            screens[navigation.screen].handle_event(button, event, now)
    if navigation.screen not in ("reaction", "dodge"):
        green_led1_blink()
    if navigation.screen not in ("hardware", "reaction", "dodge"):
        rgb_led.color = custom_wheel2(int(now * 10) % 17, 16)
    screens[navigation.screen].update(now)
    time.sleep(0.02)
