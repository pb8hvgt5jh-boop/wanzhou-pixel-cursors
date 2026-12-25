# 挽昼 · Wanzhou Pixel Cursors

《绝区零》挽昼三形态主题的 **Windows 动态像素光标**。非官方同人项目，采用 AI 辅助像素美术和自制动画编码，包含艾尔妲、林德薇恩、德蕾琪娜三种角色表现。随着系统指针状态变化，角色会呈现眨眼、挥手、等待、小跑、思考和跳跃等动作。

![三形态与 17 种光标预览](docs/preview.png)

![实际光标动态预览](docs/motion.gif)

## 下载与安装

下载 [V4 精修版 ZIP](dist/Wanzhou-Pixel-Cursors-v4-Polished.zip)，完整解压后进入 `Wanzhou-Pixel-Polished-Cursors`。

- 双击 `Install-Animated.cmd` 安装动态方案。
- 如希望更大，可使用 `Install-Large.cmd`，优先尝试 96 / 64 px 动态封装。
- 如果动画不兼容，使用 `Install-Static.cmd`。
- `Check-Animated.cmd` 仅检测动画；`Restore-Previous.cmd` 恢复首次安装前的指针设置。
- 一次安装即可；通过 Win + R 输入 `main.cpl`，在“指针”中切换已保存的方案。

安装器在当前用户范围内保存文件和指针方案，不需要后台进程或管理员权限。安装前会逐个调用 Windows 原生光标加载 API 验证。若出现错误，可查看解压目录内的 `Compatibility-Report.txt`；分享日志前请检查是否包含私人路径。实际显示尺寸由 Windows 系统缩放和辅助功能决定。

## 特性

- 17 种 Windows 原生指针状态，每种提供独立循环动画和静态备选。
- 3 种角色形态，54 个像素角色姿态；17 组时间轴共 147 帧（包括重复帧），48 px 下共 86 个状态内不同帧。
- 32 / 48 / 64 px 多尺寸封装和 32 / 48 / 64 / 96 px 单尺寸兼容封装；固定精确点击热点、硬透明边缘。
- V4 增加呼吸、半眨眼、挥手与跑步过渡、蓄力轻跳，优化箭头和沙漏。
- 无额外常驻软件；Windows 根据指针类型切换动画，并非全局点击事件监听。

![V3 与 V4 对照](docs/v3-v4.png)

## 工程结构

| 文件 | 用途 |
| --- | --- |
| `assets/` | 生成式 AI 辅助制作的三张角色姿态表 |
| `build.py` | 像素帧提取、角色动作时间轴、指针热点、CUR/ANI 二进制编码与预览生成 |
| `validate.py` | RIFF/ACON、CUR、帧序列、透明度、热点、跨尺寸一致性和 ZIP 校验 |
| `Wanzhou-Pixel-Polished-Cursors/` | 安装器源文件；构建后生成 17 个 CUR、85 个 ANI（五种兼容封装），预构建文件已包含于 ZIP |
| `dist/` | 用户直接下载的 V4 安装包 |
| `docs/` | 动态预览、全状态预览、版本对比 |

### 从源码构建

建议 Python 3.10+，并安装 Noto Sans CJK 字体（生成预览时使用；默认路径适合 Debian/Ubuntu）。字体路径可通过 `CURSOR_FONT_REGULAR` 和 `CURSOR_FONT_BOLD` 环境变量指定。

```bash
python -m pip install -r requirements.txt
python build.py
python validate.py
```

第二步生成原生光标文件；第三步执行结构校验并在根目录生成 ZIP。静态结构校验不能替代 Windows 实机加载验证，后者由安装器进行。预构建的 ZIP 无需安装 Python。

## 关于与致谢

本项目是个人非官方、非商业同人创作，并非 HoYoverse 官方产品。角色、名称和原设定等相关权利归原权利方所有；本仓库并不授予任何第三方角色美术的授权。AI 辅助制作及项目脚本由本项目独立整理，未复用下述光标包的角色素材。

设计思路参考：[LisSweetie Genshin Impact 2 Cursors](https://www.rw-designer.com/cursor-set/genshin-impact-2) 的紧凑像素构图、[Glass Glow](https://muselinn.github.io/glass-glow-cursors/) 的多尺寸与分状态动画、[Miku Cursor Engine](https://www.cursorengine.com/cursor/UjaPaUmFk48nI0ZrU9KEj) 的角色主题指针表现。感谢这些创作者的灵感。
