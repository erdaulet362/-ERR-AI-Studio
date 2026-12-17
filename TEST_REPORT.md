# V9.1 · Codex, база faf9e9a

- python3 -m unittest discover -s tests -p '*_test.py' и python3 tests/test_router.py — 18 + 7 успешно. В этих проверках ответы шлюза подменены транспортом теста. Проверены фильтры, ошибки авторизации, лимиты и выбор резерва. Синтаксис app.js, workspace.js, studio.js проверен node --check.
- tests/gateway_live.py — в отдельной локальной сети поднят настоящий сервер FreeLLMAPI 08514c9 с in-memory SQLite и локальным CPU-провайдером integration/provider.py. Сценарий Qwen HTTP 200, WAV Piper HTTP 200 (112172 байта). Неразрешённая модель изображений HTTP 403. Изображение не генерировалось.
- npm test — экспорт двух ориентаций Full HD, декодирование, длительности, H.264/AAC. tests/queue_check.py — две задачи, пауза, отмена, продолжение, получение MP4, SRT, VTT, JPEG.
- public/star.mp4 — ffprobe 1080×1920, 24 fps, 890 кадров, 37.083 с, 12691151 байт, H.264/AAC 48 кГц. 11 реплик. Первичный клип и повторный рендер могут различаться по длительности.
- tests/webkit.py и tests/mobile.py — WebKit 390 px, выбор модели, просмотр и скачивание клипа, три языка, озвучка, предпросмотр, экспорт, копия и восстановление двух сцен. /research ответил 502, резервный поиск GitHub в браузере сработал.
- Реальный iPhone, качество произношения носителем и генерация через закрытый Render не проверены. Успешная проверка каталога не доказывает доступность генерации.

## Архив

./mnt/data/err_v5/tests/media_test.py:7: DeprecationWarning: Image.Image.getdata is deprecated and will be removed in Pillow 14 (2027-10-15). Use get_flattened_data instead.
  im=Image.new('RGB',(2,1));im.putdata([(0,177,64),(30,20,10)]);b=io.BytesIO();im.save(b,format='PNG');c=TestClient(app,headers={'x-studio':'1'});r=c.post('/api/media/chroma',files={'file':('a.png',b.getvalue(),'image/png')});self.assertEqual(r.status_code,200);self.assertEqual(list(Image.open(io.BytesIO(r.content)).getdata())[0][3],0);self.assertEqual(list(Image.open(io.BytesIO(r.content)).getdata())[1][3],255)
............
----------------------------------------------------------------------
Ran 13 tests in 0.235s

OK

V6: 15 unit tests passed via python -m unittest discover -s tests -p "*_test.py"; node --check public/workspace.js passed. No browser, live provider or video render tests.

V7: 16 unit tests passed; workspace.js syntax passed. Scheduled text jobs dispatch atomically when STUDIO_WORKER=1; live provider and browser not tested. No video generated.

## V8
Transcript-based clip suggestions via POST /api/clipper/suggest (segments with start, end in seconds and text; target 10–60 seconds). Deterministic duration and word-density heuristic, not AI virality prediction. No transcription, cutting, rendering or UI integration added. 18 unit tests passed; live providers and browser remain unverified.
