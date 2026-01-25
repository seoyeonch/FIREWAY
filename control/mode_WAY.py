# MODE_WAY.py
# -*- coding: utf-8 -*-

"""
mode_way: 여러 방향의 온도/CO/압력 평균을 측정해서
          경로별 평균값 리스트를 확인하는 모드.

- FIREWAY에서 하는 일:
  - 버튼2 한 번 누르면: MODE_WAY 진입 + mode_way.reset_mode_way() 호출
  - MODE_WAY인 동안: 매 프레임마다 mode_way.step_mode_way() 호출
  - 버튼2 다시 누르면:
      paths = mode_way.finish_mode_way()
      (paths를 메인에서 비교 후 결과 제시)

- 이 모듈 안에서 하는 일:
  - 버튼3(GPIO22)을 누르는 동안: 온도/CO/압력 샘플 모으기
  - 버튼3을 떼는 순간: 한 경로 후보로 평균 내어 paths에 추가
"""

import time

import board
import busio
import digitalio

try:
    from adafruit_ads1x15.ads1115 import ADS1115
    from adafruit_ads1x15.analog_in import AnalogIn
except ImportError:
    ADS1115 = None
    AnalogIn = None
    print("[MODE_WAY] WARN: adafruit_ads1x15 라이브러리 없음 (CO는 0으로 고정됨)")

try:
    import adafruit_bmp280
except ImportError:
    adafruit_bmp280 = None
    print("[MODE_WAY] WARN: adafruit_bmp280 라이브러리 없음 (압력은 1013.0으로 고정됨)")

BUTTON3_PIN = 22
button3 = digitalio.DigitalInOut(getattr(board, f"D{BUTTON3_PIN}"))
button3.direction = digitalio.Direction.INPUT
button3.pull = digitalio.Pull.UP  

was_button3_pressed = False  
current_samples = []         
paths = []                   

measurement_index = 1        
last_message = ""            


i2c = busio.I2C(board.SCL, board.SDA)

# --- BMP280 (대기압) ---
if adafruit_bmp280 is not None:
    try:
        bmp280 = adafruit_bmp280.Adafruit_BMP280_I2C(i2c, address=0x76)
        print("[MODE_WAY] INFO: BMP280 detected.")
    except Exception as e:
        print(f"[MODE_WAY] WARN: BMP280 init failed: {e}")
        bmp280 = None
else:
    bmp280 = None

# --- ADS1115 + GSAT11 (CO용) ---
if ADS1115 is not None and AnalogIn is not None:
    try:
        ads = ADS1115(i2c)
        ads.gain = 1
        chan_gsat = AnalogIn(ads, 0)   
        print("[MODE_WAY] INFO: ADS1115 detected for GSAT11.")
    except Exception as e:
        print(f"[MODE_WAY] WARN: ADS1115 init failed: {e}")
        ads = None
        chan_gsat = None
else:
    ads = None
    chan_gsat = None

def read_temp_mean():
    return 28.0

GSAT_OFFSET = -3.42

def calc_gsat_ppm(v_corr):
    ppm_val = 27.029 - (120.926 * v_corr) + (189.815 * (v_corr ** 2))
    return max(0.0, ppm_val)

BASE_PPM = calc_gsat_ppm(1.0)

def read_co_ppm():
    if chan_gsat is None:
        return 0.0

    try:
        v_adc = chan_gsat.voltage      # 0~3.3V
    except Exception as e:
        print(f"[MODE_WAY] WARN: ADS1115 read error: {e}")
        return 0.0

    v_mod = v_adc * 1.5            # 10k:20k 분압 복원 → 모듈 Vout(0~5V)
    v_corr = v_mod + GSAT_OFFSET   # GSAT_OFFSET 적용

    if v_corr < 0:
        v_corr = 0.0

    current_ppm_raw = calc_gsat_ppm(v_corr)
    approx_ppm = current_ppm_raw - BASE_PPM
    if approx_ppm < 0:
        approx_ppm = 0.0

    return approx_ppm

def read_pressure_hpa():
    if bmp280 is None:
        return 1013.0

    try:
        pressure = bmp280.pressure
        return float(pressure)
    except Exception as e:
        print(f"[MODE_WAY] WARN: BMP280 read error: {e}")
        return 1013.0


# =========================
# 3. 모드 제어 함수들 (FIREWAY에서 호출)
# =========================

def reset_mode_way():
    global was_button3_pressed, current_samples, paths
    global measurement_index, last_message

    was_button3_pressed = False
    current_samples = []
    paths = []
    measurement_index = 1
    last_message = "READY. BTN3 누르기."

    print("[MODE_WAY] reset_mode_way(): ready.")
    print("[MODE_WAY] BTN3(GPIO22)를 누르고 있는 동안 샘플링, 떼면 PATH 저장")


def step_mode_way():
    global was_button3_pressed, current_samples, paths
    global measurement_index, last_message

    is_pressed = not button3.value 

    if is_pressed and (not was_button3_pressed):
        # 새로운 경로 측정 시작
        current_samples = []
        last_message = f"PATH {measurement_index}: measuring..."
        print(f"[MODE_WAY] Start measuring PATH {measurement_index}")

    if is_pressed:
        temp = read_temp_mean()
        co = read_co_ppm()
        press = read_pressure_hpa()

        sample = {
            "temp": temp,
            "co": co,
            "press": press,
        }
        current_samples.append(sample)

    if (not is_pressed) and was_button3_pressed:
        if current_samples:
            n = len(current_samples)
            avg_temp = sum(s["temp"] for s in current_samples) / n
            avg_co = sum(s["co"] for s in current_samples) / n
            avg_press = sum(s["press"] for s in current_samples) / n

            path = {
                "id": measurement_index,
                "temp_mean": avg_temp,
                "co_mean": avg_co,
                "press_mean": avg_press,
            }
            paths.append(path)

            last_message = f"Saved PATH {measurement_index} (N={n})"
            print(
                f"[MODE_WAY SAVE] PATH {path['id']}: "
                f"T={avg_temp:.1f}C, CO={avg_co:.0f}ppm, "
                f"P={avg_press:.1f}hPa (N={n})"
            )

            measurement_index += 1
        else:
            last_message = "BTN3 too short, no data."
            print("[MODE_WAY WARN] Button3 press too short, no data collected.")

        current_samples = []

    was_button3_pressed = is_pressed


def finish_mode_way():
    """
    메인에서 버튼2를 다시 눌러 mode_way를 끝낼 때 호출.
    - 지금까지 측정된 paths를 그대로 반환.
    - 비교/최적 경로 선택은 메인 코드(FIREWAY)에서 처리.
    """
    global paths

    if not paths:
        print("[MODE_WAY] No paths measured.")
        return []

    print("[MODE_WAY] Measured paths:")
    for p in paths:
        print(
            f"  PATH {p['id']}: "
            f"T={p['temp_mean']:.1f}C, "
            f"CO={p['co_mean']:.0f}ppm, "
            f"P={p['press_mean']:.1f}hPa"
        )

    return paths
 
