# 战争雷霆研发计算器 · 全科技树

静态单页站点：`index.html` 为构建产物（`python build_final.py` 由 `index_template.html` + `data/merged.json` 生成）。

- 科技树 / 研发路径 / 目标装备研发点与银狮估算、可自选已研发载具
- 中英文自动检测与切换
- 10 个国家的背景：飘动国旗 + 4 人油画人物组合横幅（`assets/figs/strip_<nat>.png`，透明 PNG）
  - 页面内 🖼 弹窗可为单个槽位上传自定义图片（存本机 IndexedDB，覆盖内置横幅）

## 本地预览
直接打开 `index.html`，或 `python -m http.server`。

## 部署
纯静态：把仓库根目录（需要 `index.html` 与 `assets/tt`、`assets/figs`）作为站点根即可
（GitHub Pages：Settings → Pages → Branch `main` / root，或 `dist/` 目录）。
