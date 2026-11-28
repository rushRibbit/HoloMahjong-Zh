# Holo 麻将简体中文补丁

适配《ホロライブ麻雀 -ホロじゃん-》**Windows 1.0.0（日文版）**的非官方离线显示补丁。它修改的是本地文字和部分贴图，日语配音、对局规则和账号数据不变。

**[下载 v0.5.3 汉化补丁](https://github.com/rushRibbit/HoloMahjong-Zh/releases/tag/v0.5.3)** · 在发布页的 **Assets** 下载 **HoloMahjong-Zh-v0.5.3.zip**，不要下载 GitHub 自动生成的 Source code 压缩包。

## 游戏内实机截图

### 人物资料

![夏色祭人物资料简体中文](screenshot-character-profile.jpg)

### 每日任务

![每日任务的条件和完成标记](screenshot-daily-missions.jpg)

### 道具详情

![常驻抽卡券的中文详情弹窗](screenshot-item-details.jpg)

## 汉化范围

- 大厅按钮、底栏、开服活动及部分成就徽章。
- 角色资料、大厅台词、语音列表、任务和成就正文。
- 73 个道具条目，包括抽卡券、货币、礼盒、书签和赠礼。

部分台词为机翻，尚未逐句审校；网页公告和未覆盖的图中文字仍以原文显示。

## 安装与回滚

1. 安装官方 Windows 1.0.0 游戏，进入大厅一次后退出。想汉化活动和成就徽章，可先打开相关页面让游戏缓存贴图。
2. 安装 [BepInEx 6 Windows x64 IL2CPP](https://builds.bepinex.dev/projects/bepinex_be) 和 [XUnity.AutoTranslator BepInEx IL2CPP 版](https://github.com/bbepis/XUnity.AutoTranslator/releases)。本机测试的是 BepInEx 6.0.0-be.793 与 XUnity.AutoTranslator 5.6.3 系列。装好后先运行游戏一次再退出。
3. 安装 Python 3.12 x64。解压 Release 下载包，在解压目录打开 PowerShell 执行（把路径换成自己的游戏目录）：

       py -3.12 -m pip install -r .\requirements.txt
       py -3.12 .\install.py "D:\Games\HoloMahjong"

4. 正常启动游戏。若安装时提示可选贴图未缓存，进入对应页面后退出游戏并重跑安装命令。
5. 在安装命令末尾加 --verify 可只读校验；加 --uninstall 可从安装前的备份回滚。执行安装和回滚时请关闭游戏。

安装器会使用本地译文并关闭外部翻译端点。贴图以差分发布，安装时从玩家本机的游戏资产重建并校验。仓库和发行包均不包含游戏本体、原始数据库、完整图集、存档或日志。

## 源码结构

| 文件 | 用途 |
| --- | --- |
| [install.py](install.py) | 在本机读取游戏资产、校验并应用差分，生成本地词表，支持回滚 |
| [AtlasLocalizer.cs](AtlasLocalizer.cs) | BepInEx 插件源码，只替换内存中的显示贴图 |
| [Build-Localizer.ps1](Build-Localizer.ps1) | 用本机 .NET SDK 及已安装游戏的 BepInEx interop 程序集编译插件 |
| [requirements.txt](requirements.txt) | 安装器的 Python 依赖 |

光克隆源码不能直接安装补丁：安装所需差分与译文数据随 **Release ZIP** 分发。构建插件前需先运行装好 BepInEx 的游戏，让它生成 interop 程序集。

游戏及原始素材归 COVER Corporation 和 Aiming Inc. 所有。汉化方法参考了 [holojong-patcher](https://github.com/abdulyasir100/holojong-patcher) 的英文项目。
