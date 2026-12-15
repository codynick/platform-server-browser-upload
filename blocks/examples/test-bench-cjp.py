# CJP Production Test Bench
# Requires: CJP, temperature, ultrasonic, Air Temp/Hum, motion, light, Soil Moisture ID104, standalone seven-segment, LED matrix and Sound Player with matching SD card. Open Dashboard. Monitor sensors and test the outputs. Matrix continuous test lights one new pixel per loop, clears after all 64 and repeats; switch off to return to manual matrix controls. Test RGB LEDs briefly pauses polling for the red, green and blue sequence. Zero is the missing-sensor fallback and can also be a valid reading. Legacy sensor presence and unacknowledged outputs must be verified physically. Stop leaves display outputs in their last state. Choose Blocks or Python, then Run. Press Stop to finish. Hardware outputs keep their last state after Stop.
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
        await hardware.dfplayer.set_volume(volume=volume)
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
    if await dashboard.clicked('Pause sound'):
        await hardware.dfplayer.control(action='pause')
    if await dashboard.clicked('Resume sound'):
        await hardware.dfplayer.control(action='resume')
    if await dashboard.clicked('Stop sound'):
        await hardware.dfplayer.control(action='stop')
    if await dashboard.clicked('CJP buzzer test'):
        await hardware.sound.play('C4', duration_ms=await dashboard.value('CJP buzzer duration (ms)'))
    await wait(0.5)
