# Технический аудит ROKAS · 01

## Точка отсчёта и границы

- GitHub: публичный `timurkamurka11/Rokas`. Ветка по умолчанию `main` = `58e235a7ddbd7d61e727eda5c13b7768b570e0c0`. `development` = `5e494f188b90bdb6916e8e78e35ac38509bd0bce`, защищена рабочим регламентом, не трогалась.
- Каноническая staging по `AGENTS.md`: `integration/rokas-unified` = `10e714bbbea8d1ec1e34e998cbe9f00038054de7`, дерево `f64e1091183525ba67eace7ab6d138e8da164cec`, дата 28.09. В отдельной локальной копии создана `helpi/asset-pipeline-20261207` именно от этого снимка.
- Сравнение: `r11-finished-ui` = `4ce87ea23784c022b83882faab1ad45f03bee46a`, дата 08.10. Отдельный checkout для чтения, не интегрирован. 1005 и 2215 отслеживаемых путей соответственно. 269 и 705 MiB в Assets. Не выдаю удалённый R11 за BAT-установленную копию на Windows; локальные изменения и синхронность с текущим ПК неизвестны.
- Открытые draft PR [#15](https://github.com/timurkamurka11/Rokas/pull/15), [#16](https://github.com/timurkamurka11/Rokas/pull/16), [#17](https://github.com/timurkamurka11/Rokas/pull/17), [#18](https://github.com/timurkamurka11/Rokas/pull/18) указывают на параллельные работы и частично BAT-only изменения. Ничего из них не перенесено. Для точного SHA канонической ветки GitHub не вернул запусков Actions с событием push; это не суждение обо всех workflow. Существующий Unity CI в файле ориентирован на development или ручной запуск. Не запускал его.
- `ProjectVersion.txt`: обе копии 6000.3.19f1; R11 указывает ревизию 7689f4515d75. `Packages/manifest.json`: Input System 1.20.0, Test Framework 1.4.6, uGUI 2.0.0, Yarn Spinner 3.1.2 по Git. URP отсутствует в manifest и lock обоих снимков; в R11 `GraphicsSettings.asset` содержит `m_CustomRenderPipeline: {fileID: 0}`. Не подключать URP/Lit по умолчанию. Built-in на GitHub подтверждён конфигурацией R11, пайплайн на ПК отдельно не проверен.
- `README.md` рекомендует development и упоминает автоматическую атаку; это не текущий контракт интеграции. Не брать README за единственный источник.

## Карта существующих подсистем

| Подсистема | Что видно в текущей реализации | Доказательство и граница |
|---|---|---|
| Запуск и Home | Bootstrap стартует видеопоследовательность и меню, читает профиль, запускает VN либо Home. Презентация собирается программно. | `ProjectSettings/EditorBuildSettings.asset`, `Assets/Rokas/Scenes/Rokas.unity`, `Assets/Rokas/Scripts/Presentation/RokasBootstrap.cs`, `RokasView.cs`. Старт и визуал реально не запускались. |
| VN и сообщения | Yarn, отдельный контроллер intro и прогресс; редакторская мастерская и runtime-подача разделены. | `Assets/Rokas/Resources/VN/Intro/VnIntro.yarn*`, `VnIntroController.cs`, `VnIntroProgress.cs`, `MessagesYarnController.cs`, `VnUiWorkshop/`. Изменения VN не делались. |
| Гильдия и контракт | Первый контракт data-driven, по ID `contract_subway_001`; согласие, портал, вход в encounter, возврат, оплата проходят через Core. | `Resources/FirstContract.json`, `GameSession.cs`, `ContractService.cs`, `EconomyService.ClaimPayment`, `Presentation/ContractPanels.cs`. Реальная цепочка Unity PlayMode не проверялась. |
| Бой | Существуют Legacy/ReactiveTurns контуры, очередь, волны, реакции, задержки, бой с восемью врагами и checkpoint. В R11 есть отдельное покрытие Throw. | `Core/ReactiveTurns/`, `ReactiveEightEnemyDefinitions.cs`, `GameSession.EnterReactiveTestEncounter`, `ReactiveInputAdapter.cs`, `ReactiveMissionView.cs`; свежие C# проверки Core в обоих логах. |
| Оплата и профиль | `ReturnHome` и `ClaimPayment` используют транзакционные пути; файловый профиль, backup, защита будущей версии. | `GameSession.cs`, `SaveStore.cs`, `UnitySaveCodec.cs`; запуск Core подтверждает его тестовые случаи, не Unity-слой сохранения. |
| Боевые ассеты | Библиотека описывает модель, материал, клипы, высоту и yaw для Keiko, Mina и Yokai; визуальный объект создаётся в runtime. | `Resources/Combat/ReactiveCombatActorLibrary.asset`, `Presentation/ReactiveCombatActorVisual.cs`, `Art/CombatActors`. На каноническом снимке 15 FBX, нет tracked prefab; в R11 2 оружейных prefab. В двух деревьях не нашлось tracked путей с Swampers. Не расширять/подменять боевую модель без сверки нужного checkout. |
| Сборка | Core, Presentation и Editor разделены asmdef; есть EditMode, PlayMode, Serialization и VN Workshop тесты. | `Tests/Core/Rokas.Core.Tests.csproj`, `Assets/Rokas/Tests/`, `.github/workflows/{core-tests,unity-ci}.yml`. Player не собирался. |

## QA: свежие результаты

| Действие | Итог |
|---|---|
| Проверка исходных SHA, чистого дерева, `git diff --check`, сверка 199 удалённых refs до/после | PASS; remote refs совпали в двух снимках. |
| `python3 Tools/Helpi/run_core.py <repo> <sdk-root> <scratch-output>` | PASS на обоих SHA. В логах 49 и 50 строк PASS, включая итоговую строку; это не оценка числа Unity-тестов. |
| `python3 -m unittest discover -s Tools -p test_messages_asset_validation.py -v` | PASS: по 7 на каждом checkout. |
| `python3 Tools/validate_assets.py` | FAIL на обоих. Каноническая: 32 строки (4 GUID-ссылки, 25 «не HD», 3 WAV). Исторические 13 строк присутствуют, ещё 19 по сравнению со старым логом; это не новый diff Helpi. R11: 120 строк вывода, среди них повторяющиеся ссылки; 19 GUID, 94 HD-проверки, 7 WAV. Сырые логи приложены. |
| Blender CPU / существующий Yokai | PASS: 5 PNG 512 px + нативный PNG 2048 × 2048 RGBA. 3/4 кадр визуально проверен; 2K рендер ~16.4 с. |
| Unity import, Presentation compile, EditMode, PlayMode, Windows player | BLOCKED: Editor/активация не подтверждены. |

## Что брать следующим

1. **Блокер проверки:** подтвердить целевой SHA R11/BAT до любой интеграции в игру. Для входящих моделей пока подходит автономная обработка без изменений GitHub.
2. **P1, средняя уверенность:** проверить GUID TextMesh Pro при настоящем Unity-импорте, разделив ссылки на пакеты и действительно потерянные. Для R11 отдельно проверить повторяющиеся GUID в MainRoomOverlayWorkshop; не выдавать 19 сообщений за 19 уникальных дефектов.
3. **P2, подтверждено:** валидатор принимает иконки, weather masks и часть UI за фон и требует HD. Добавить узкие типовые правила с регрессиями, а не апскейлить десятки файлов. Проверить WAV по их назначению в Unity; моно или другой исходный формат не означает, что звук отсутствует.
4. **P2, подтверждено в Blender:** Yokai имеет 155 161 вершину, 310 643 треугольника, 65 костей, 1 UV-слой и action. Локальная геометрическая проверка нашла 1 открытое ребро и 2 ребра с более чем двумя гранями. Высота исходного FBX ~0.96 в Blender; библиотека запрашивает 2.7 в игре, это разные ступени масштабирования, не подтверждённый баг. Особенно важен профиль нагрузки при нескольких врагах; сначала реальный frame-time и draw calls, потом LOD или облегчённая копия.
5. **Новые ассеты:** первый Swamper отдельно от Yokai. Раздельно зафиксировать танка, хила и древнего босса с кристаллом; размеры/баланс не придумывать. Принять оригинал и лицензии, проверить риг/масштаб, экспорт, проверочный Unity-импорт. Не менять существующие GUID.

## Дополнительный практический прогон ассета
- `orbit-ffprobe.json`: 6.000 с, H.264, 384×384, 24 FPS, 144 кадра, полное декодирование без ошибок. Это вращение камеры вокруг модели, не тест боевой анимации.
- `roundtrip.log`: FBX → GLB → Blender сохранил один mesh, 310 643 треугольника, 65 костей и наличие одного action. Изменение трёх размеров менее 0.04%. Отдельно выявлено ограничение: экспортёр GLB обрезает веса до четырёх влияний на вершину и нормализует их. Нельзя считать такой экспорт эквивалентным по деформациям; проверить анимацию/позы перед выбором формата.
- Первый замер включал Blender-форму для отображения костей (Icosphere), не являющуюся частью модели. Тест повторён с отключёнными helper shapes; первый лог оставлен для прозрачности.
- SHA-256 исходного референсного FBX: `852710f1f407b0d7e39b4cb9be7fee42c361b95e9186a89d746e5e2b20a599ea`. В пакете JPG 2K, лист ракурсов и MP4; исходник остаётся в проекте.
