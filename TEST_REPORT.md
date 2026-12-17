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

## 9.2 local

23 теста *_test.py и семь tests/test_router.py прошли. Все 15 ролей проверены на формирование запроса с тестовым транспортом. Реальная модель Developer Agent одна, локальная Qwen3 через FreeLLMAPI. Ответ на проверку clipper содержал сомнительное замечание про NaN — ручная проверка подтвердила существующий отказ для start и end. Изменения модели не применялись. Резерв между разными моделями проверен только на тестовом транспорте. В Bubblewrap реально прошли два теста каждого из двух модулей. Проверены отказ для неизвестного модуля, подмена хэша и запрет на Render.

npm test, tests/mobile.py, tests/webkit.py и tests/video_quality.py выполнены. WebKit 390 px — воспроизведение, загрузка MP4, прослушивание, Developer, восстановление двух сцен. При одновременной нагрузке первый тест прослушивания не уложился в 12 с. Повтор отдельно с ожиданием до 45 с прошёл. /research HTTP 502, браузерный резерв GitHub сработал. Односекундные экспорты с видео 1,5×, голосом, музыкой и субтитром прошли FFprobe в форматах 1080×1920/60, 1920×1080/25, 2160×3840/24 и 3840×2160/30. Это вывод с масштабированием. Полное сочетание всех параметров не проверялось.

ERR-Star-2.mp4 — H.264 1080×1920 24 fps, 887 кадров, 36,958 с, AAC 48 кГц, 30 673 846 байт. 11 непустых последовательностей фонем с суммой длительностей по числу отсчётов каждой записи. Полное декодирование без ошибок, пик −2,2 dB, среднее −17,6 dB, blackdetect от 0,2 с и silencedetect от 1 с на −46 dB без срабатываний. Просмотрены четыре кадра. Разборчивость, естественность и визуальная точность произношения носителем не подтверждены. Проверка производственного сайта ограничена защищённым ответом 401 версии 9.1.

## 9.2 · проверка Render
Теги backup-v9.1 и checkpoint-ba5e426 опубликованы. Деплой 9be47a6 получил live. Маркер сайта 9.2, Basic 401 без входа. Запрос каталога от сервера с его собственным ключом дал invalid_key. FREE_MODELS и FREE_CHAT_FALLBACKS отсутствовали в списке переменных. Содержимое секретов не запрашивалось.

Дополнительный тест render_check.py запускается внутри процесса приложения при отсутствии маркера на диске. Временно загружает только отсутствующие файлы ISSAI с закреплённой ревизии, проверяет SHA-256. Выполняет защищённые запросы ASGI без внешней генерации, не сохраняет пользовательские запросы. На свободном диске после очистки при очередном старте повторится. Локальная проверка с RENDER=true дала Range 206, запрет Developer 403, речь 200 и двухсекундный MP4 200. Это ещё не результаты удалённой проверки.
