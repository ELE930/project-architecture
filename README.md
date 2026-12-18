# Project Architecture · 项目架构

**一个给多对话项目分工的 Codex 技能。** 用一份清单写清谁来查、谁判断、交付什么，以及换版后哪些结论要重看。

[English](README.en.md) · [技能入口](SKILL.md) · [试跑清单](examples/stand/项目架构/team.json) · [会话预览示例](examples/stand/preview.py) · [MIT 许可证](LICENSE)

> 折叠支架卡住了。图纸助手查到转轴尺寸都合格，试验专家却能复现卡滞。项目主控塔应该找谁继续查？

先对齐图纸版次、样品和载荷。结构专家核对整个开合行程的间隙，试验专家用同一夹具复测。两份报告如果引用同一条测量记录，这条记录只算一次。还有分歧时，主控塔记录下一次能区分原因的测试。

这个例子里，**查到数据、做出判断、验收结果**是三项不同的工作。把边界写进角色卡，下次接手的人就知道该接着查哪里。

```mermaid
flowchart TD
    T["00　项目主控塔<br/>对齐目标、版本和验收条件"]
    D["01　结构专家<br/>判断间隙与干涉"]
    Q["02　试验专家<br/>判断问题能否复现"]
    A["01.01　图纸助手<br/>定位图号和版次"]
    B["02.01　记录助手<br/>定位样品和原始记录"]
    T --> D
    T --> Q
    D --> A
    Q --> B
```

## 先试一个问题

需要 Python 3.11 或更新版本。脚本只用标准库，无需 API 密钥。下列示例使用虚构数据。

```sh
git clone https://github.com/ELE930/project-architecture.git
cd project-architecture
python -B scripts/team.py route "examples/stand/项目架构/team.json" "查一下转轴的图纸版次"
```

返回结果节选

```json
{
  "entry": "01.01",
  "owner": "01",
  "name": "图纸助手",
  "needs_review": false,
  "sent": false
}
```

`entry` 是处理问题的入口，`owner` 是负责判断的岗位。图纸助手负责查找，结构专家负责解释。脚本只给出建议，没有发送消息。

换一句话试试。下面三种请求走不同的路径。

| 输入 | 结果 | 原因 |
| --- | --- | --- |
| 查一下转轴的图纸版次 | 01.01 图纸助手 → 01 结构专家 | 查资料的工作有明确归属 |
| 核对间隙和开合力 | `needs_review: true` | 同时涉及结构和试验，主控需明确谁牵头 |
| 核对包装颜色 | 00 项目主控塔 | 清单中没有相应关键词，先澄清职责 |

## 让 Codex 帮你梳理项目

把 [SKILL.md](SKILL.md)、`agents/`、`references/` 和 `scripts/` 一起放进目标项目的 `.agents/skills/project-architecture/`。已有同名技能时先比较版本。可参考 [Codex 技能目录说明](https://developers.openai.com/codex/skills/)。

在目标项目里可以这样提问。

> 用 $project-architecture 梳理当前项目。先找出最近三件需要跨专业判断的事，按每件事要做的决策和需要的证据划分岗位。列出一个容易派错的反例。只给预览，先不写文件。

每个专业都要有能独立回答的问题。只做查询或处理一个步骤的工作交给助手。一次性的复盘可以记成专项任务，无需再设一个专家。

## 生成角色卡并检查

从仓库根目录运行。第一条命令只读。第二条只在示例项目内补齐缺失文件，第三条核对结果。

```sh
python -B scripts/team.py plan "examples/stand/项目架构/team.json"
python -B scripts/team.py apply "examples/stand/项目架构/team.json"
python -B scripts/team.py verify "examples/stand/项目架构/team.json"
```

第一次预览出现 `missing` 和 `verified: false` 属正常现象。示例生成四张 `.codex/agents/*.toml` 角色卡和一份 `项目架构/组织与对话.md`。重复执行会跳过一致文件。发现人工编辑与生成结果冲突时，先核对差异。

**部署后单独运行 `verify`。** `apply` 可能在资料缺失时仍生成角色卡。`route` 只检查命中入口的引用。`verify` 检查清单中的全部引用路径是否存在，资料的内容及适用性仍需专业人员确认。

## 岗位调整后，哪些任务要重看？

在示例的[旧版清单](examples/stand/baseline.json)中，记录助手归结构专家。新版把它交给试验专家。两个版本保留了相同的角色键 `records`。

```sh
python -B scripts/team.py compare "examples/stand/项目架构/team.json" --baseline examples/stand/baseline.json
python -B scripts/team.py route "examples/stand/项目架构/team.json" "找原始记录" --baseline examples/stand/baseline.json
```

第一条会列出 `01.02 → 02.01` 及新旧上级。第二条会要求复核这次查询。保留旧清单，才能看见一次普通查表请求背后的责任变化。

## 预览对话顺序

[预览脚本](examples/stand/preview.py)在临时目录中把五个岗位与虚构会话关联，调用 `layout --live`，退出时清理副本。它不会连接桌面端或修改真实对话。

```sh
python -B examples/stand/preview.py
python -B examples/stand/preview.py --extra
```

第一条命令保留主控塔的手动标题（`preserve`），并返回四组相邻位置建议。第二条加入一条未分配的会话，`unassigned` 会列出 `demo-stand-extra`，`adjacent_moves` 为空。两次的 `executed` 都是 `false`。

迁移到真实项目时，从宿主独立获取完整的会话清单，按项目 ID 和会话 ID 核对同名对话。不要把示例 ID 写进真实清单。详见[会话清单格式](references/operations.md)。

## 能力与边界

| 由本地脚本完成 | 由使用者或宿主工具完成 |
| --- | --- |
| `plan` 预览差异，`apply` 生成文件 | 审阅角色职责，决定是否写入项目 |
| `route` 按编号、名称和关键词给出候选 | 确定主责和协作方，投递任务并核对回执 |
| `compare` 追踪岗位及引用路径变化 | 复核历史结论，决定是否接受变更 |
| `layout` 根据独立会话清单预览标题与排序 | 创建或移动对话，回读实际界面 |
| `verify` 核对输出文件和引用，可传入 `--live` 核对会话清单 | 复查证据、确认验收和签署权限 |

所有命令都在本地运行。仓库不包含消息服务、后台调度器或业务知识库。角色卡会成为项目指令，只应用自己审阅过的配置。真实对话 ID、业务资料与运行记录请保留在私有项目中。

[配置字段与版本管理](references/contract.md) · [对话清单、交接与巡查](references/operations.md) · [离线测试](tests/test_skill.py)

```sh
python -B -m unittest discover -s tests -v
```

## 开源许可证

本项目采用 [MIT 许可证](LICENSE)。复制或分发本软件及其重要部分时，请保留版权声明和许可声明。
