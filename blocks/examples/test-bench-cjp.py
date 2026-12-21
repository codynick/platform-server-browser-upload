# CJP Production Test Bench
# Requires: CJP, temperature, ultrasonic, Air Temp/Hum, motion, light, Soil Moisture ID104, standalone seven-segment, LED matrix and Sound Player with matching SD card. Open Dashboard. Monitor sensors and test the outputs. Matrix continuous test lights one new pixel per loop, clears after all 64 and repeats; switch off to return to manual matrix controls. Test RGB LEDs briefly pauses polling for the red, green and blue sequence. Zero is the missing-sensor fallback and can also be a valid reading. Legacy sensor presence and unacknowledged outputs must be verified physically. Stop leaves display outputs in their last state. Choose Blocks or Python, then Run. Press Stop to finish. Hardware outputs keep their last state after Stop. Select Audio recording and Play selected audio for additional recordings without interrupting polling. Volume 0 is silent; positive slider values map to 40-100 percent.
import math
from codynick import hardware, simulation, dashboard, stage, wait

dashboard.clear()
dashboard.button('Test RGB LEDs')
dashboard.show('CJP joystick', 'Press Run, then move the joystick or press its center')
dashboard.gauge('Probe temperature (C)', minimum=-55, maximum=125)
dashboard.graph('Probe temperature (C) history')
dashboard.gauge('Distance (cm)', minimum=0, maximum=400)
dashboard.graph('Distance (cm) history')
dashboard.gauge('Air temperature (C)', minimum=-55, maximum=125)
dashboard.graph('Air temperature (C) history')
dashboard.gauge('Air humidity (%)', minimum=0, maximum=100)
dashboard.graph('Air humidity (%) history')
dashboard.led('Motion', initial=False)
dashboard.graph('Motion history')
dashboard.gauge('Light (%)', minimum=0, maximum=100)
dashboard.graph('Light (%) history')
dashboard.gauge('Soil moisture (%)', minimum=0, maximum=100)
dashboard.graph('Soil moisture (%) history')
dashboard.slider('7seg Display number', minimum=-999, maximum=9999, step=1, initial=1234)
dashboard.button('Apply 7seg Display')
dashboard.button('7seg Display digit test')
dashboard.button('Clear 7seg Display')
dashboard.button('Show 7SEG')
dashboard.toggle('Matrix continuous test', initial=False)
dashboard.slider('Matrix pattern', minimum=0, maximum=2, step=1, initial=1)
dashboard.button('Apply matrix')
dashboard.button('Matrix HELLO')
dashboard.button('Clear matrix')
dashboard.select('Sound language', ['English', 'Arabic', 'German', 'French', 'Persian', 'All languages'])
dashboard.slider('Volume (%)', minimum=0, maximum=100, step=1, initial=30)
dashboard.button('Play Hello')
dashboard.select('Audio recording', ['01/001 - Recording', '01/002 - Recording', '01/003 - Recording', '01/004 - Recording', '01/005 - Recording', '01/006 - Recording', '01/007 - Recording', '01/008 - Recording', '01/009 - Recording', '01/010 - Recording', '01/011 - Recording', '01/012 - Recording', '01/013 - Recording', '01/014 - Recording', '01/015 - Happy', '01/016 - Sad', '01/017 - Angry', '01/018 - Surprise', '01/019 - Neutral', '01/020 - Happy2', '01/021 - Sad2', '01/022 - Angry2', '01/023 - Surprise2', '01/024 - Neutral2', '01/025 - Happy3', '03/001 - Recording', '03/002 - Recording', '03/003 - Recording', '03/004 - Recording', '03/005 - Recording', '03/006 - Recording', '03/007 - Recording', '03/008 - Recording', '03/009 - Recording', '03/010 - Recording', '03/011 - Recording', '03/012 - Recording', '03/013 - Recording', '03/014 - Recording', '03/015 - Recording', '03/016 - Recording', '03/017 - Recording', '03/018 - Recording', '03/019 - Recording', '03/020 - Recording', '03/021 - Recording', '04/001 - Recording', '04/002 - Recording', '04/003 - Recording', '04/004 - Recording', '04/005 - Recording', '04/006 - Recording', '04/007 - Recording', '04/008 - Recording', '04/009 - Recording', '04/010 - Recording', '04/011 - Recording', '04/128 - Recording', '10/002 - Welcome', '10/003 - Good morning', '10/004 - Good bye', '10/005 - Warning', '10/006 - Keep away', '10/007 - Up', '10/008 - Down', '10/009 - Left', '10/010 - Right', '10/011 - Open', '10/012 - Close', '10/013 - Ok', '10/014 - Click', '10/015 - Open the tap', '10/016 - Close the tap', '10/017 - Tap is open', '10/018 - Tap is closed', '10/019 - Thief Thief', "10/020 - There's a thief in the house", '10/021 - Fire', '10/022 - Smoke', '10/023 - Humidity', '10/024 - Temperature', '10/025 - Soil Moisture', '10/026 - Parking Capacity', '10/027 - Was', '10/028 - Is', '10/029 - A little', '10/030 - A lot', '10/031 - Give me water', '10/032 - Please give me water', '10/033 - Can you give me water', "10/034 - I'm thirsty", '10/035 - I am quenched', "10/036 - I'm full", '10/037 - Water consumption is high', '10/038 - Hurry up', "10/039 - It's time to go", '10/040 - Welcome to school', '10/041 - How are you athlete', '10/042 - Welcome footballer'])
dashboard.button('Play selected audio')
dashboard.button('Pause sound')
dashboard.button('Resume sound')
dashboard.button('Stop sound')
dashboard.slider('CJP buzzer duration (ms)', minimum=50, maximum=1000, step=50, initial=250)
dashboard.button('CJP buzzer test')
dashboard.show('Motion events', 0)
motion_events = 0
last_motion = False
last_volume = -1
matrix_next = 0
matrix_active = False
dashboard.show('CJP joystick', 'Waiting for joystick')
dashboard.font('Test RGB LEDs', size=24)
dashboard.font('CJP joystick', size=24)
dashboard.font('Probe temperature (C)', size=24)
dashboard.font('Distance (cm)', size=24)
dashboard.font('Air temperature (C)', size=24)
dashboard.font('Air humidity (%)', size=24)
dashboard.font('Motion', size=24)
dashboard.font('Light (%)', size=24)
dashboard.font('Soil moisture (%)', size=24)
dashboard.font('7seg Display number', size=24)
dashboard.font('Apply 7seg Display', size=24)
dashboard.font('7seg Display digit test', size=24)
dashboard.font('Clear 7seg Display', size=24)
dashboard.font('Show 7SEG', size=24)
dashboard.font('Matrix continuous test', size=24)
dashboard.font('Matrix pattern', size=24)
dashboard.font('Apply matrix', size=24)
dashboard.font('Matrix HELLO', size=24)
dashboard.font('Clear matrix', size=24)
dashboard.font('Sound language', size=24)
dashboard.font('Volume (%)', size=24)
dashboard.font('Play Hello', size=24)
dashboard.font('Audio recording', size=24)
dashboard.font('Play selected audio', size=24)
dashboard.font('Pause sound', size=24)
dashboard.font('Resume sound', size=24)
dashboard.font('Stop sound', size=24)
dashboard.font('CJP buzzer duration (ms)', size=24)
dashboard.font('CJP buzzer test', size=24)
dashboard.font('Motion events', size=24)
dashboard.graph('Probe temperature (C) history', history=200)
dashboard.graph('Distance (cm) history', history=200)
dashboard.graph('Air temperature (C) history', history=200)
dashboard.graph('Air humidity (%) history', history=200)
dashboard.graph('Motion history', history=200)
dashboard.graph('Light (%) history', history=200)
dashboard.graph('Soil moisture (%) history', history=200)

