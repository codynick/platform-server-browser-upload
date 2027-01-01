"""Build the six simulated Flow Meter examples (paired Blocks and Python).

Run from any directory. Only the browser simulator is used; no hardware is accessed.
"""
from pathlib import Path
import hashlib
import importlib.util
import zipfile
import json

spec = importlib.util.spec_from_file_location('zones', Path(__file__).with_name('build-zone-examples.py'))
z = importlib.util.module_from_spec(spec); spec.loader.exec_module(z)
block, stmt, val, var, op, assign, condition, output, wait, sequence, Expr, Statement = (getattr(z, n) for n in 'block stmt val var op assign condition output wait sequence Expr Statement'.split())
ROOT, PORT = z.ROOT, 1

rate = Expr('await target.flow.rate()', block('cn_flow_rate', {'TARGET': 'DEFAULT'}))
total = Expr('await target.flow.total()', block('cn_flow_total', {'TARGET': 'DEFAULT'}))
reset = stmt('await target.flow.reset()', block('cn_flow_reset', {'TARGET': 'DEFAULT'}))
def valve(state):
    return stmt(f'await target.relay.set({val(state).py}, {PORT})', block('cn_relay_set', {'TARGET': 'DEFAULT', 'port': str(PORT)}, state=val(state).node))
def clicked(name): return z.dash_read(name, 'tap')
def slider(name): return z.dash_read(name)
def rounded(e): return Expr(f'round({e.py} * 100) / 100', block('math_arithmetic', {'OP': 'DIVIDE'}, A=block('math_round', {'OP': 'ROUND'}, NUM=op(e, '*', 100).node), B=val(100).node))

