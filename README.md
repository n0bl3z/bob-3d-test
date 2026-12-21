# bob-3d-test

Тестовый проект для 3D-моделирования и рендеринга с помощью **Bob** (`bob` CLI + MCP `bob`).

## Быстрый старт

```bash
# Быстрая проверка геометрии и превью (400px, 8 spp)
./scripts/build.sh scenes/workbench_lamp.pipe --preview

# Полный билд: GLB-сцена + path-traced PNG (960x540, 48 spp)
./scripts/build.sh scenes/workbench_lamp.pipe
```

## Структура

- `scenes/` — исходники 3D-сцен в формате `.pipe` (Bob-Pipe / Sculta-Pipe)
- `out/` — готовые `.glb`, `.stl`, `.obj` и рендеры `.png`
- `scripts/build.sh` — обёртка для проверки, экспорта и рендера одной командой

## Полезные команды

```bash
bob spec               # краткий справочник языка
bob spec all           # полная спецификация (материалы, свет, анимация, CLI)
bob eval --scene --json --out out/model.glb --render out/model.png scenes/workbench_lamp.pipe
```