while True:
    if await dashboard.clicked('Test RGB LEDs'):
        rgb_index = 0
        while rgb_index < 16:
            await hardware.led.set_color('#FF0000', index=rgb_index)
            rgb_index = (rgb_index + 1)
        await wait(2)
        rgb_index = 0
        while rgb_index < 16:
            await hardware.led.set_color('#00FF00', index=rgb_index)
            rgb_index = (rgb_index + 1)
        await wait(2)
        rgb_index = 0
        while rgb_index < 16:
            await hardware.led.set_color('#0000FF', index=rgb_index)
            rgb_index = (rgb_index + 1)
        await wait(2)
        await hardware.led.clear()
    dashboard.show('CJP joystick', await hardware.joystick.states())
    reading_0 = await hardware.temperature.read()
    dashboard.show('Probe temperature (C)', reading_0)
    dashboard.append('Probe temperature (C) history', reading_0)
    reading_1 = await hardware.ultrasonic.read()
    dashboard.show('Distance (cm)', reading_1)
    dashboard.append('Distance (cm) history', reading_1)
    reading_2 = await hardware.air.temperature.read()
    dashboard.show('Air temperature (C)', reading_2)
    dashboard.append('Air temperature (C) history', reading_2)
    reading_3 = await hardware.air.humidity.read()
    dashboard.show('Air humidity (%)', reading_3)
    dashboard.append('Air humidity (%) history', reading_3)
    reading_4 = await hardware.motion.read()
    dashboard.set_led('Motion', reading_4)
    dashboard.append('Motion history', int(reading_4))
    if (reading_4 and (not last_motion)):
        motion_events = (motion_events + 1)
    last_motion = reading_4
    dashboard.show('Motion events', motion_events)
    reading_5 = await hardware.light.read()
    dashboard.show('Light (%)', reading_5)
    dashboard.append('Light (%) history', reading_5)
    reading_6 = await hardware.soil.read()
    dashboard.show('Soil moisture (%)', reading_6)
    dashboard.append('Soil moisture (%) history', reading_6)
    if await dashboard.clicked('Show 7SEG'):
        await hardware.seven_segment.show_text('7SEG')
    if await dashboard.clicked('Apply 7seg Display'):
        await hardware.seven_segment.show(await dashboard.value('7seg Display number'))
    if await dashboard.clicked('7seg Display digit test'):
        await hardware.seven_segment.show(888.8)
        await wait(1)
        await hardware.seven_segment.show(88.88)
        await wait(1)
        await hardware.seven_segment.show(8.888)
        await wait(1)
    if await dashboard.clicked('Clear 7seg Display'):
        await hardware.seven_segment.show_text('    ')
    matrix_apply = await dashboard.clicked('Apply matrix')
    matrix_hello = await dashboard.clicked('Matrix HELLO')
    matrix_clear = await dashboard.clicked('Clear matrix')
    if await dashboard.value('Matrix continuous test'):
        if (matrix_active == False):
            await hardware.matrix.clear()
            matrix_next = 0
        if (matrix_next < 64):
            matrix_y = math.floor(matrix_next / 8)
            matrix_x = (matrix_next - (matrix_y * 8))
            await hardware.matrix.pixel(matrix_x, matrix_y, True)
            matrix_next = (matrix_next + 1)
        else:
            await hardware.matrix.clear()
            matrix_next = 0
        matrix_active = True
    else:
        if matrix_active:
            await hardware.matrix.clear()
        matrix_active = False
        matrix_next = 0
        if matrix_apply:
            await hardware.matrix.clear()
            pattern = await dashboard.value('Matrix pattern')
            if (pattern == 1):
                await hardware.matrix.pixel(0, 0, True)
                await hardware.matrix.pixel(7, 0, True)
                await hardware.matrix.pixel(0, 7, True)
                await hardware.matrix.pixel(7, 7, True)
            if (pattern == 2):
                await hardware.matrix.pixel(0, 0, True)
                await hardware.matrix.pixel(1, 1, True)
                await hardware.matrix.pixel(2, 2, True)
                await hardware.matrix.pixel(3, 3, True)
                await hardware.matrix.pixel(4, 4, True)
                await hardware.matrix.pixel(5, 5, True)
                await hardware.matrix.pixel(6, 6, True)
                await hardware.matrix.pixel(7, 7, True)
        if matrix_hello:
            await hardware.matrix.text('HELLO', speed='medium')
        if matrix_clear:
            await hardware.matrix.clear()
    volume = await dashboard.value('Volume (%)')
    if (volume != last_volume):
        if (volume == 0):
            output_volume = 0
        else:
            output_volume = (40 + (0.6 * volume))
        await hardware.dfplayer.set_volume(volume=output_volume)
        last_volume = volume
    if await dashboard.clicked('Play Hello'):
        hello_language = await dashboard.value('Sound language')
        if ((hello_language == 'English') or (hello_language == 'All languages')):
            await hardware.dfplayer.say_phrase(phrase='Hello', language='English', wait=True)
        if ((hello_language == 'Arabic') or (hello_language == 'All languages')):
            await hardware.dfplayer.say_phrase(phrase='Hello', language='Arabic', wait=True)
        if ((hello_language == 'German') or (hello_language == 'All languages')):
            await hardware.dfplayer.say_phrase(phrase='Hello', language='German', wait=True)
        if ((hello_language == 'French') or (hello_language == 'All languages')):
            await hardware.dfplayer.say_phrase(phrase='Hello', language='French', wait=True)
        if ((hello_language == 'Persian') or (hello_language == 'All languages')):
            await hardware.dfplayer.say_persian(phrase='سلام', wait=True)
    if await dashboard.clicked('Play selected audio'):
        selected_audio = await dashboard.value('Audio recording')
        if (selected_audio == '01/001 - Recording'):
            await hardware.dfplayer.play_track(folder=1, track=1, large=False)
        if (selected_audio == '01/002 - Recording'):
            await hardware.dfplayer.play_track(folder=1, track=2, large=False)
        if (selected_audio == '01/003 - Recording'):
            await hardware.dfplayer.play_track(folder=1, track=3, large=False)
        if (selected_audio == '01/004 - Recording'):
            await hardware.dfplayer.play_track(folder=1, track=4, large=False)
        if (selected_audio == '01/005 - Recording'):
            await hardware.dfplayer.play_track(folder=1, track=5, large=False)
        if (selected_audio == '01/006 - Recording'):
            await hardware.dfplayer.play_track(folder=1, track=6, large=False)
        if (selected_audio == '01/007 - Recording'):
            await hardware.dfplayer.play_track(folder=1, track=7, large=False)
        if (selected_audio == '01/008 - Recording'):
            await hardware.dfplayer.play_track(folder=1, track=8, large=False)
        if (selected_audio == '01/009 - Recording'):
            await hardware.dfplayer.play_track(folder=1, track=9, large=False)
        if (selected_audio == '01/010 - Recording'):
            await hardware.dfplayer.play_track(folder=1, track=10, large=False)
        if (selected_audio == '01/011 - Recording'):
            await hardware.dfplayer.play_track(folder=1, track=11, large=False)
        if (selected_audio == '01/012 - Recording'):
            await hardware.dfplayer.play_track(folder=1, track=12, large=False)
        if (selected_audio == '01/013 - Recording'):
            await hardware.dfplayer.play_track(folder=1, track=13, large=False)
        if (selected_audio == '01/014 - Recording'):
            await hardware.dfplayer.play_track(folder=1, track=14, large=False)
        if (selected_audio == '01/015 - Happy'):
            await hardware.dfplayer.play_track(folder=1, track=15, large=False)
        if (selected_audio == '01/016 - Sad'):
            await hardware.dfplayer.play_track(folder=1, track=16, large=False)
        if (selected_audio == '01/017 - Angry'):
            await hardware.dfplayer.play_track(folder=1, track=17, large=False)
        if (selected_audio == '01/018 - Surprise'):
            await hardware.dfplayer.play_track(folder=1, track=18, large=False)
        if (selected_audio == '01/019 - Neutral'):
            await hardware.dfplayer.play_track(folder=1, track=19, large=False)
        if (selected_audio == '01/020 - Happy2'):
            await hardware.dfplayer.play_track(folder=1, track=20, large=False)
        if (selected_audio == '01/021 - Sad2'):
            await hardware.dfplayer.play_track(folder=1, track=21, large=False)
        if (selected_audio == '01/022 - Angry2'):
            await hardware.dfplayer.play_track(folder=1, track=22, large=False)
        if (selected_audio == '01/023 - Surprise2'):
            await hardware.dfplayer.play_track(folder=1, track=23, large=False)
        if (selected_audio == '01/024 - Neutral2'):
            await hardware.dfplayer.play_track(folder=1, track=24, large=False)
        if (selected_audio == '01/025 - Happy3'):
            await hardware.dfplayer.play_track(folder=1, track=25, large=False)
        if (selected_audio == '03/001 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=1, large=False)
        if (selected_audio == '03/002 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=2, large=False)
        if (selected_audio == '03/003 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=3, large=False)
        if (selected_audio == '03/004 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=4, large=False)
        if (selected_audio == '03/005 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=5, large=False)
        if (selected_audio == '03/006 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=6, large=False)
        if (selected_audio == '03/007 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=7, large=False)
        if (selected_audio == '03/008 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=8, large=False)
        if (selected_audio == '03/009 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=9, large=False)
        if (selected_audio == '03/010 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=10, large=False)
        if (selected_audio == '03/011 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=11, large=False)
        if (selected_audio == '03/012 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=12, large=False)
        if (selected_audio == '03/013 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=13, large=False)
        if (selected_audio == '03/014 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=14, large=False)
        if (selected_audio == '03/015 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=15, large=False)
        if (selected_audio == '03/016 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=16, large=False)
        if (selected_audio == '03/017 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=17, large=False)
        if (selected_audio == '03/018 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=18, large=False)
        if (selected_audio == '03/019 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=19, large=False)
        if (selected_audio == '03/020 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=20, large=False)
        if (selected_audio == '03/021 - Recording'):
            await hardware.dfplayer.play_track(folder=3, track=21, large=False)
        if (selected_audio == '04/001 - Recording'):
            await hardware.dfplayer.play_track(folder=4, track=1, large=False)
        if (selected_audio == '04/002 - Recording'):
            await hardware.dfplayer.play_track(folder=4, track=2, large=False)
        if (selected_audio == '04/003 - Recording'):
            await hardware.dfplayer.play_track(folder=4, track=3, large=False)
        if (selected_audio == '04/004 - Recording'):
            await hardware.dfplayer.play_track(folder=4, track=4, large=False)
        if (selected_audio == '04/005 - Recording'):
            await hardware.dfplayer.play_track(folder=4, track=5, large=False)
        if (selected_audio == '04/006 - Recording'):
            await hardware.dfplayer.play_track(folder=4, track=6, large=False)
        if (selected_audio == '04/007 - Recording'):
            await hardware.dfplayer.play_track(folder=4, track=7, large=False)
        if (selected_audio == '04/008 - Recording'):
            await hardware.dfplayer.play_track(folder=4, track=8, large=False)
        if (selected_audio == '04/009 - Recording'):
            await hardware.dfplayer.play_track(folder=4, track=9, large=False)
        if (selected_audio == '04/010 - Recording'):
            await hardware.dfplayer.play_track(folder=4, track=10, large=False)
        if (selected_audio == '04/011 - Recording'):
            await hardware.dfplayer.play_track(folder=4, track=11, large=False)
        if (selected_audio == '04/128 - Recording'):
            await hardware.dfplayer.play_track(folder=4, track=128, large=False)
        if (selected_audio == '10/002 - Welcome'):
            await hardware.dfplayer.play_track(folder=10, track=2, large=False)
        if (selected_audio == '10/003 - Good morning'):
            await hardware.dfplayer.play_track(folder=10, track=3, large=False)
        if (selected_audio == '10/004 - Good bye'):
            await hardware.dfplayer.play_track(folder=10, track=4, large=False)
        if (selected_audio == '10/005 - Warning'):
            await hardware.dfplayer.play_track(folder=10, track=5, large=False)
        if (selected_audio == '10/006 - Keep away'):
            await hardware.dfplayer.play_track(folder=10, track=6, large=False)
        if (selected_audio == '10/007 - Up'):
            await hardware.dfplayer.play_track(folder=10, track=7, large=False)
        if (selected_audio == '10/008 - Down'):
            await hardware.dfplayer.play_track(folder=10, track=8, large=False)
        if (selected_audio == '10/009 - Left'):
            await hardware.dfplayer.play_track(folder=10, track=9, large=False)
        if (selected_audio == '10/010 - Right'):
            await hardware.dfplayer.play_track(folder=10, track=10, large=False)
        if (selected_audio == '10/011 - Open'):
            await hardware.dfplayer.play_track(folder=10, track=11, large=False)
        if (selected_audio == '10/012 - Close'):
            await hardware.dfplayer.play_track(folder=10, track=12, large=False)
        if (selected_audio == '10/013 - Ok'):
            await hardware.dfplayer.play_track(folder=10, track=13, large=False)
        if (selected_audio == '10/014 - Click'):
            await hardware.dfplayer.play_track(folder=10, track=14, large=False)
        if (selected_audio == '10/015 - Open the tap'):
            await hardware.dfplayer.play_track(folder=10, track=15, large=False)
        if (selected_audio == '10/016 - Close the tap'):
            await hardware.dfplayer.play_track(folder=10, track=16, large=False)
        if (selected_audio == '10/017 - Tap is open'):
            await hardware.dfplayer.play_track(folder=10, track=17, large=False)
        if (selected_audio == '10/018 - Tap is closed'):
            await hardware.dfplayer.play_track(folder=10, track=18, large=False)
        if (selected_audio == '10/019 - Thief Thief'):
            await hardware.dfplayer.play_track(folder=10, track=19, large=False)
        if (selected_audio == "10/020 - There's a thief in the house"):
            await hardware.dfplayer.play_track(folder=10, track=20, large=False)
        if (selected_audio == '10/021 - Fire'):
            await hardware.dfplayer.play_track(folder=10, track=21, large=False)
        if (selected_audio == '10/022 - Smoke'):
            await hardware.dfplayer.play_track(folder=10, track=22, large=False)
        if (selected_audio == '10/023 - Humidity'):
            await hardware.dfplayer.play_track(folder=10, track=23, large=False)
        if (selected_audio == '10/024 - Temperature'):
            await hardware.dfplayer.play_track(folder=10, track=24, large=False)
        if (selected_audio == '10/025 - Soil Moisture'):
            await hardware.dfplayer.play_track(folder=10, track=25, large=False)
        if (selected_audio == '10/026 - Parking Capacity'):
            await hardware.dfplayer.play_track(folder=10, track=26, large=False)
        if (selected_audio == '10/027 - Was'):
            await hardware.dfplayer.play_track(folder=10, track=27, large=False)
        if (selected_audio == '10/028 - Is'):
            await hardware.dfplayer.play_track(folder=10, track=28, large=False)
        if (selected_audio == '10/029 - A little'):
            await hardware.dfplayer.play_track(folder=10, track=29, large=False)
        if (selected_audio == '10/030 - A lot'):
            await hardware.dfplayer.play_track(folder=10, track=30, large=False)
        if (selected_audio == '10/031 - Give me water'):
            await hardware.dfplayer.play_track(folder=10, track=31, large=False)
        if (selected_audio == '10/032 - Please give me water'):
            await hardware.dfplayer.play_track(folder=10, track=32, large=False)
        if (selected_audio == '10/033 - Can you give me water'):
            await hardware.dfplayer.play_track(folder=10, track=33, large=False)
        if (selected_audio == "10/034 - I'm thirsty"):
            await hardware.dfplayer.play_track(folder=10, track=34, large=False)
        if (selected_audio == '10/035 - I am quenched'):
            await hardware.dfplayer.play_track(folder=10, track=35, large=False)
        if (selected_audio == "10/036 - I'm full"):
            await hardware.dfplayer.play_track(folder=10, track=36, large=False)
        if (selected_audio == '10/037 - Water consumption is high'):
            await hardware.dfplayer.play_track(folder=10, track=37, large=False)
        if (selected_audio == '10/038 - Hurry up'):
            await hardware.dfplayer.play_track(folder=10, track=38, large=False)
        if (selected_audio == "10/039 - It's time to go"):
            await hardware.dfplayer.play_track(folder=10, track=39, large=False)
        if (selected_audio == '10/040 - Welcome to school'):
            await hardware.dfplayer.play_track(folder=10, track=40, large=False)
        if (selected_audio == '10/041 - How are you athlete'):
            await hardware.dfplayer.play_track(folder=10, track=41, large=False)
        if (selected_audio == '10/042 - Welcome footballer'):
            await hardware.dfplayer.play_track(folder=10, track=42, large=False)
    if await dashboard.clicked('Pause sound'):
        await hardware.dfplayer.control(action='pause')
    if await dashboard.clicked('Resume sound'):
        await hardware.dfplayer.control(action='resume')
    if await dashboard.clicked('Stop sound'):
        await hardware.dfplayer.control(action='stop')
    if await dashboard.clicked('CJP buzzer test'):
        await hardware.sound.play('C4', duration_ms=await dashboard.value('CJP buzzer duration (ms)'))
    await wait(0.5)