class Project(z.Project):
    def __init__(self, key, order, title, help, layout, tap=12, on=False, leak=False, use_valve=False):
        self.id, self.order, self.title, self.layout = 'demo-flow-' + key, order, title, layout
        self.help = 'No physical gadgets required. ' + help + ' Press Stop to finish.'
        self.widgets, self.setup, self.loop = {}, [], []
        self.water = dict(tap=tap, on=on, leak=leak, valve=use_valve)
        self.setup.append(Statement([], [block('cn_set_default_target', {'DESTINATION': 'SIMULATION'})]))

    def graph(self, name, samples):
        self.widget(name, 'graph'); self.widgets[name]['limit'] = samples
        self.setup[-1].lines[0] = f'dashboard.graph({name!r}, history={samples})'
        self.setup.append(Statement([], [block('dash_history', {'NAME': name, 'COUNT': samples})]))
        return self

    def write(self):
        start, loop, w = sequence(*self.setup), sequence(*self.loop), self.water
        roots = [block('cn_event_start', DO=z.chain(start.nodes)), block('cn_event_loop', DO=z.chain(loop.nodes))]
        for i, root in enumerate(roots): root.update(x=26 + i * 560, y=24)
        py = f'# {self.title}\n# {self.help}\nfrom codynick import simulation as target, dashboard, wait\n\n' + '\n'.join(start.lines) + '\n\nwhile True:\n' + '\n'.join('    ' + s for s in loop.lines) + '\n'
        compile(py, self.id + '.py', 'exec', flags=__import__('ast').PyCF_ALLOW_TOP_LEVEL_AWAIT)
        gadgets = {'cjp': {'x': 40, 'y': 40}, 'flow': {'x': 350, 'y': 40}}
        assets = [dict(id='pipe-1', kind='pipe', x=40, y=490, on=w['on'], flow=w['tap'], leak=w['leak']),
                  dict(id='tank-1', kind='tank', x=665, y=664, level=0)]
        if w['valve']:
            gadgets['relay'] = {'x': 800, 'y': 40}
            assets.insert(1, dict(id='valve-1', kind='valve', x=480, y=570, port=PORT))
        scene = dict(gadgets=gadgets, temperature=21.1, distance=50, soil=50, wifi_link=True, cloud_link=True, motion=False, rfid='00000000', ultraDistance=50, relay=0,
                     water=dict(layout=2, enabled=True, manual=0, rate=0, volume=0, at=0, sensor=dict(x=273, y=570), assets=assets))
        live = dict(scene=scene, leds=['#000000'] * 16, matrix=dict(text='', speed=1, pixels=[0] * 64, mode='pixels', revision=0), seven_segment='', ultra_segment='', widgets=self.widgets)
        look = dict(x=0, y=0, direction=90, size=100, backdrop='sky', appearance='rocket')
        editor = dict(names=dict(blocks=self.title, python=self.title), language='blocks', help=self.help, console='', cursorStart=0, cursorEnd=0, scrollTop=0, scrollLeft=0, space='simulator', collapsed=False)
        layout = {name: dict(zip('xywh', place)) for name, place in zip(self.widgets, self.layout)}
        assert len(layout) == len(self.widgets) == len(self.layout)
        payload = {'programs/blocks.json': {'blocks': {'languageVersion': 0, 'blocks': roots}}, 'programs/main.py': py, 'state/editor.json': editor, 'state/live.json': live,
                   'state/sprite.json': dict(settings=look, state={**look, 'visible': True, 'speech': '', 'speechRemainingMs': None}), 'state/dashboard-layout.json': layout,
                   'state/simulator-view.json': dict(camera=dict(scale=.5, x=10, y=10), selected='flow')}
        payload = {n: d.encode('utf-8') if isinstance(d, str) else z.json_bytes(d) for n, d in payload.items()}
        payload['manifest.json'] = z.json_bytes(dict(format='codynick-project', version=1, applicationVersion=z.VERSION, files={n: hashlib.sha256(d).hexdigest() for n, d in payload.items()}))
        archive = f'examples/{self.id}.codynick'
        with zipfile.ZipFile(ROOT / 'blocks' / archive, 'w', zipfile.ZIP_DEFLATED) as out:
            for name, data in payload.items(): out.writestr(zipfile.ZipInfo(name, (2027, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
        return dict(title=self.title, hardware=False, simulation=['flow'] + (['relay'] if w['valve'] else []), stage=False, dashboard=True, archive=archive, demo=True, demoOrder=self.order, category='Water', alsoIn=['Sensors'], help=self.help)

def build():
    flow, volume, target, limit = (var(n) for n in ['flow', 'volume', 'target_litres', 'limit'])
    V = 'Volume (L)'

    p = Project('test', 92, 'Flow Meter Test', 'Run, then turn the blue tap in Simulation: the further you turn it, the faster the water flows. In Dashboard, the gauge shows litres per minute, the volume counts up and the graph draws the flow. Press Reset volume in Dashboard, or Reset on the Flow Meter, to start the count again. The tank keeps its water until you press Empty.', [(0, 0, 4, 2), (4, 0, 4, 2), (8, 0, 4, 2), (0, 2, 12, 3)])
    p.widget('Flow (L/min)', 'gauge', maximum=30).widget(V, 'info', initial=0).widget('Reset volume', 'button').graph('Flow history', 200)
    p.loop = [condition(clicked('Reset volume'), reset), assign('flow', rate), output('Flow (L/min)', flow, 'gauge'), output('Flow history', flow, 'graph'), output(V, total), wait(.25)]
    yield p

    p = Project('bottle', 93, 'Fill the Bottle', 'Choose the bottle size in Dashboard, then turn the tap in Simulation. Close it when the Full light comes on. How close did you get? For a new bottle, press New bottle in Dashboard and Empty on the tank.', [(0, 0, 6, 2), (6, 0, 6, 2), (0, 2, 4, 2), (4, 2, 4, 2), (8, 2, 4, 2)])
    p.widget('Bottle size (L)', 'slider', minimum=.5, maximum=5, step=.5, initial=2).widget('Progress (%)', 'gauge', maximum=100).widget(V, 'info', initial=0).widget('Full', 'led').widget('New bottle', 'button')
    p.setup.append(reset)
    p.loop = [condition(clicked('New bottle'), reset), assign('volume', total), assign('progress', op(op(volume, '/', slider('Bottle size (L)')), '*', 100)), condition(op(var('progress'), '>', 100), assign('progress', 100)),
              output('Progress (%)', var('progress'), 'gauge'), output(V, volume), output('Full', op(var('progress'), '>=', 100), 'led'), wait(.1)]
    yield p

    p = Project('bill', 94, 'Water Bill', 'Set a price for one litre in Dashboard, then turn the tap in Simulation. Cost is litres used times the price. Compare a fast tap with a slow one by turning the tap. New bill starts again at zero.', [(0, 0, 6, 2), (6, 0, 6, 2), (0, 2, 6, 2), (6, 2, 6, 2)])
    p.widget('Price per litre', 'slider', minimum=.05, maximum=1, step=.05, initial=.2).widget('New bill', 'button').widget('Litres used', 'info', initial=0).widget('Cost', 'info', initial=0)
    p.setup.append(reset)
    p.loop = [condition(clicked('New bill'), reset), assign('volume', total), output('Litres used', rounded(volume)), output('Cost', rounded(op(volume, '*', slider('Price per litre')))), wait(.25)]
    yield p

    p = Project('filler', 95, 'Automatic Tank Filler', 'The tap is already open, but the water valve is closed. Choose a target and press Start in Dashboard. Relay Port 1 opens the valve and closes it when the Flow Meter has counted enough water. Stop filling closes it early. Press Empty on the tank before filling again.', [(0, 0, 4, 2), (4, 0, 4, 2), (8, 0, 4, 2), (0, 2, 8, 2), (8, 2, 4, 2)], tap=20, on=True, use_valve=True)
    p.widget('Target (L)', 'slider', minimum=1, maximum=9, step=1, initial=5).widget('Start', 'button').widget('Stop filling', 'button').widget('Filled (L)', 'gauge', maximum=10).widget('Valve open', 'led')
    p.setup += [valve(False), reset, assign('filling', False)]
    fill = var('filling')
    p.loop = [condition(clicked('Start'), sequence(reset, assign('filling', True))), condition(clicked('Stop filling'), assign('filling', False)), assign('volume', total),
              condition(op(volume, '>=', slider('Target (L)')), assign('filling', False)), valve(fill), output('Filled (L)', volume, 'gauge'), output('Valve open', fill, 'led'), wait(.1)]
    yield p

    p = Project('budget', 96, 'Daily Water Budget', 'Choose a daily limit in Dashboard, then turn the tap in Simulation. When the limit is used up, Relay Port 1 closes the valve and the water stops even though the tap is open. New day gives you the full amount again.', [(0, 0, 6, 2), (6, 0, 6, 2), (0, 2, 4, 2), (4, 2, 4, 2), (8, 2, 4, 2)], tap=12, use_valve=True)
    p.widget('Daily limit (L)', 'slider', minimum=1, maximum=10, step=1, initial=3).widget('Used (L)', 'gauge', maximum=10).widget('Litres left', 'info', initial=0).widget('Water allowed', 'led').widget('New day', 'button')
    p.setup.append(reset)
    p.loop = [condition(clicked('New day'), reset), assign('volume', total), assign('left', op(slider('Daily limit (L)'), '-', volume)), condition(op(var('left'), '<', 0), assign('left', 0)), assign('allowed', op(var('left'), '>', 0)),
              valve(var('allowed')), output('Used (L)', volume, 'gauge'), output('Litres left', rounded(var('left'))), output('Water allowed', var('allowed'), 'led'), wait(.1)]
    yield p

    p = Project('leak', 97, 'Leak Detective', 'The tap is off, but the pipe has a small leak. A small flow that lasts longer than the waiting time is a leak: Relay Port 1 closes the valve and the light comes on. To mend it, untick Leak on the pipe and press Check again. Then open the tap to see normal use.', [(0, 0, 8, 3), (8, 0, 4, 3), (0, 3, 4, 2), (4, 3, 4, 2), (8, 3, 4, 2)], leak=True, use_valve=True)
    p.graph('Flow (L/min)', 200).widget('Status', 'info', initial='No water flowing').widget('Waiting time (s)', 'slider', minimum=3, maximum=20, step=1, initial=6).widget('Leak found', 'led').widget('Check again', 'button')
    p.setup += [assign('leak', False), assign('seconds', 0)]
    leak, seconds = var('leak'), var('seconds')
    small = op(op(flow, '>', 0), 'and', op(flow, '<', 3))
    p.loop = [condition(clicked('Check again'), sequence(assign('leak', False), assign('seconds', 0))), assign('flow', rate), assign('status', 'No water flowing'), condition(op(flow, '>', 0), assign('status', 'Water is being used')),
              condition(small, sequence(assign('seconds', op(seconds, '+', .25)), assign('status', 'Small flow: checking')), assign('seconds', 0)),
              condition(op(seconds, '>=', slider('Waiting time (s)')), assign('leak', True)), condition(leak, assign('status', 'Leak! Valve closed')),
              valve(op(leak, '==', False)), output('Flow (L/min)', flow, 'graph'), output('Status', var('status')), output('Leak found', leak, 'led'), wait(.25)]
    yield p

def main():
    path = ROOT / 'blocks/python-examples.json'
    catalog = {k: v for k, v in json.loads(path.read_text(encoding='utf-8')).items() if not k.startswith('demo-flow-')}
    for p in build(): catalog[p.id] = p.write()
    path.write_bytes(z.json_bytes(catalog))
    print('Built 6 water examples; catalogue has', len(catalog))

if __name__ == '__main__': main()
