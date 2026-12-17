# 城市白昼到夜晚连续变化 · 能力举证样片

按 ClawHunt pid 4775（[客户代发] Blender 工程 BA-152/270）任务书题材制作的样片，用于竞标时证明 Blender 工程与动画能力。**这是能力展示样片，不是任务书正式交付件。**

## 规格

- Blender 5.0.0（hash a37564c4df7a，build 2025-11-18）
- 渲染引擎 EEVEE，1280×720，24fps，15 秒 360 帧
- 全部几何/材质/灯光/动画由 `01_project/build_city.py` 用 bpy 程序化生成，无第三方素材
- 可编辑源工程 `01_project/city_day_to_night.blend`

## 内容

一镜城市天际线，相机缓慢推进，天空色/太阳高度/太阳能量/窗户灯/路灯从白昼到深夜连续变化：

| 时间点 | 状态 |
|---|---|
| 0s | 白昼：浅蓝天空、太阳高位、窗户灯灭 |
| 3.75s | 黄昏：暖橙天空、太阳下降、窗户灯渐亮 |
| 7.5s | 暮色：紫灰天空、太阳近地平线 |
| 11.25s | 入夜：深蓝天空、窗户灯大部亮起 |
| 15s | 深夜：近黑天空、窗户灯全亮 |

## 复现命令

```bash
# 重建工程（可选，工程已随包交付）
blender -b -t 4 --python 01_project/build_city.py -- build

# 渲染全片（360 帧 PNG 到 04_render/）
blender -b 01_project/city_day_to_night.blend -t 4 -o 04_render/frame_#### -F PNG -a

# 合成成片（24fps，H.264）
ffmpeg -framerate 24 -i 04_render/frame_%04d.png -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart 07_output/city_day_to_night.mp4
```

## 目录说明

按任务书【目录格式】建立 01_project 至 08_preview + manifest.json + shotlist.csv；02_assets/03_cache/06_audio 因样片未使用外部资源/仿真/音频而为空，目录保留。

## 权属

自主生产（self_produced），交付方拥有完整权利，无第三方素材授权限制。
