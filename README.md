<a id="fcitx5-雾凇拼音术语增强部署"></a>

<div align="center">

# rime-simplified-deploy

**Fcitx5 + Rime + 雾凇拼音的中英文与工程术语增强**

[特性](#特性) · [安装](#安装) · [快速开始](#快速开始) · [恢复](#恢复) · [测试](#测试)

</div>

面向 Linux 桌面的 **Fcitx5 + Rime + 雾凇拼音（rime_ice）**，把常用中文短语、英文单词以及机器人/AI 工程术语以独立词典挂载到现有方案。

部署保留雾凇拼音主词库和用户词频。雾凇继续负责主拼音学习，补充词的首选记录单独保存在本机。补充词表支持简拼、混拼、诗句前缀和英文错拼。

本项目不适用于 IBus、Windows 小狼毫或 macOS 鼠须管。

## 特性

- 独立补充中文短语与英文工程术语，不替换雾凇主词库。
- 增量挂载翻译器，保留用户学习数据和现有方案能力。
- 修改前备份配置，支持暂不重载、关闭英文增强及手动恢复。

## 部署原理

脚本生成四个词典及方案文件，并安装一个候选过滤器。

- `xense_common_phrases.dict.yaml`
- `xense_common_phrases.schema.yaml`
- `xense_english_words.dict.yaml`
- `xense_english_words.schema.yaml`
- `lua/xense_shortcuts.lua`

脚本通过 `rime_ice.custom.yaml` 挂载两个翻译器、方案依赖和候选过滤器。

```text
table_translator@xense_english_words
table_translator@xense_common_phrases
lua_filter@*xense_shortcuts
uniquifier@xense_shortcuts
```

项目不会直接修改以下雾凇文件或数据：

- `rime_ice.schema.yaml`
- `rime_ice.dict.yaml`
- `cn_dicts/`、`en_dicts/`
- `rime_ice.userdb/`
- `sync/`

已有 `rime_ice.custom.yaml` 中的翻页键、方案名称和其他补丁会被保留。内容确实需要变化时，脚本先创建带时间戳的 `.bak-*` 备份；重复执行相同部署不会持续制造备份。

首次写入会由 PyYAML 重新排版并移除原文件注释；修改前的原始文本完整保存在备份中。

## 安装

适用于 Linux 桌面的 Fcitx5 和启用 Lua 的 librime（Ubuntu 软件包为 `librime-plugin-lua`）。先安装雾凇拼音并确认可以正常输入。远程安装器可补齐 Debian/Ubuntu 系统依赖，但不会自动安装雾凇。其他系统请自行准备依赖。

需要检查脚本后再部署时：

```bash
git clone https://github.com/xensexyq/rime-simplified-deploy.git
cd rime-simplified-deploy
```

继续执行下方快速开始；部署会修改输入法配置，先提交或取消正在输入的内容。

## 快速开始

先确认 Fcitx5 中已经能够正常使用[雾凇拼音](https://github.com/iDvel/rime-ice)，然后在已登录图形桌面的终端中以普通用户运行：

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/xensexyq/rime-simplified-deploy/main/install.sh)
```

`install.sh` 会：

1. 检查 `fcitx5-remote`、`rime_deployer` 和 Python PyYAML；
2. 在 Debian/Ubuntu 缺少依赖时安装 `fcitx5 fcitx5-rime librime-bin python3-yaml wamerican`；
3. 确认默认用户目录中已经存在 `rime_ice.schema.yaml`；
4. 下载本项目到 `~/.local/share/rime-simplified-deploy`；
5. 增量修改 `rime_ice.custom.yaml`、重新部署并通知 Fcitx5 加载配置。

安装器不会自动下载或覆盖雾凇拼音。已有项目下载目录会先改名备份，再安装新版本。

已克隆仓库时可以直接运行：

```bash
git clone https://github.com/xensexyq/rime-simplified-deploy.git
cd rime-simplified-deploy
bash deploy.sh
```

## 项目结构

```text
install.sh     下载、检查依赖与安装入口
deploy.sh      配置补丁、词典生成及 Rime 部署
matching.py    生成简拼、混拼、前缀与错拼编码
lua/           将匹配的缩写与英文补充到候选栏
chinese/       中文补充短语、成语、古诗词和专业术语
english/       英文词汇与工程别名
tests/         隔离配置及候选回归检查
```

## 文档

[参数](#参数) · [环境变量](#环境变量) · [候选策略](#候选排序策略) · [词表维护](#词表) · [验证](#部署验证) · [恢复](#恢复) · [常见问题](#常见问题)

详细操作集中在本 README，仓库名称保持兼容，不表示仍支持旧版 IBus 方案。

## 参数

| 参数 | 作用 |
| --- | --- |
| （无） | 生成补充词典、部署 Rime，并通过 `fcitx5-remote -r` 重新加载 |
| `--no-reload` | 只部署，不重新加载 Fcitx5 |
| `--set-default` | 将 `rime_ice` 放到 `default.custom.yaml` 方案列表第一位，其他方案保留 |
| `--no-english` | 停用本项目的英文补充翻译器；中文补充仍保留 |
| `-h`、`--help` | 显示帮助 |

兼容旧调用的 `--no-restart` 会按 `--no-reload` 处理。

## 环境变量

| 变量 | 默认值 |
| --- | --- |
| `RIME_USER_DIR` | `${XDG_DATA_HOME:-~/.local/share}/fcitx5/rime` |
| `RIME_SHARED_DIR` | `/usr/share/rime-data` |
| `RIME_PYTHON` | `/usr/bin/python3` |
| `RIME_ENGLISH_WORDLIST` | `/usr/share/dict/words` |
| `FCITX5_REMOTE` | `fcitx5-remote` |
| `RIME_DEPLOY_REPO` | `xensexyq/rime-simplified-deploy` |
| `RIME_DEPLOY_BRANCH` | `main` |
| `RIME_DEPLOY_HOME` | `~/.local/share/rime-simplified-deploy` |

## 候选排序策略

默认每页 9 项，长词推荐从第 10 项开始。部署会取消雾凇强制开启 Emoji 的设置，可以按 F4 切换。已有的自定义页长、长词位置和开关设置优先。

中文补充权重为 `1`，英文补充权重为 `0`。补充词典不造句。首次输入时，过滤器保留原首选，为三字简拼和内置英文各补充至多一项，再去重。

### 记住英文和术语首选

在中文模式下手动选择一次英文或补充术语，下次输入相同的小写编码时优先显示该候选。比如输入 `gpu` 选 `GPU`，或输入 `sys` 选「四元数」。如果 `ai` 选过 `AI`，再选「爱」就会恢复普通拼音排序。简拼、全拼、前缀和错拼分别记忆。直接按回车提交原始字母、取消输入或切换到纯英文模式不会学习。

偏好按编码保存到 Rime 用户目录的 `xense_local/choices.userdb/`，只保留该编码的当前选择。重新部署时保留此目录。不要将它加入 Git 或复制给其他人。开启 Rime 的 `incognito_mode` 时暂停读写。需要 Lua 插件提供 `LevelDb`。如果无法打开偏好库，仍可按默认顺序使用补充词表。过滤器只在当前前 64 个候选中查找偏好词，词条失效或被停用时不会强行插回。

## 词表

项目内置 324 条中文短语、成语、诗句和技术词，以及 483 个英文词汇与别名。以下规则只扩展项目词表。

- 三至七个音节可以逐字选用全拼或首字母。更长的词支持前段全拼、后段简拼。输入前两个完整音节且至少五个字母可开始补全。至少五字的词还支持至少四个首字母的前缀。
- 中文全拼支持一个音节的平翘舌混用（z/zh、c/ch、s/sh）或前后鼻音混用（an/ang、en/eng、in/ing）。单字输入沿用雾凇原规则。
- 内置英文用小写字母输入，四个字母起可补全前缀。至少六个字母的编码还允许漏一个字母或交换一对相邻字母。完整编码优先于前缀，前缀优先于错拼，同级冲突按词表顺序选择。系统英文词表只补充完整拼写。
- 诗句按收录的单句匹配。输入片段无法搜索任意位置，也不自动续写下一句。

中文示例：

| 输入 | 候选 |
| --- | --- |
| `meiwenti`、`mwt` | 没问题 |
| `sbgb`、`hualongdj` | 事半功倍、画龙点睛 |
| `cqmyg`、`chuangqian` | 床前明月光 |
| `yqqlm` | 欲穷千里目 |
| `sybd`、`shouybd`、`souyanbiaoding` | 手眼标定 |
| `dyymx` | 大语言模型 |
| `huiyijiyao` | 会议纪要 |
| `dayuyanmoxing` | 大语言模型 |
| `shouyanbiaoding` | 手眼标定 |

英文及工程术语示例：

| 输入 | 候选 |
| --- | --- |
| `github`、`githb` | GitHub |
| `llm`、`gpu` | LLM、GPU |
| `pytroch` | PyTorch |
| `lerob` | LeRobot |
| `lerobot` | LeRobot |
| `smolvla` | SmolVLA |
| `mujoco` | MuJoCo |
| `isaaclab` | IsaacLab |
| `xense` | Xense |
| `taccap` | TacCap |
| `rostwo` | ROS2 |
| `openthreed` | Open3D |
| `hdffive` | HDF5 |

英文词典还会读取系统 `/usr/share/dict/words`。系统词表缺失时继续部署，只启用仓库内置术语。运行 `--no-english` 可完全停用本项目的英文候选，不影响雾凇自带的 `melt_eng`。

自行补充：

- 中文：编辑 `chinese/phrases.tsv`，每行 `词语<Tab>按音节用空格分隔的小写拼音`，例如 `手眼标定<Tab>shou yan biao ding`。旧格式的连续拼音只提供完整编码；
- 英文：编辑 `english/words.txt`，每行一个词，或 `显示内容<Tab>小写字母输入码`；
- 修改后重新运行 `bash deploy.sh`。

生成到 Rime 用户目录的 `xense_*.dict.yaml` 不应直接编辑，下次部署会重新生成。

## 部署验证

部署完成后检查：

```bash
fcitx5-remote -n
```

当前输入法为 Rime 时应输出 `rime`。在文本编辑器中测试：

```text
women             → 我们应保持第一候选
shouyanbiaoding   → 候选中出现“手眼标定”
lerobot           → 候选中出现“LeRobot”
xense             → 候选中出现“Xense”
```

脚本还会自动验证已编译的 `build/rime_ice.schema.yaml` 是否包含两个补充翻译器，以及对应二进制词典是否生成。

## 手动部署

默认路径下的等价命令：

```bash
rime_dir="${XDG_DATA_HOME:-$HOME/.local/share}/fcitx5/rime"
rime_deployer --build "$rime_dir" /usr/share/rime-data "$rime_dir/build"
fcitx5-remote -r
```

重新加载前请先提交或取消正在输入的内容。

## 恢复

部署时会打印 `rime_ice.custom.yaml` 的备份路径。恢复时将占位路径替换成实际备份：

```bash
rime_dir="${XDG_DATA_HOME:-$HOME/.local/share}/fcitx5/rime"
cp -- /完整路径/rime_ice.custom.yaml.bak-时间戳 "$rime_dir/rime_ice.custom.yaml"
rime_deployer --build "$rime_dir" /usr/share/rime-data "$rime_dir/build"
fcitx5-remote -r
```

如果备份中已经挂载补充词典，恢复补丁后仍会读取当前词典。需要恢复旧词表时，使用对应旧版本的部署脚本重新生成。

## 常见问题

- **找不到 `rime_ice.schema.yaml`**：先把雾凇拼音安装到 Fcitx5 用户目录并完成一次部署。
- **`rime_ice is not enabled`**：使用 `--set-default`，或把 `rime_ice` 加入 `default.custom.yaml`。
- **部署成功但候选没有变化**：执行 `fcitx5-remote -r`，切换一次输入法后再试。
- **不想引入系统大英文词表**：把 `RIME_ENGLISH_WORDLIST` 指向不存在的路径，只会使用内置术语；或者使用 `--no-english`。
- **不想影响正在运行的输入法**：使用 `--no-reload`，稍后自行重新加载。
- **部署失败**：检查脚本打印的备份路径和 `rime_deployer` 输出；脚本不会删除用户词库。

## 测试

隔离配置测试使用模拟的 `rime_deployer` 和 `fcitx5-remote`。真实候选测试会把本机雾凇目录复制到临时目录，并排除 `userdb`、`sync` 和备份文件；不会修改真实输入法配置。

```bash
/usr/bin/python3 -B -m unittest discover -s tests -v
```

没有安装雾凇或 librime 时，真实候选测试会跳过。可以用 `RIME_ICE_TEST_DIR` 指向其他雾凇配置源目录。

## 致谢与许可

### 致谢与参考项目

- [雾凇拼音（rime-ice）](https://github.com/iDvel/rime-ice)：本项目补充词典所挂载的输入方案，保留原方案及词库。
- Fcitx5 / Rime：提供输入法运行与词典部署能力；本项目通过其命令行工具部署和重载，不替代输入法本体。
- PyYAML 与系统英文词表：分别用于配置处理和英文词汇补充；本项目内置术语与外部词表的来源、授权分别保留。

### 许可证

[MIT](LICENSE)。内置中英文词表由项目维护；雾凇拼音及系统英文词表遵循各自许可证。

## 组件检查

运行 `bash deploy.sh --doctor --json` 可只读检查组件。退出码 0 表示就绪，1 表示待部署，3 表示检测到冲突。用 `--dry-run` 预览，用 `--install` 执行安装。 首次部署可用 `--seed=/path/to/rime-ice` 补齐雾凇文件，保留已有配置。
