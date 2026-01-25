# MODE_HEAT.py
# -*- coding: utf-8 -*-

"""
HEAT 모드:
- 버튼3(GPIO22)를 누르는 동안 온도 측정
- 떼면: 해당 방향(방위각) + 평균온도 기록
- LCD에 나침반 + 기록 표시

※ DEBUG_NO_SENSORS = True 이면
  센서 안 읽고 그냥 화면만 그려서
  LCD 동작 여부부터 확인하는 용도.
"""

import time
import math

import board
import busio
import digitalio

import qmc5883l
import adafruit_mlx90640

from PIL import Image, ImageDraw, ImageFont
import st7735


DEBUG_NO_SENSORS = True


BUTTON3_PIN = 22
button3 = digitalio.DigitalInOut(getattr(board, f"D{BUTTON3_PIN}"))
button3.direction = digitalio.Direction.INPUT
button3.pull = digitalio.Pull.UP

raw_readings = []         
history_records = []       
was_button_pressed = False
last_avg_temp = None       


i2c = busio.I2C(board.SCL, board.SDA)


try:
    mag = qmc5883l.QMC5883L(i2c)
    print("[MODE_HEAT] QMC5883L detected.")
except Exception as e:
    print("[MODE_HEAT] WARN: QMC5883L init failed:", e)
    mag = None

try:
    mlx = adafruit_mlx90640.MLX90640(i2c)
    mlx.refresh_rate = adafruit_mlx90640.RefreshRate.REFRESH_4_HZ
    print("[MODE_HEAT] MLX90640 detected.")
except Exception as e:
    print("[MODE_HEAT] WARN: MLX90640 init failed:", e)
    mlx = None


def get_heading_deg():
    """자력계에서 방위각(0~360도)을 계산. 실패 시 0도 반환."""
    if DEBUG_NO_SENSORS or mag is None:
        return 0.0

    try:
        x, y, z = mag.magnetic
        angle_rad = math.atan2(y, x)
        angle_deg = math.degrees(angle_rad)
        heading = (angle_deg + 90.0) % 360.0  # 동→북 기준 변경
        return heading
    except Exception as e:
        print("[MODE_HEAT] WARN: magnet read error:", e)
        return 0.0


def get_thermal_temp():
    if DEBUG_NO_SENSORS or mlx is None:
        return 28.0

    frame = [0.0] * 768  # 24x32 = 768 픽셀

    for _ in range(3):
        try:
            mlx.getFrame(frame)
            avg_temp = sum(frame) / len(frame)
            return avg_temp
        except Exception as e:
            print("[MODE_HEAT] WARN: MLX90640 read error:", e)
            time.sleep(0.05)

    return 28.0

spi_port = 0
spi_cs = 0
DC_PIN = 25
RST_PIN = 24
BL_PIN = 18

backlight = digitalio.DigitalInOut(getattr(board, f"D{BL_PIN}"))
backlight.direction = digitalio.Direction.OUTPUT
backlight.value = True

disp = st7735.ST7735(
    port=spi_port,
    cs=spi_cs,
    dc=DC_PIN,
    rst=RST_PIN,
    width=128,
    height=160,
    rotation=90,
    spi_speed_hz=40000000,
)
disp.begin()

WIDTH = disp.width
HEIGHT = disp.height

font_small = ImageFont.load_default()
font_big = ImageFont.load_default()
font_record = ImageFont.load_default()

def draw_compass(heading_deg, history_records, last_avg_temp):
    img = Image.new("RGB", (WIDTH, HEIGHT), (230, 230, 230))
    draw = ImageDraw.Draw(img)

    # 상단 타이틀
    title = "HEAT MODE"
    bbox_t = draw.textbbox((0, 0), title, font=font_big)
    tw_t = bbox_t[2] - bbox_t[0]
    draw.text(((WIDTH - tw_t) / 2, 2), title, font=font_big, fill=(0, 0, 0))

    # 중간 나침반
    cx = WIDTH // 2
    cy = HEIGHT // 2 + 5
    scale = 0.60
    radius = int((min(WIDTH, HEIGHT) // 2) * scale)

    draw.ellipse(
        (cx - radius, cy - radius, cx + radius, cy + radius),
        outline=(80, 80, 80),
        width=2,
    )

    label_offset = radius + 8
    draw.text((cx - 3, cy - label_offset), "N", font=font_small, fill=(200, 0, 0))
    draw.text((cx - 3, cy + label_offset - 10), "S", font=font_small, fill=(0, 0, 0))
    draw.text((cx - label_offset, cy - 4), "W", font=font_small, fill=(0, 0, 0))
    draw.text((cx + label_offset - 10, cy - 4), "E", font=font_small, fill=(0, 0, 0))

    angle_screen = math.radians(-heading_deg + 90.0)
    arrow_len = radius - 10
    x2 = cx + arrow_len * math.cos(angle_screen)
    y2 = cy - arrow_len * math.sin(angle_screen)

    draw.line((cx, cy, x2, y2), fill=(0, 150, 0), width=4)
    draw.ellipse((x2 - 3, y2 - 3, x2 + 3, y2 + 3), fill=(0, 150, 0))

    for record in history_records:
        rec_heading = record["heading"]
        rec_avg = record["avg"]

        rec_ang = math.radians(-rec_heading + 90.0)

        marker_len = radius + 2
        mx = cx + marker_len * math.cos(rec_ang)
        my = cy - marker_len * math.sin(rec_ang)

        rec_text = f"{rec_avg:.1f}C"

        bbox = draw.textbbox((0, 0), rec_text, font=font_record)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]

        text_len = radius + 12
        tx = cx + text_len * math.cos(rec_ang)
        ty = cy - text_len * math.sin(rec_ang)

        draw.ellipse((mx - 2, my - 2, mx + 2, my + 2), fill=(255, 255, 255))
        draw.text((tx - tw / 2, ty - th / 2), rec_text,
                  font=font_record, fill=(0, 0, 0))

    if last_avg_temp is not None:
        avg_text = f"AVG {last_avg_temp:.1f}C"
    else:
        avg_text = "AVG --.-C"

    bbox = draw.textbbox((0, 0), avg_text, font=font_small)
    tw = bbox[2] - bbox[0]

    draw.text(((WIDTH - tw) / 2, HEIGHT - 16),
              avg_text, font=font_small, fill=(0, 0, 0))

    disp.display(img)

def step_mode_heat():
    global was_button_pressed, raw_readings, last_avg_temp

    # 1) 방위각
    heading = get_heading_deg()

    # 2) 버튼3 상태
    is_pressed = not button3.value  # 풀업: 눌리면 False → not → True

    if is_pressed:
        temp = get_thermal_temp()
        raw_readings.append(temp)
        if raw_readings:
            last_avg_temp = sum(raw_readings) / len(raw_readings)

    elif was_button_pressed and not is_pressed:
        if raw_readings:
            avg_temp = sum(raw_readings) / len(raw_readings)
            last_avg_temp = avg_temp
            history_records.append(
                {"avg": avg_temp, "heading": heading}
            )
            print(
                f"[MODE_HEAT] SAVE: {avg_temp:.1f}C @ {heading:.1f}deg "
                f"({len(raw_readings)} samples)"
            )
            raw_readings.clear()
        else:
            print("[MODE_HEAT] WARN: Button3 press too short, no data.")

    draw_compass(
        heading_deg=heading,
        history_records=history_records,
        last_avg_temp=last_avg_temp,
    )

    was_button_pressed = is_pressed
