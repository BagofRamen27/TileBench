import json
from pathlib import Path
from engine import generate, replay, VERSION



def render(folder,rows,stats):
    games = []
    for row in rows:
        if row['generator_version'] != VERSION:
            raise ValueError('Generator version mismatch')
        b = generate(row['layout'],row['board_seed'],row['generation_mode'])
        history = json.loads(row['history'])
        frames = [state.moves() for state in replay(b,history)]
        games.append(dict(agent=row['agent'],seed=row['board_seed'],trial=row['trial'],
                          outcome=row['outcome'],slots=b.slots,faces=b.faces,
                          moves=history,legal=frames))
    template = Path(__file__).with_name('viewer.html').read_text(encoding='utf8')
    live = Path(__file__).with_name('simulation.html').read_text(encoding='utf8')
    start = live.index('<script id="tile-art">')
    art = live[start:live.index('</script>',start)+9]
    template = template.replace('<!--TILE_ART-->',art)
    data = json.dumps([games,stats]).replace('<',r'\u003c')
    (folder/'index.html').write_text(template.replace('/*DATA*/null',data),encoding='utf8')


