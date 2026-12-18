import os,json,wave,io,inspect,tempfile
from pathlib import Path
import score,cartoon
from unittest.mock import patch
from importlib.util import spec_from_file_location,module_from_spec
s=spec_from_file_location('baseline','../source/score.py');orig=module_from_spec(s);s.loader.exec_module(orig)
def fixture(m):
 import numpy as np
 b=io.BytesIO()
 with wave.open(b,'wb') as w:
  w.setparams((1,2,48000,0,'NONE','NONE'))
  w.writeframes((np.sin(np.arange(8000)*.04)*24000).astype('<i2').tobytes())
 with tempfile.TemporaryDirectory() as path,patch.object(m,'performance',return_value=(b.getvalue(),[])):
  def go():m.sound(dict(lines=[(0,'A')],voices=[0]),Path(path))
  go();cached=next(x for x in Path(path).glob('*.wav') if x.name!='audio.wav')
  cached.write_bytes(b'torn');go();assert cached.read_bytes()==b.getvalue()
  go();assert m.performance.call_count==2
try:fixture(orig)
except (ValueError,EOFError,wave.Error) as e:print('baseline corrupt WAV reproduced',type(e).__name__)
else:raise AssertionError('baseline')
fixture(score);print('patched short sound OK',flush=True)
os.environ['RENDER']='1'
story=json.load(open('../source/story.json'));story['lines']=story['lines'][:1]
folder=Path('probe');folder.mkdir(exist_ok=True);cartoon.produce(story,folder);print('render OK')
