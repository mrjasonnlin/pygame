import tkinter as tk
from pyfirmata import Arduino, util
import pyfirmata
from pyfirmata import SERVO
from time import sleep


# ===== 啟動模式選擇 =====
# 1 = 原程式（連接 Arduino 實體板執行）
# 2 = 動畫模擬（在麵包板畫面上模擬執行結果，不需 Arduino）
import tkinter as _tk
from tkinter import messagebox as _mb

def _choose_mode():
    root = _tk.Tk(); root.withdraw()
    ans = _mb.askquestion("2LED 啟動模式",
        "選擇執行方式：\n\n是 = 1. 原程式（連接 Arduino）\n否 = 2. 動畫模擬（麵包板模擬）")
    root.destroy()
    return 1 if ans == "yes" else 2

MODE = _choose_mode()

if MODE == 2:
    # ---------- 麵包板動畫模擬 ----------
    import math
    win = _tk.Tk()
    win.title("2LED 麵包板動畫模擬")
    win.configure(background="#f5f0e6")
    cv = _tk.Canvas(win, width=720, height=460, bg="#fdf6d8", highlightthickness=0)
    cv.pack(padx=10, pady=10)
    # 麵包板孔洞
    for r in range(14):
        for col in range(34):
            x, y = 30 + col * 20, 30 + r * 20
            cv.create_oval(x-3, y-3, x+3, y+3, fill="#d8cfae", outline="")
    cv.create_text(360, 18, text="麵包板模擬（不需連接 Arduino）", font=("Arial", 13, "bold"))
    # 元件
    led = cv.create_oval(70, 60, 120, 110, fill="#999999", outline="#555555", width=2)
    cv.create_text(95, 125, text="LED (12)", font=("Arial", 10, "bold"))
    buz = cv.create_oval(180, 60, 230, 110, fill="#444444", outline="#222222", width=2)
    cv.create_text(205, 125, text="蜂鳴器 (3)", font=("Arial", 10, "bold"))
    servo_arm = cv.create_line(340, 110, 340, 45, fill="#cc0000", width=6)
    cv.create_oval(325, 95, 355, 125, fill="#333333")
    cv.create_text(340, 140, text="伺服馬達 (13)", font=("Arial", 10, "bold"))
    seg_text = cv.create_text(500, 90, text="8", font=("Courier", 64, "bold"), fill="#222222")
    cv.create_text(500, 140, text="74HC595 七段顯示", font=("Arial", 10, "bold"))
    step_leds = []
    colors = ["#2255ff", "#ff8800", "#22aa44", "#eeeeee"]
    labels = ["藍(8)", "橘(11)", "綠(9)", "白(10)"]
    for i in range(4):
        x = 600 + (i % 2) * 55; y = 60 + (i // 2) * 55
        step_leds.append(cv.create_oval(x, y, x+38, y+38, fill="#999999", outline="#555555", width=2))
        cv.create_text(x+19, y+48, text=labels[i], font=("Arial", 9))
    cv.create_text(627, 185, text="步進馬達", font=("Arial", 10, "bold"))

    # ----- 接線：Arduino 板與各元件連線 -----
    cv.create_rectangle(230, 360, 490, 440, fill="#00979d", outline="#006b70", width=2)
    cv.create_text(360, 382, text="Arduino Uno", font=("Arial", 12, "bold"), fill="white")
    cv.create_text(360, 405, text="D3  D5 D6 D7  D8 D9 D10 D11  D12  D13", font=("Arial", 9), fill="white")
    cv.create_text(360, 425, text="5V        GND", font=("Arial", 9, "bold"), fill="white")
    wires = [
        # (起點x,y, 終點x,y, 顏色, 標籤)
        (95, 110, 430, 405, "#ff2222", "D12"),
        (205, 110, 255, 405, "#ff8800", "D3"),
        (340, 125, 465, 405, "#9933ff", "D13"),
        (500, 125, 310, 405, "#228822", "D5/D6/D7"),
        (619, 98, 360, 405, "#2255ff", "D8"),
        (674, 98, 395, 405, "#cc6600", "D11"),
        (619, 153, 375, 405, "#22aa44", "D9"),
        (674, 153, 410, 405, "#888888", "D10"),
    ]
    for x1, y1, x2, y2, color, label in wires:
        mid_y = 300
        cv.create_line(x1, y1, x1, mid_y, x2, mid_y, x2, y2, fill=color, width=2, smooth=True)
        cv.create_text((x1 + x2) / 2, mid_y - 10, text=label, font=("Arial", 8, "bold"), fill=color)
    # 電源線
    cv.create_line(280, 425, 60, 425, 60, 300, fill="#ff0000", width=2)
    cv.create_text(52, 360, text="5V", font=("Arial", 9, "bold"), fill="#ff0000")
    cv.create_line(440, 425, 690, 425, 690, 300, fill="#000000", width=2)
    cv.create_text(695, 360, text="GND", font=("Arial", 9, "bold"), fill="#000000")
    status = cv.create_text(360, 330, text="點下方按鈕開始模擬", font=("Arial", 12, "bold"), fill="#333399")

    def set_status(t): cv.itemconfig(status, text=t)
    def led_on(on): cv.itemconfig(led, fill="#ff2222" if on else "#999999")
    def buz_on(on): cv.itemconfig(buz, fill="#ffcc00" if on else "#444444")

    def blink(times, interval, label):
        set_status(label)
        def step(n):
            if n >= times * 2:
                led_on(False); set_status("完成"); return
            led_on(n % 2 == 0)
            win.after(interval, step, n + 1)
        step(0)

    def beep_sim():
        set_status("蜂鳴器嗶嗶")
        def step(n):
            if n >= 4:
                buz_on(False); set_status("完成"); return
            buz_on(n % 2 == 0)
            win.after(500, step, n + 1)
        step(0)

    def servo_sim(max_angle, label):
        set_status(label)
        seq = list(range(0, max_angle + 1, 6)) + list(range(max_angle, -1, -6))
        seq = seq * 3
        def step(i):
            if i >= len(seq):
                set_status("完成"); beep_sim(); return
            a = math.radians(seq[i] - 90)
            cv.coords(servo_arm, 340, 110, 340 + 65 * math.cos(a), 110 + 65 * math.sin(a))
            win.after(30, step, i + 1)
        step(0)

    def seven_sim():
        set_status("74HC595 顯示 1-9,0")
        digits = "1234567890" * 3
        def step(i):
            if i >= len(digits):
                cv.itemconfig(seg_text, text="8", fill="#222222"); set_status("完成"); beep_sim(); return
            cv.itemconfig(seg_text, text=digits[i], fill="#ff2222")
            win.after(400, step, i + 1)
        step(0)

    def stepper_sim(reverse=False):
        set_status("步進馬達" + ("反轉" if reverse else "正轉"))
        order = [3, 2, 1, 0] if reverse else [0, 1, 2, 3]
        seq = order * 20
        def step(i):
            for j, item in enumerate(step_leds):
                cv.itemconfig(item, fill=colors[j] if j == seq[i % len(seq)] else "#999999")
            if i >= len(seq):
                for item in step_leds: cv.itemconfig(item, fill="#999999")
                set_status("完成"); beep_sim(); return
            win.after(60, step, i + 1)
        step(0)

    btns = [
        ("LED亮短", lambda: blink(1, 1000, "LED 亮 4 秒（模擬加速）")),
        ("LED亮長", lambda: blink(1, 2000, "LED 亮 10 秒（模擬加速）")),
        ("慢閃10次", lambda: blink(10, 800, "LED 慢閃")),
        ("快閃10次", lambda: blink(10, 400, "LED 快閃")),
        ("伺服180度", lambda: servo_sim(180, "伺服馬達 180 度來回 3 次")),
        ("伺服90度", lambda: servo_sim(90, "伺服馬達 90 度來回 3 次")),
        ("蜂鳴器", beep_sim),
        ("74HC595", seven_sim),
        ("步進正轉", lambda: stepper_sim(False)),
        ("步進反轉", lambda: stepper_sim(True)),
    ]
    frame = _tk.Frame(win, bg="#f5f0e6"); frame.pack(pady=6)
    for i, (label, cmd) in enumerate(btns):
        _tk.Button(frame, text=label, font=("Arial", 10, "bold"), bg="#89CFF0",
                   command=cmd).grid(row=i // 5, column=i % 5, padx=4, pady=4)
    win.mainloop()
    raise SystemExit

port = 'com4'
board = Arduino(port)  # pyfirmata.
sleep(5)
ledPin = board.get_pin('d:12:o')
beepPin = board.get_pin('d:3:o')
bigPin = board.get_pin('d:5:o')
pushPin = board.get_pin('d:6:o')
dataPin = board.get_pin('d:7:o')
ledPin8 = board.get_pin('d:8:o')  # blue ,tie in 5v gnd
ledPin9 = board.get_pin('d:9:o')  # green
ledPin10 = board.get_pin('d:10:o')  # white
ledPin11 = board.get_pin('d:11:o')  # orange
servopin = 13
board.digital[servopin].mode = SERVO
t = 10
temp = pyfirmata.util.Iterator(board)
temp.start()


top = tk.Tk()
top.title("Jason的ARDUINO實驗板")
top.minsize(200, 300)
top.resizable(True, True)
top.configure(background='#89CFF0')


def beep():
    for y in range(1, 3, 1):
        beepPin.write(1)
        sleep(y)
        beepPin.write(0)
        sleep(1)


def onStartButtonPress10():
    startButton.config(state=tk.DISABLED)
    ledPin.write(1)
    sleep(4)
    ledPin.write(0)
    startButton.config(state=tk.ACTIVE)


def onStartButtonPress20():
    startButton.config(state=tk.DISABLED)
    ledPin.write(1)
    sleep(10)
    ledPin.write(0)
    startButton.config(state=tk.ACTIVE)

def setBlinkslow():
    for y in range(0, 10, 1):
        ledPin.write(1)
        sleep(0.8)
        ledPin.write(0)
        sleep(0.8)
def setBlinkfast():
    for y in range(0, 10, 1):
        ledPin.write(1)
        sleep(0.4)
        ledPin.write(0)
        sleep(0.4)

def setBlinkfs():
    for y in range(1, 10, 1):
        ledPin.write(1)
        sleep(0.2)
        ledPin.write(0)
        sleep(0.2)

        ledPin.write(1)
        sleep(0.4)
        ledPin.write(0)
        sleep(0.4)

        beepPin.write(1)
        sleep(1)
        beepPin.write(0)
        sleep(1)

def setServoAngle(servopin, angle):
    board.digital[servopin].write(angle)
    sleep(0.015)


def servoFord():
    for y in range(0, 3, 1):
        for i in range(0, 180, 3):
            setServoAngle(servopin, i)
        for i in range(180, 0, -3):
            setServoAngle(servopin, i)
    beep()


def servoBack():
    for y in range(0, 3, 1):
        for i in range(0, 90, 3):
            setServoAngle(servopin, i)
        for i in range(90, 0, -3):
            setServoAngle(servopin, i)
    beep()

def servoFordBack():
    servoFord()
    servoBack()


notime = 0.6

def N1():
    # 1
    bigPin.write(0)

    pushPin.write(0)
    dataPin.write(0)  # comma
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # c2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # L1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # L2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # C3
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # R2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # R1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # C1
    pushPin.write(1)

    bigPin.write(1)
    sleep(notime)


def N2():
    # 2
    bigPin.write(0)

    pushPin.write(0)
    dataPin.write(0)  # comma
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # c2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # L1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # L2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # C3
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # R2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # R1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # C1
    pushPin.write(1)

    bigPin.write(1)
    sleep(notime)


def N3():
    # 3
    bigPin.write(0)

    pushPin.write(0)
    dataPin.write(0)  # .
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # c2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # L1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # L2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # C3
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # R2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # R1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # C1
    pushPin.write(1)

    bigPin.write(1)
    sleep(notime)

def N4():
    bigPin.write(0)

    pushPin.write(0)
    dataPin.write(0)  # .
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # c2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # L1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # L2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # C3
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # R2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # R1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # C1
    pushPin.write(1)

    bigPin.write(1)
    sleep(notime)

def N5():
    bigPin.write(0)

    pushPin.write(0)
    dataPin.write(0)  # .
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # c2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # L1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # L2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # C3
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # R2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # R1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # C1
    pushPin.write(1)

    bigPin.write(1)
    sleep(notime)

def N6():
    bigPin.write(0)

    pushPin.write(0)
    dataPin.write(0)  # .
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # c2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # L1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # L2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # C3
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # R2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # R1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # C1
    pushPin.write(1)

    bigPin.write(1)
    sleep(notime)

def N7():
    bigPin.write(0)

    pushPin.write(0)
    dataPin.write(0)  # .
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # c2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # L1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # L2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # C3
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # R2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # R1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # C1
    pushPin.write(1)

    bigPin.write(1)
    sleep(notime)

def N8():
    bigPin.write(0)

    pushPin.write(0)
    dataPin.write(0)  # .
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # c2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # L1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # L2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # C3
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # R2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # R1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # C1
    pushPin.write(1)

    bigPin.write(1)
    sleep(notime)

def N9():
    bigPin.write(0)

    pushPin.write(0)
    dataPin.write(0)  # .
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # c2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # L1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # L2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # C3
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # R2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # R1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # C1
    pushPin.write(1)

    bigPin.write(1)
    sleep(notime)

def N0():
    bigPin.write(0)

    pushPin.write(0)
    dataPin.write(0)  # .
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(1)  # c2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # L1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # L2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # C3
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # R2
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # R1
    pushPin.write(1)

    pushPin.write(0)
    dataPin.write(0)  # C1
    pushPin.write(1)

    bigPin.write(1)
    sleep(notime)


def runno():
    for y in range(0, 3, 1):
        N1()
        N2()
        N3()
        N4()
        N5()
        N6()
        N7()
        N8()
        N9()
        N0()
        beep()

def stepFord():
    sft = 0.01
    for a in range(0, 4, 1):
        for f in range(0, 20, 1):
            ledPin8.write(1)
            sleep(sft)
            ledPin8.write(0)

            ledPin11.write(1)
            sleep(sft)
            ledPin11.write(0)

            ledPin9.write(1)
            sleep(sft)
            ledPin9.write(0)

            ledPin10.write(1)
            sleep(sft)
            ledPin10.write(0)
    beep()


def stepBack():
    sbt = 0.01
    for a in range(0, 4, 1):
        for b in range(0, 20, 1):
            ledPin10.write(1)
            sleep(sbt)
            ledPin10.write(0)
            ledPin9.write(1)
            sleep(sbt)
            ledPin9.write(0)
            ledPin11.write(1)
            sleep(sbt)
            ledPin11.write(0)
            ledPin8.write(1)
            sleep(sbt)
            ledPin8.write(0)
    beep()

def stepRun():
    stepFord()
    stepBack()


mylabel1 = tk.Label(top, bd=5, fg='#000', bg='#fbfafe', font=('Arial', 10, 'bold'), text='01', bitmap='info',
                    compound='left')  # bitmap show left
mylabel1.grid(column=3, row=2)
# mylabel1.pack(fill='x')
startButton = tk.Button(top, bd=5, bg='#89CFF0', font=('Arial', 10, 'bold'), text="LED燈亮短",
                        command=onStartButtonPress10)
startButton.grid(column=4, row=2)
# startButton.pack() #pack(fill='x')

mylabel2 = tk.Label(top, bd=5, fg='#000', bg='#fbfafe', font=('Arial', 10, 'bold'), text='02', bitmap='info',
                    compound='left')  # 建立 label 標籤
mylabel2.grid(column=3, row=3)
# mylabel2.pack(fill='x')
startButton2 = tk.Button(top, bd=5, bg='#89CFF0', font=('Arial', 10, 'bold'), text="LED燈亮長",
                         command=onStartButtonPress20)
startButton2.grid(column=4, row=3)
# startButton2.pack() #pack(fill='x')

mylabel3 = tk.Label(top, bd=5, fg='#000', bg='#fbfafe', font=('Arial', 10, 'bold'), text='03', bitmap='info',
                    compound='left')  # 建立 label 標籤
mylabel3.grid(column=3, row=4)
# mylabel3.pack(fill='x')
startButton3 = tk.Button(top, bd=5, bg='#89CFF0', font=('Arial', 10, 'bold'), text="LED燈每次2秒閃爍10次",
                         command=setBlinkslow)
startButton3.grid(column=4, row=4)
# startButton3.pack() #pack(fill='x')

mylabel4 = tk.Label(top, bd=5, fg='#000', bg='#fbfafe', font=('Arial', 10, 'bold'), text='04', bitmap='info',
                    compound='left')  # 建立 label 標籤
mylabel4.grid(column=3, row=5)
# mylabel4.pack(fill='x')
startButton4 = tk.Button(top, bd=5, bg='#89CFF0', font=('Arial', 10, 'bold'), text="LED燈每次1秒閃爍10次",
                         command=setBlinkfast)
startButton4.grid(column=4, row=5)
# startButton4.pack() #pack(fill='x')

mylabel5 = tk.Label(top, bd=5, fg='#000', bg='#fbfafe', font=('Arial', 10, 'bold'), text='05', bitmap='info',
                    compound='left')  # 建立 label 標籤
mylabel5.grid(column=3, row=6)
# mylabel5.pack(fill='x')
startButton5 = tk.Button(top, bd=5, bg='#89CFF0', font=('Arial', 10, 'bold'), text="LED燈快慢閃爍10次", command=setBlinkfs)
startButton5.grid(column=4, row=6)
# startButton5.pack() #pack(fill='x')

mylabel6 = tk.Label(top, bd=5, fg='#000', bg='#fbfafe', font=('Arial', 10, 'bold'), text='06', bitmap='info',
                    compound='left')  # 建立 label 標籤
mylabel6.grid(column=3, row=7)
# mylabel6.pack(fill='x')
startButton6 = tk.Button(top, bd=5, bg='#FF7F7F', font=('Arial', 10, 'bold'), text="伺服馬達180度來回3次", command=servoFord)
startButton6.grid(column=4, row=7)
# startButton6.pack() #pack(fill='x')

mylabel7 = tk.Label(top, bd=5, fg='#000', bg='#fbfafe', font=('Arial', 10, 'bold'), text='07', bitmap='info',
                    compound='left')  # 建立 label 標籤
mylabel7.grid(column=3, row=8)
# mylabel8.pack(fill='x')
startButton7 = tk.Button(top, bd=5, bg='#FF7F7F', font=('Arial', 10, 'bold'), text="伺服馬達90度來回3次", command=servoBack)
startButton7.grid(column=4, row=8)
# startButton7.pack() #pack(fill='x')

mylabel8 = tk.Label(top, bd=5, fg='#000', bg='#fbfafe', font=('Arial', 10, 'bold'), text='08', bitmap='info',
                    compound='left')  # 建立 label 標籤
mylabel8.grid(column=3, row=9)
# mylabel8.pack(fill='x')
startButton8 = tk.Button(top, bd=5, bg='#FF7F7F', font=('Arial', 10, 'bold'), text="伺服馬達180+90度來回3次",
                         command=servoFordBack)
startButton8.grid(column=4, row=9)
# startButton8.pack() #pack(fill='x')

mylabel9 = tk.Label(top, bd=5, fg='#000', bg='#fbfafe', font=('Arial', 10, 'bold'), text='09', bitmap='info',
                    compound='left')  # 建立 label 標籤
mylabel9.grid(column=3, row=10)
# mylabel9.pack(fill='x')
startButton9 = tk.Button(top, bd=5, bg='#FF7F7F', font=('Arial', 10, 'bold'), text="蜂鳴器", command=beep)
startButton9.grid(column=4, row=10)
# startButton9.pack() #pack(fill='x')

mylabel10 = tk.Label(top, bd=5, fg='#000', bg='#fbfafe', font=('Arial', 10, 'bold'), text='10', bitmap='info',
                    compound='left')  # 建立 label 標籤
mylabel10.grid(column=3, row=11)
startButton9 = tk.Button(top, bd=5, bg='#FF7F7F', font=('Arial', 10, 'bold'), text="74HC595", command=runno)
startButton9.grid(column=4, row=11)

mylabel11 = tk.Label(top, bd=5, fg='#000', bg='#fbfafe', font=('Arial', 10, 'bold'), text='11', bitmap='info',
                    compound='left')  # 建立 label 標籤
mylabel11.grid(column=3, row=12)
startButton11 = tk.Button(top, bd=5, bg='#FF7F7F', font=('Arial', 10, 'bold'), text="步進馬達", command=stepRun)
startButton11.grid(column=4, row=12)

mylabel12 = tk.Label(top, bd=5, fg='#000', bg='#fbfafe', font=('Arial', 10, 'bold'), text='12', bitmap='info',
                    compound='left')  # 建立 label 標籤
mylabel12.grid(column=3, row=13)
startButton12 = tk.Button(top, bd=5, bg='#FF7F7F', font=('Arial', 10, 'bold'), text="步進馬達back", command=stepFord)
startButton12.grid(column=4, row=13)

top.mainloop()
