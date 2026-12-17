## 9.2-local · только в приватной сборке

[Контрольная точка и ограничения](CHECKPOINT.md) · [49 разделов](MASTER_49_STATUS.md) · [Проверки](TEST_REPORT.md). Добавлены Developer Agent с изолированными тестами, метки фонем, новый микс, экспорт и профили ролей. Исходные инструкции 9.1 ниже.

# V9.1

- public/app.js, studio.js и workspace.js используют прежний интерфейс. Настройки и черновик мультфильма находятся в localStorage, проекты редактора в IndexedDB. Серверные проекты Workspace в SQLite хранятся отдельно.
- server.py и security.py обслуживают персональный FastAPI. free_router.py проверяет каталог и ограничивает выбор. /api/status возвращает раздельные списки, /api/router/status сохраняет плоский список чата Workspace. live_verified относится к каталогу.
- foundation, studio_ops, automation, planning, master_tools, media_tools и clipper_api сохраняют существующие API. STUDIO_WORKER=1 включает планировщик текстов. Одна реплика и один процесс Uvicorn.
- jobs.py ведёт отдельную очередь мультфильмов в STUDIO_DATA/queue.sqlite. Один исполнитель, до четырёх активных запросов, прогресс по репликам и кадрам. Пауза на контрольной точке. После перезапуска прерванный рендер начинается с первого кадра, кэш WAV сохраняется для того же задания.
- story.json → voices.py → score.py → cartoon.py → FFmpeg → FFprobe → MP4, JPEG, SRT и VTT. video.py сохраняет отдельный редактор собственных файлов. Для рендера нужны локальные ресурсы. Генерация текста через шлюз независима.
