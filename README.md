# character-body

Модуль тела персонажа с настраиваемыми пропорциями, скелетом и позами.

[Инструкция по запуску](./docs/INSTRUCTION.md)

Контактная цепь: `scripts/surfaceRig/links.py` (Body до объединения), проверка `python scripts/surfaceRig/verify_links.py <путь к blend>`. Пять костей Kinetica.Link.01–05, поля Geometry Nodes и `PhysicsSchema.grab.module.linkRig` для Studio. Не запускайте прежние миграции arc.py/contact_arc.py поверх новой модели.

### Response v2
Источник: `Body.blend` → `scripts/surfaceRig/response.py` (уже применён после links.py) → сборка Anatomia. `Shape.Length` и `Shape.Pose` управляются драйверами. Узлы Support · Rest / Contact и Kinetica · Pelvis / Motion выполняются в Blender; для поворота воспроизводите анимацию BodyRig с первого кадра. Проверка: `python scripts/surfaceRig/verify_response.py <файл.blend>`.

FBX не исполняет GN. Параметры `PhysicsSchema.grab.module.response` дублируются в `BodySchema.physics`. Общая реализация для JS: `character-body/response`. GN использует исходную топологию, Blur Attribute, луч и критическое затухание за кадр; JS — расстояния на текущей форме, взвешенное сглаживание и дискретный решатель контактов. Это не покадрово идентичные симуляции. Для старых моделей нужен предыдущий адаптер.

### Kinetica · Regions — Body 1.28 / Anatomia 0.9.18
Семь полей Soft.*: Glute.L/R, Thigh.L/R, Arm.L/R, Abdomen. В Blender: модификатор Kinetica · Regions до скелета. В FBX: PhysicsSchema.regions и BodySchema.physics.regions (веса, кость, чувствительность, предел, связь с пропорциями). В редакторе: «Рука», наклон, «Проверить инерцию». Это распределённое смещение поверхности, не объёмный расчёт и не столкновения с мебелью. В Blender нагрузка берётся с BodyRig; в игровом FWS — с соответствующих костей. Генератор Body: scripts/surfaceRig/regions.py, проверка: verify_regions.py <blend>.

### Kinetica · Локальный захват
Рука тянет участок по расстоянию вдоль сетки. В Blender центр задаётся индексом Point.*; в редакторе — точкой на треугольнике. Инерция действует на всю зону.

### Рука → Ущипнуть / Захват
Щипок: локальный, с передачей движения на ягодицу (34%) и грудь (42%). Захват: по всей маске, кроме рук и бёдер. В Blender: Kinetica · Regions → Whole, Point.*, Pinch.Breast.L/R. Штатные каналы Breast.L/R оставлены для независимого движения груди.

Живот · Беременность 0→100%: в стороны, вверх и наружу 10→100%, внутрь 100→10%, вниз 10%. Применяется к динамическим смещениям.

Размер груди 0→50%: оттягивание рукой 10→100%, далее 100%. Инерция и гравитация независимы.
