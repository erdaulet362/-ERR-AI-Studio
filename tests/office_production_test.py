import io, json, subprocess, tempfile, unittest, wave
from pathlib import Path
from PIL import Image
import office_production as op

def image(*args):
    b=io.BytesIO();Image.new('RGB',(320,180),(20,40,80)).save(b,'PNG');return b.getvalue()

def speech(*args):
    b=io.BytesIO()
    with wave.open(b,'wb') as w:
        w.setparams((1,2,24000,0,'NONE',''));w.writeframes(bytes(24000*2))
    return b.getvalue()

class ProductionTests(unittest.TestCase):
    def test_real_ffmpeg_artifacts(self):
        payload={'project':'Test','ratio':'16:9','resolution':'720p','voice':'Kore',
                 'scenes':[{'visual':'Blue room','narration':'Сәлем, әлем.','sec':2}]}
        events=[]
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)/'job'
            manifest=op.produce(payload,folder,lambda *x:events.append(x),image,speech,lambda _:None)
            self.assertEqual(manifest['duration'],2)
            for name in ('video.mp4','subtitles.srt','subtitles.vtt','manifest.json'):
                self.assertTrue((folder/name).is_file(),name)
            streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',folder/'video.mp4']))['streams']
            self.assertEqual((streams[0]['width'],streams[0]['height']),(1280,720))
            self.assertEqual(streams[0]['codec_name'],'h264')
            self.assertEqual(streams[1]['codec_name'],'aac')
            self.assertIn('Сәлем, әлем.',(folder/'subtitles.srt').read_text())
            self.assertEqual(events[-1],('done',1,1))

if __name__=='__main__':unittest.main()
