# Запуск character-body

## Studio

Кнопка ↷ на левой панели открывает «Наклон персонажа» (0–180°). «Стоя» возвращает вертикальное положение. Наклон действует независимо от камеры. В Blender для такого наклона вращайте объект `BodyRig` по оси X от 0 до 180°.

В верхней панели «Сетка» показывает рёбра поверх непрозрачной формы, «Каркас» — линии без заливки, включая обратную сторону.

Распакуйте архив целиком. Откройте `Body-Studio.html` из корня модуля в браузере с поддержкой WebGL 2. Устанавливать Node.js, Python или Blender для этого не нужно.

## Blender и FBX

- В Blender 5 откройте `reference/models/body/Blender/Body.blend`. Для встроенной панели разрешайте выполнение скриптов только в доверенных файлах.
- Для импорта в другой редактор выберите `reference/models/body/FBX/Body.fbx`.
- Сохраняйте папку `reference/models/body/Textures/` рядом с `Blender/` и `FBX/`. Если текстуры не найдены, выберите в Blender «Файл → Внешние данные → Найти отсутствующие файлы» и укажите `Textures/`.

## Подключение к Three.js

Установите локальный пакет и `three` в проекте приложения. Раздавайте содержимое `reference/models/body/` по адресу `/assets/body/` без изменения вложенных папок. В модуле с готовой сценой `scene` выполните:

```js
import * as THREE from 'three';
import { FBXLoader } from 'three/addons/loaders/FBXLoader.js';
import { createBody } from 'character-body';

const plugin = createBody({ THREE, FBXLoader });
const model = await plugin.build({
  baseURL: new URL('/assets/body/', location.origin)
});
scene.add(model.group);
```

## Проверка

В корне модуля выполните `npm test` с Node.js 20.19 или новее.

Для проверки контрольных сумм выполните `npm run check:model`. Если вы отредактировали готовый `.blend`, сохраните его и выполните `npm run sync:model`, чтобы заново экспортировать FBX и встроить модель в Studio. Для этого нужны Python с `bpy`, NumPy и Node.js.
