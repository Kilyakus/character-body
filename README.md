# character-body

Модуль тела персонажа с настраиваемыми пропорциями, скелетом и позами.

[Инструкция по запуску](./docs/INSTRUCTION.md)

Контактная цепь: `scripts/surfaceRig/links.py` (Body до объединения), проверка `python scripts/surfaceRig/verify_links.py <путь к blend>`. Пять костей Kinetica.Link.01–05, поля Geometry Nodes и `PhysicsSchema.grab.module.linkRig` для Studio. Не запускайте прежние миграции arc.py/contact_arc.py поверх новой модели.

### Response v2
Источник: `Body.blend` → `scripts/surfaceRig/response.py` (уже применён после links.py) → сборка Anatomia. `Shape.Length` и `Shape.Pose` управляются драйверами. Узлы Support · Rest / Contact и Kinetica · Pelvis / Motion выполняются в Blender; для поворота воспроизводите анимацию BodyRig с первого кадра. Проверка: `python scripts/surfaceRig/verify_response.py <файл.blend>`.

FBX не исполняет GN. Параметры `PhysicsSchema.grab.module.response` дублируются в `BodySchema.physics`. Общая реализация для JS: `character-body/response`. GN использует исходную топологию, Blur Attribute, луч и критическое затухание за кадр; JS — расстояния на текущей форме, взвешенное сглаживание и дискретный решатель контактов. Это не покадрово идентичные симуляции. Для старых моделей нужен предыдущий адаптер.
