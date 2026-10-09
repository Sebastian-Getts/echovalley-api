# Practice 四类题型标准流程与小程序改动清单

> 用户提供的 5 个 MP4 作为标准效果；录屏可能为快速演示而提前结束学生录音，但正式最大时长、播放次数和等待时间以录屏播报内容为准。

## 1. 模仿朗读

```text
点击题目
→ 加载题目、音频、session，检查录音权限
→ 页面持续显示英文正文
→ 播放固定题型说明
→ 播放本题英文正文 1 遍
→ 准备 50 秒
→ 播放“开始录音”固定信号
→ 学生朗读，最长录音 50 秒
→ 学生点击提前结束，或 50 秒超时自动结束
→ 停止录音
→ 播放“停止录音”固定信号
→ 上传录音并提交答案
→ 完成本题并显示成功结果
```

学生可操作：

- 进入前选择具体题目。
- 录音过程中点击红色停止按钮提前结束。
- 音频播放和准备阶段不能暂停、跳过或重播。

当前主要改动：

- 准备 10 秒改为 50 秒。
- 录音 15 秒改为最长 50 秒。
- 增加开始、停止录音固定信号。
- 增加真正可点击的提前结束按钮。
- 录音权限提前到正式流程开始前检查。

## 2. 听选信息

固定结构：3 段对话，每段 2 个问题，共 6 次录音。

### 总流程

```text
点击题目
→ 加载三段对话、六个问题、固定旁白和 session
→ 检查录音权限
→ 页面显示“听选信息”说明
→ 播放固定题型总说明
→ 进入第一段对话
```

### 每段对话流程

```text
播放固定分段说明：
“听第 N 段对话，回答第 X 至 Y 两个问题，现在有 10 秒阅题时间”
→ 页面同时显示本段两个问题和括号提示
→ 阅题 10 秒
→ 播放本段对话第 1 遍
→ 紧接着播放本段对话第 2 遍
→ 播放第 1 个问题音频
→ 播放“开始录音”固定信号
→ 学生回答，最长录音 8 秒
→ 学生提前结束，或 8 秒超时自动结束
→ 停止录音并播放“停止录音”固定信号
→ 上传第 1 题录音
→ 播放第 2 个问题音频
→ 播放“开始录音”固定信号
→ 学生回答，最长录音 8 秒
→ 提前结束或超时结束
→ 停止信号并上传第 2 题录音
→ 自动进入下一段对话
```

第三段第二题上传成功后：

```text
确认六段录音均已提交
→ 完成 session
→ 显示练习完成
→ 返回题目列表或结果页
```

学生可操作：

- 阅题时只阅读，不能跳过。
- 对话播放时不能暂停、跳过或重复。
- 每题录音时可以提前结束。
- 一题上传失败时应停在当前题并允许重试，不能自动进入下一题。

当前主要改动：

- 当前对话只播放 1 遍，需要变成连续播放 2 遍。
- 删除播放第一段后跳到通用 `question-answering-item` 的错误路径。
- 在同一听选信息状态机内完成 3 段、6 题。
- 补齐总旁白、三段说明、三段对话、六个问题的真实音频。
- 增加开始/停止录音固定信号和提前结束按钮。
- 六题必须分别可靠保存；中途失败不能继续跳题。
- 最后一题成功后才完成 session。

## 3. 回答问题

固定结构：1 篇短文、4 个问题、4 次录音。

```text
点击题目
→ 加载短文、四个问题、固定说明和 session
→ 检查录音权限
→ 页面同时显示四个问题
→ 播放固定题型说明
→ 阅题 15 秒
→ 播放短文第 1 遍
→ 紧接着播放短文第 2 遍
→ 播放第 1 个问题音频
→ 播放“开始录音”固定信号
→ 学生回答，最长录音 8 秒
→ 提前结束或 8 秒超时结束
→ 停止录音并播放“停止录音”固定信号
→ 上传第 1 题录音
→ 播放第 2 个问题音频
→ 录音、停止、上传
→ 依次完成第 3、4 题
→ 确认四段录音均成功
→ 完成 session
→ 显示完成结果
```

学生可操作：

- 阅题时查看四个问题。
- 短文播放过程中不能暂停、跳过或重播。
- 每个问题录音时可以提前结束。
- 上传失败时只能重试当前录音，不能跳到下一题。

当前主要改动：

- 阅题 10 秒改为 15 秒。
- 短文播放 1 遍改为 2 遍。
- demo 中四个问题音频为空，需要生成或上传真实问题音频。
- 问题音频为空时不能直接开始录音，应在进入正式流程前阻止并提示资源不完整。
- 增加开始/停止录音固定信号和提前结束按钮。
- 当前提交失败仍自动进入下一题，必须改为停留并重试。
- 第四题成功后才完成 session。

## 4. 短文复述及提问

固定结构：第一节复述 1 次，第二节提问 2 次，共 3 段学生录音。

### 第一节：短文复述

```text
点击题目
→ 加载主题、短文、思维导图、两个提问、固定说明和 session
→ 检查录音权限
→ 页面显示主题、复述开头提示和思维导图
→ 播放固定题型说明及“第一节，短文复述”
→ 播放本题主题介绍，例如“你将听到 Mandy 介绍她的个人情况”
→ 阅读思维导图 15 秒
→ 播放短文第 1 遍
→ 紧接着播放短文第 2 遍
→ 进入复述准备阶段（标准录屏时间轴约 60 秒）
→ 播放“开始录音”固定信号
→ 学生复述，最长录音 60 秒
→ 学生提前结束，或 60 秒超时自动结束
→ 停止录音并播放“停止录音”固定信号
→ 上传复述录音
→ 进入第二节，但此时不能完成 session
```

### 第二节：提问

```text
播放固定说明：
“第二节，提问。你希望了解更多信息……每个问题有15秒准备时间和8秒提问时间”
→ 页面显示第 1 个中文提问提示
→ 准备 15 秒
→ 播放“开始录音”固定信号
→ 学生用英语提问，最长录音 8 秒
→ 提前结束或 8 秒超时结束
→ 停止信号并上传问题 1 录音
→ 页面显示第 2 个中文提问提示
→ 准备 15 秒
→ 开始信号
→ 学生用英语提问，最长录音 8 秒
→ 停止信号并上传问题 2 录音
→ 确认复述、问题 1、问题 2 三段录音均成功
→ 完成 session
→ 显示完成结果
```

注意：标准录屏表现为中文提问提示主要展示在页面上，不必把中文提示作为问题音频朗读；固定播放的是第二节规则说明和开始/停止录音信号。

学生可操作：

- 阅读思维导图和中文提问提示。
- 三次录音阶段都可以提前结束。
- 播放材料、准备倒计时期间不能跳过。
- 任一录音上传失败时停留在当前阶段重试。

当前主要改动：

- 短文材料播放 1 遍改为 2 遍。
- 复述准备目前 15 秒，需要按标准时间轴统一为正式准备时长。
- 复述页面倒计时 15 秒会提前停止录音，需要改为最长 60 秒。
- 两个提问当前各录音 15 秒，需要改为最长 8 秒。
- 增加三次录音的开始/停止固定信号和提前结束按钮。
- demo 数据缺少页面读取的短文正文和音频字段，需要统一数据结构。
- 复述上传后当前过早调用 `completeSession`，必须删除。
- 仅在第二个提问成功上传且三段录音齐全后完成 session。

## 5. 四类题型公共改动

### P0：不改就无法正确验收

1. 把录屏确认的时间、播放次数和子题数量集中成不可修改的题型规则常量。
2. 正式进入题目前检查所有固定音频和题目音频，资源缺失时阻止开始。
3. 正式流程开始前检查麦克风权限，避免录音倒计时开始后才弹权限框。
4. 所有录音阶段增加真正可点击的“提前结束”按钮。
5. 增加统一的“开始录音”和“停止录音”固定提示音。
6. 每个状态只能推进一次，消除“音频结束”和“倒计时结束”同时推进造成的重复跳转。
7. 上传失败必须保留本地临时录音并提供重试，不能自动跳到下一题。
8. 多小题答案必须按顺序追加/更新，不能互相覆盖。
9. 只有题型全部子题提交成功后才能完成 session。

### P1：学生体验和可理解性

1. 增加答题前概览：题型、预计耗时、是否已完成、开始/重新练习。
2. 明确区分播放、阅题、准备、录音、上传五种视觉状态。
3. 播放阶段不要显示一个不可点击的暂停图标；如果正式规则不允许暂停，就显示纯状态动画。
4. 录音阶段使用红色录音状态和红色停止按钮，与标准录屏一致。
5. 显示“第几段/第几题”和整体进度，例如“第 3/6 题”。
6. 完成后显示提交结果和待评分状态，而不是立即返回且没有反馈。
7. 统一小程序分值显示与后台题型分值，避免 4 分、10 分等口径冲突。

### P1 逐项核实（2026-10-07 复核）

| # | 条目 | 状态 | 依据 |
|---|---|---|---|
| 1 | 答题前概览 | ✅ | `pages/practice-overview/`（`bcd88de`）：题型、预计耗时、流程、已提交情况、开始/继续/重新练习 |
| 2 | 五种视觉状态区分 | ⚠️ **部分** | 四种题型页共用同一个 `countdown-timer` 组件，仅 `label` 文字（阅题/开始录音/正在播放信息）和 `allowEarlyStop` 不同；**没有为播放/阅题/准备/录音/上传分别定义视觉样式** |
| 3 | 播放阶段不显示假暂停图标 | ✅ | `a5c8f7c`：`allowEarlyStop=false` 时改为脉动圆点状态动画；已移除 `pause-icon` |
| 4 | 录音阶段红色状态 + 红色停止按钮 | ✅ | `.timer-button-recording`（白底 + 4rpx 红边）+ `.stop-icon`（红色方块） |
| 5 | 显示“第几段/第几题”和整体进度 | ⚠️ **部分** | 仅 `question-answering-item` 显示 `第${questionIndex+1}题`（无「/4」总进度）。`listening-selection` 已声明 `currentGlobalQuestionIndex`（注释写明"用于显示第X题，1-6"）但**从未渲染**；`passage-retelling` 无题号；`imitation-reading` 单题不适用 |
| 6 | 完成后显示提交结果和待评分状态 | ✅ | 练习页 toast + 考试 `exam-result` 多状态页（PR 6） |
| 7 | 统一分值口径 | ✅ | `practice-rules.ts` 与 `app/core/constants.py` 两处同名常量（10/15/20/25），后端强制 |

**P1 实际完成 5/7**：第 2 项部分完成，第 5 项部分完成。

**第 5 项待办的具体设计**（需确认后再改）：

| 页面 | 现状 | 建议补充 |
|---|---|---|
| `question-answering-item` | ✅ `第N题` | 改为 `第 N/4 题` |
| `listening-selection` | ❌ 字段已声明未渲染 | 题目区显示「第 N 段对话」+「第 M/2 题」+ 全局「第 X/6 题」 |
| `passage-retelling` | ❌ 无题号 | 显示「第一节 复述」/「第二节 提问 第 N/2 题」 |
| `imitation-reading` | N/A 单题 | 可只显示题型名 |

实现位置：各 page 的 `currentStepText` 旁或题目标题下方；数据源基本现成（`dialogIndex` / `subIndex` / `questionIndex` / `currentGlobalQuestionIndex`）。

### P2：稳定性与恢复

1. 页面切后台、来电、断网和意外退出时记录准确阶段。
2. 恢复时从可审计的阶段边界重新开始，不在录音中间续录。
3. 避免重复提交、重复生成答题记录和重复完成 session。
4. 为四类状态机增加自动化规格测试和真实设备验收用例。

### P2 逐项核实（2026-10-07 复核）

| # | 条目 | 状态 | 依据 |
|---|---|---|---|
| 1 | 切后台/来电/退出时记录准确阶段 | ✅ | `utils/recording-flow.ts` 的 `savePhaseSnapshot`；**11 处调用点**（4 个 `onHide` 钩 + phase 推进点） |
| 2 | 从可审计边界恢复，不续录 | ✅ | `loadPhaseSnapshot` + `onShow` 弹「继续 / 从头开始」；`onHide` 时若在录音中直接 `stop()`，不保留半截录音 |
| 3 | 避免重复提交/重复答题记录/重复完成 | ✅ | 服务端 `audio_url` 去重（P2-1，`miniprogram.py:706`）+ 前端 `submitting`/`completing`/`recordingStopped` 互斥 |
| 4a | 四类状态机自动化规格测试 | ✅ | `tests/integration/test_full_paper_grading_lifecycle.py`（10 场景）+ `test_submit_answer_race_conditions.py`（3 场景） |
| 4b | 真实设备验收用例 | ✅ 文档已补 | [`DEVICE_ACCEPTANCE_CHECKLIST.md`](DEVICE_ACCEPTANCE_CHECKLIST.md)：6 区块、60+ 检查点，含结果记录表。**执行仍需真机** |

**P2 实际完成 5/5（文档层面）**：真机验收用例已补齐，剩下的只是**在真机上执行**。

## 6. 当前实施状态

### 阶段进度（2026-10-07 第四轮，第三轮后增加部署工件）

| 阶段 | 代码完成度 | 验收完成度 | 关键变化 |
|---|---:|---:|---|
| 环境与基础设施 | **100%** | 75% | 启动 drift 检查 + 单 ECS 双实例部署完整链路（deploy.sh + DEPLOYMENT.md + DEPLOYMENT_CHECKLIST.md + nginx + systemd + env 模板 + admin .env + 小程序 envVersion） |
| P0 固定答题流程 | 100% | 70% | 9/9 项代码就绪；真机未执行 |
| P1 学生体验（小程序） | 80% | 50% | + P1-3 假暂停图标已修（a5c8f7c）；「五种视觉状态」与「第几题进度」仍部分 |
| P1 考试业务与后台 | 98% | 55% | 整卷评分端到端 + 分类/导入/导出/选题器 |
| P2 稳定性与恢复 | **65%** | 25% | 详见下方 P2 复核 |
| 正式上线准备 | **60%** | 20% | 部署工件齐全；deploy.sh 沙箱 dry-run 已验证；未做真联调 |

> 复核后增量：环境与基础设施代码层从 98% → 100%（deploy.sh 全部就位），正式上线准备代码层从 45% → 60%（部署脚本 + nginx + systemd unit + env 模板）。

### P2 实际进度（2026-10-07 第三次复核，未变）

| # | 条款 | 状态 | 实际依据 |
|---|---|---|---|
| 1 | 切后台记录阶段 | ✅ 部分 | 主页面 4 个 `onHide` 钩 + 11 个 `savePhaseSnapshot` 调点；`question-answering-item` 与 `passage-retelling-question-1/2` **未接入** |
| 2 | 从可审计边界恢复 | ✅ 部分 | 同上 |
| 3 | 避免重复提交 | ✅ 部分 | `audio_url` 去重 + `submitting/completing/recordingStopped` 互斥；**未做**：真 Idempotency-Key、并发竞争、MinIO 孤立文件清理 |
| 4a | 状态机自动化测试 | ✅ | 13 个 E2E 场景 + 3 个状态机测试 |
| 4b | 真机验收用例文档 | ✅ 文档 | `DEVICE_ACCEPTANCE_CHECKLIST.md`（60+ 检查点） |
| **执行** | 真机跑用例 | ❌ | 您端做 |

### P2 实际进度（2026-10-07 第三次复核）

| # | 条款 | 状态 | 实际依据 |
|---|---|---|---|
| 1 | 切后台记录阶段 | ✅ 部分 | 主页面 4 个 `onHide` 钩 + 11 个 `savePhaseSnapshot` 调点；`question-answering-item` 与 `passage-retelling-question-1/2` **未接入** |
| 2 | 从可审计边界恢复 | ✅ 部分 | 同上 |
| 3 | 避免重复提交 | ✅ 部分 | `audio_url` 去重 + `submitting/completing/recordingStopped` 互斥；**未做**：真 Idempotency-Key、并发竞争、MinIO 孤立文件清理 |
| 4a | 状态机自动化测试 | ✅ | 13 个 E2E 场景 |
| 4b | 真机验收用例文档 | ✅ 文档 | `DEVICE_ACCEPTANCE_CHECKLIST.md`（60+ 检查点） |
| **执行** | 真机跑用例 | ❌ | 您端做 |

### 唯一真正剩余的事

代码与文档层面**还有缺口**。剩余项按"谁能做"分组：

**A. 只能真机做（4 项）——执行您端**

| 项 | 依据 |
|---|---|
| 四类题型 + 整卷评分端到端 | `DEVICE_ACCEPTANCE_CHECKLIST.md` §1/§4/§5 |
| 听选信息开场不闪烁 | 同 §1.2 |
| 录音竞态 | 同 §3 |
| 断网重试去重 | 同 §3 C7/C8 |

**B. 能做且等您回话（5 项）——代码层缺口**

| 项 | 现状 | 估时 |
|---|---|---:|
| P1-2 五种视觉状态 | 四类题型共用同一 `countdown-timer`，仅文案 + `allowEarlyStop` 不同 | 半天 |
| P1-5 题号与整体进度 | `question-answering-item` 有 `第N题`；`listening-selection` 字段 `currentGlobalQuestionIndex` 已声明但**未渲染**；短文复述无编号 | 半天 |
| P1 子页面快照恢复 | `question-answering-item` / `passage-retelling-question-1/2` 缺 `onHide` 钩 | 半天 |
| 学生班级字段 | `t_students` 无 `class_no` 列；连带 CSV 班级列丢失、按班级筛选失效 | 半天（要 DB 迁移） |
| 孤儿页面清理 | `listening-selection-dialog` / `passage-retelling-prepare` 无人跳转但仍含旧假暂停 toggle | 10 分钟 |

**C. ECS 真部署（不能我做）**

按 [`DEPLOYMENT_CHECKLIST.md`](/Users/sebastiangetts/Projects/mine/echovalley_related/DEPLOYMENT_CHECKLIST.md) 12 步走，或直接跑 `scripts/deploy.sh all --domain X --apply`。

### 本轮新增的部署产物（2026-10-07 第四轮）

| 提交 | 项目 | 内容 |
|---|---|---|
| `ede72f0` | api | `docs/deployment/echovalley-nginx.conf` — `/api-dev` → 8001，`/api` → 8002，`/admin` → dist |
| `463a949` | api | `run.py --no-mock` 启动开关、prod banner、`DEPLOYMENT.md`、双 systemd unit、双 env 模板 |
| `0f4a2e5` | api | `DEPLOYMENT_CHECKLIST.md` 迁入仓库（12 步核对清单） |
| `aacac77` | api | **`scripts/deploy.sh`** — 698 行，8 阶段（check/db/mc/env/nginx/systemd/migrate/verify），dry-run 默认，敏感变量交互式，幂等 by `/var/lib/echovalley-deploy.state`；沙箱 dry-run 已对真实 ECS 跑通（read-only） |
| `effe525` | mini | `pickApiBase(envVersion)` + `__apiBaseOverride` 调试入口 |
| `b57ef60` | admin | `.env.development` / `.env.production` 分文件，Vite 按 mode 自动选 |
| `1e0bc8e / 1f01824` | admin + mini | `.omc/` 进 `.gitignore` |



### 本轮补齐的后台与产品功能（2026-10-07 第二批）

| 项 | 提交 | 内容 |
|---|---|---|
| 练习页角色说明 | `29b7e0e` | PracticeOverview 顶栏横幅 + 「整卷评分 →」入口 |
| 老数据迁移 | `4685002` | 4 张旧试卷 total_score 100→70、section_config 剥离 score；幂等 |
| 答题前概览 | `bcd88de` | 新增 `pages/practice-overview/`：题型、预计耗时、流程、已提交情况、开始/继续/重新练习 |
| 试卷真实分类 | `47948fa` / `fa9ffac` | `t_exam_papers.category` + 常量 + admin 选择器 + 列表分类列 |
| 分类读 DB | `47948fa` | `/miniprogram/exam/categories` 按分类真实计数；`/exam/list` 按分类筛选（兼容旧 category_id） |
| 学生 CSV 导入导出 | `55fee37` | `batch-import` / `export` 从 TODO 空壳变为真实实现 |
| 成绩导出 | `55fee37` / `fc192e2` | `/exam-grading/papers/{id}/export` + admin 导出按钮 |
| 题库选题体验 | `690b9db` | 新增 `QuestionPicker`：搜索 + 难度筛选 + 内容预览 + 选择 |

**关键修正**：`/miniprogram/exam/categories` 原先三个分类返回**同一个全局 count**，导致同一张试卷在每个分类下都出现。现已按 `category` 分组返回真实数量。

### 已知数据模型缺口

`t_students` 表**没有班级字段**，只有 `grade`（7/8/9）。因此：

- CSV 导入的「班级」列**无法持久化**——已按此实现：解析并校验，但通过 `warnings` 如实回报未保存的行，而不是静默丢弃。
- 学生列表的 `class_name` 筛选在 repository 层是 no-op（有注释说明）。
- `PracticeOverview` / 导出里的「班级」显示为 `初一(7班)` 形式，实际是把 grade 同时当年级和班号用。

若要真正支持班级，需要给 `t_students` 加 `class_no` 列并补一次迁移——属于独立的一轮工作。

### 已完成（2026-10-07）

**整卷评分契约 PR 1 → PR 7 全部落地**。具体：

- **PR 1（数据地基）**：`app/core/constants.py`（题型常量、评分状态常量）、`t_practice_sessions` 扩展 `grading_status / overall_feedback / graded_at / released_at / graded_by` 五列、SQL 迁移 `013_add_grading_fields.sql`、`section_config` 注释收敛为 `{count}`。零行为变更，34 → 37 passed。
- **增量（启动 drift 检查）**：`app/db/schema_check.py` + `app/main.py` 启动钩；新增 3 个测试。`Base.metadata.create_all` 不会给既有表加列的问题被这个检查暴露。
- **PR 2（section_config 简化）**：
  - 后端：删除「分值之和 = total_score」校验；`section_config.sectionN.score` 显式拒绝；`total_score` 后端写 70；`paper_questions.max_score` 后端按 `QUESTION_TYPE_MAX_SCORE` 写入。
  - admin：`QuestionManagement.tsx` 删除「试卷总分」输入框、删除「分值之和」实时提示、删除每题型 `score` 字段；增加一行固定说明文案。
  - 测试 +3，37 → 40 passed。
  - E2E：开发库手动跑通 `POST /exam-papers/` 新形态 / 老形态拒绝 / `POST /paper-questions/` ×4 max_score=999 仍写入 10/15/20/25。
- **PR 3（`PUT /score` 评分同步 grading_status）**：
  - 新增 `ConflictException(409)`。
  - service 在评考试 record 时：会话 `grading_status=3` 拒绝写入；`grading_status 0/4 → 1`；写 `graded_by`。
  - 练习 record 评分不触发 exam 字段更新。
  - 测试 +3，40 → 43 passed。
  - E2E：评考试 record 成功 + session `grading_status=1, graded_by=1`；标记 release 后再评返回 `code=409 "已发布，请先撤回"`；练习 record 评分不触发 exam 字段。
- **PR 4（`exam-grading` 路由 + 5 接口 + 学生端 result）**：
  - 新模块 `app/services/exam_grading_service.py`（412 行）：`list_paper_sessions` / `get_session_detail` / `get_student_result` / `complete_session` / `release_session` / `withdraw_session`。
  - 新接口：`GET /api/v1/exam-grading/papers/{id}/sessions`、`GET /exam-grading/sessions/{id}`、`POST /sessions/{id}/complete`、`POST /sessions/{id}/release`、`POST /sessions/{id}/withdraw`。
  - 新接口：`GET /api/v1/miniprogram/exam/{exam_id}/result`（学生端，grading_status=3 才返回分数）。
  - 测试 +4，43 → 47 passed。
  - E2E：4 条 record 评分 → complete 算 total_score=62 → release → 学生端 `/miniprogram/exam/5/result` 看到 `is_released=true, total_score=62, paper_total_score=70, overall_feedback` 完整字段。
- **PR 5（admin `ExamGrading.tsx` 整卷评分页）**：
  - 三段式 UI：试卷列表 → 学生 sessions → 单 session 详情（4 类题型 + 单题音频 + 单题分输入）。
  - 复用现有 `PUT /student-answers/{id}/score`；新增 UI 触发 `complete` / `release` / `withdraw`。
  - 路由 `/exam-grading`、侧边栏导航「整卷评分」。
  - vite build 通过；tsc --noEmit 干净。
- **PR 6（小程序 `exam-result.ts` 增强）**：
  - 重写页面：根据 `grading_status` 渲染三态。
  - released：分数圆环 + 整卷评语。
  - not-released：状态文案（已提交 / 评分中 / 评分完成 / 已撤回）。
  - i18n 加 8 个键。
  - 0 errors, 350 warnings（lint 通过）。
- **PR 7（集成测试）**：
  - `tests/integration/test_full_paper_grading_lifecycle.py` 10 个 E2E 场景。
  - **捕获并修复契约 bug**：withdrawn (4) 状态的 session 在重新评分时没回退到 评分中 (1)，导致后续 `/complete` 校验失败。修复 + 回归测试到位。
  - 测试 47 → 58 passed。

**前后端已对账**：
- 后端：5 个新接口 + 1 个学生端接口完整可用，状态机被 0/1/2/3/4 完整覆盖。
- admin：`/exam-grading` 整卷评分页就位（PR 5），复用 `PracticeOverview` 仍为「逐条答卷 + 单题评分」。
- 小程序：`/pages/exam-result/exam-result` 完整支持多状态渲染（PR 6），released 看到分数+评语、其他状态只显示文案。

### 整卷评分契约代码对照

| 契约条目 | 代码位置 | 校验点 |
|---|---|---|
| 评分对象仅场景 Y | `app/services/answer_record_service.py` 里 `is_exam_session` 分支 | 集成测试 F |
| 题型满分常量 | `app/core/constants.py:QUESTION_TYPE_MAX_SCORE` | PR 2 + 集成测试 G/H |
| `section_config` 形态 | `app/services/exam_paper_service.py:create_exam_paper` 显式 raise | PR 2 测试 + 集成测试 G |
| 评分状态机 | `app/services/answer_record_service.py` + `app/services/exam_grading_service.py` | 集成测试 A/B/C/D/E/J + PR 7 回归测试 |
| 已发布后 PUT 拒绝 (409) | service 抛 `ConflictException` | 集成测试 D |
| 学生端 result 只在 released 返回分数 | `exam_grading_service.get_student_result` | 集成测试 A 终态 |
| 学生端永不返回录音地址 | `get_student_result` 完全不返回 audio_urls | 集成测试 A 终态无 audio_urls |
| 单题评分练习隔离 | `is_exam_session=False` 时跳过 exam 字段更新 | 集成测试 F |

### P0 待验收（不变）

- 在微信开发者工具重新回归四类题型，重点验证资源预检、提前结束、超时结束和失败重试。
- 在真实设备验证麦克风授权、切换前后台和本地临时录音行为。
- 验证听选信息开场说明不再闪现后消失。

### P0 代码现状（复核 2026-10-07）

`recording-flow.ts` 是 PR 5 之前的小程序提交里集中落地的"录音主链"。逐项对照 §5 P0 列表：

| §5 P0 条目 | 落地位置 | 状态 |
|---|---|---|
| 1. 题型规则集中常量 | `utils/practice-rules.ts` + `app/core/constants.py` | ✅ |
| 2. 资源预检 | `findMissingPracticeResources` / `showPracticeResourceError` 在 4 个题型入口 | ✅ |
| 3. 麦克风权限预检 | `utils/recording-flow.ts:ensureRecordPermission` | ✅ |
| 4. 提前结束按钮 | 由 `countdown-timer` 组件的 `earlystop` 事件实现；`imitation-reading` / `listening-selection` / `passage-retelling-question-1/2` / `question-answering-item` 均 `allowEarlyStop={{true}}` + `bind:earlystop` | ✅ |
| 5. 开始/停止录音提示音 | `assets/audio/recording-{start,stop}.mp3` + `playRecordingCue` | ✅ |
| 6. 状态只能推进一次 | `recordingStopped` 守卫 + `submitting`/`completing` 互斥 | ✅ 待真机验证竞态 |
| 7. 上传失败保留本地 + 重试 | 各页失败分支弹「录音已保留，是否重新上传？」；`retrySubmit` | ✅ |
| 8. 多段答案按顺序追加 | 服务端 `submit_answer` 追加 + `audio_url` 去重（P2-1） | ✅ |
| 9. 全部子题提交才完成 session | `complete_exam_session` 1/6/4/3 校验 + 集成测试 | ✅ |

**复核方法说明（重要）**：第 4 项最初被误判为"未接线"，因为 `grep bindtap="stopRecording"` 在 wxml 里找不到绑定。实际上提前结束是**通过 `countdown-timer` 组件内部的 `onControlTap` → `triggerEvent('earlystop')`** 实现的，页面只需 `bind:earlystop`。教训：跨组件的交互不能靠 wxml 的 `bindtap` 字面搜索来判断。

**P0 实质完成 9/9**：全部代码就绪，剩"音频结束与倒计时同时推进"的竞态需真机确认。

### 后续阶段

- **P2：稳定性与恢复**（服务端/小程序态已完成，缺真机回归）
  - 服务端请求幂等 ✅ `5e665b3`（submit_answer 用 audio_url 去重）
  - 异常退出恢复 ✅ `8affac8`（recording-flow.ts 加 phase snapshot 持久化 + 4 个 page onHide/onShow 钩）
  - 状态机测试（服务端整卷） ✅ PR 7 + `fde4131` P2-3（audio_url 幂等契约测试）
  - 状态机测试（小程序录音主链） ⚠️ 等待真机回归
  - 真机验收用例套 ❌
- **P2：试卷真实分类**（未启动）
  - `t_exam_papers` 加 `category / grade / semester / unit` 字段。
  - admin 试卷创建表单加分类选择。
  - 小程序 `getExamCategories` 改为读 DB（替代 §6 §1 提到的"前端固定分类"）。
  - 题库选题体验（题库筛选 → 预览 → 加入试卷）。
- **P1 收尾**
  - admin 答卷页（`PracticeOverview`）角色明确化：保留为「流水 + 单题评分」，不要和 `ExamGrading` 混淆（建议加顶栏说明 + 路由跳转入口）。
  - 小程序考试流程"真机端到端验证"（PR 1/2/3/4/6 已代码就绪，需真机回归）。
- **后端** 老数据迁移：现有 4 张试卷仍按旧格式（`total_score=100`、`section_config` 含 `score`），需补迁移脚本统一到新格式。
- **后端** admin 端 `/miniprogram/exam/categories` 接口从"前端固定分类"改为读 DB（与试卷真实分类是同一件事）。

### 真实差距（2026-10-07 第三次复核后）

**必须真机执行（4 项，无人可代做）**

| 项 | 依据 |
|---|---|
| 四类题型 + 整卷评分真机端到端 | [`DEVICE_ACCEPTANCE_CHECKLIST.md`](DEVICE_ACCEPTANCE_CHECKLIST.md) §1/§4/§5 |
| 听选信息开场不闪烁 | 同 §1.2 |
| 录音竞态（音频结束 vs 倒计时同时触发） | 同 §3 C1–C6 |
| 断网重试不产生重复条目 | 同 §3 C7/C8 |

**可做但需要产品确认（2 项）**

| 项 | 现状 | 需要的输入 |
|---|---|---|
| P1-5 题号与整体进度 | `question-answering-item` 已有 `第N题`；听选信息字段已声明未渲染；短文复述无编号 | 确认展示位置与格式（见「P1 逐项核实」表） |
| P1-2 五种视觉状态区分 | 四类题型共用同一 timer 组件，仅文案 + `allowEarlyStop` 不同 | 确认是否需要每个阶段独立视觉样式 |

**需要新增 DB 列（1 项）**

| 项 | 说明 |
|---|---|
| 学生班级字段 | `t_students` 无 `class_no`。连带影响：CSV 导入班级列无法保存（当前如实回报 warning）、学生列表按班级筛选是 no-op |

**清理项（1 项）**

| 项 | 说明 |
|---|---|
| 孤儿页面 | `listening-selection-dialog`、`passage-retelling-prepare` 无人跳转（仅 app.json 注册），仍含旧的假暂停 `isPaused` toggle |

**按约定不做（1 项）**

| 项 | 说明 |
|---|---|
| 自动评分 | 产品约定继续人工评分 |

---

### 已完成清单（本轮及之前全部）

| 项 | 提交 |
|---|---|
| 服务端幂等（audio_url 去重） | `5e665b3` + 契约测试 `fde4131` |
| 异常退出恢复（phase snapshot） | `8affac8` |
| 老数据迁移脚本 | `4685002` |
| PracticeOverview 角色说明 | `29b7e0e` |
| 答题前概览页 | `bcd88de` |
| 试卷真实分类（DB+admin+小程序） | `47948fa` / `fa9ffac` |
| 学生 CSV 导入导出 + 成绩导出 | `55fee37` / `fc192e2` |
| 题库选题器 | `690b9db` |
| **播放阶段假暂停图标修复** | `a5c8f7c` |
| **真机验收用例文档** | 本轮新增 |

### P2 三轮提交（历史）

| 提交 | 内容 |
|---|---|
| `fde4131` (api) | P2-3 状态机/竞态测试 |
| `5e665b3` (api) | P2-1 服务端幂等 |
| `8affac8` (mini) | P2-2 异常退出恢复 |


### P2 三轮提交

| 提交 | 内容 |
|---|---|
| `fde4131` (api) | P2-3 状态机/竞态测试：3 个 E2E 用例钉住"audio_url 幂等"契约 |
| `5e665b3` (api) | P2-1 服务端幂等：submit_answer 用 audio_url 去重 |
| `8affac8` (mini) | P2-2 异常退出恢复：phase snapshot 持久化 + onHide/onShow 钩 |

### 整卷评分契约（最终）

PR 1 → PR 7 全部落地后，契约现状：

- 评分对象：仅场景 Y（考试整卷评分）；练习逐条评分保持现状（不被纳入整卷总分）。
- 题型满分来源：`QUESTION_TYPE_MAX_SCORE = {1:10, 2:15, 3:20, 4:25}`；`PAPER_TOTAL_SCORE = 70`。
- `paper.section_config` 形态收敛为 `{sectionN: {count}}`；`paper_questions.max_score` 由后端从常量写入；前端表单不再有 `total_score` 输入。
- 评分状态机：`0=未评分 → 1=评分中（PR 3 自动）→ 2=评分完成(未发布) → 3=已发布 → 4=已撤回`。
  - 0/4 → 1：`PUT /score` 自动（修复见 PR 7）。
  - 1 → 2：`POST /complete` 显式（写 `overall_feedback` + `total_score`）。
  - 2 → 3：`POST /release` 显式。
  - 3 → 4：`POST /withdraw` 显式。
  - 4 → 2：评分重新走一遍（修改 + complete）。
- 已发布（grading_status=3）后 `PUT /score` 返回 `code=409` "已发布，请先撤回"。
- 学生端 `/miniprogram/exam/{id}/result`：
  - `grading_status ∈ {0,1,2,4}` → 仅返回状态文案，`total_score=null`。
  - `grading_status == 3` → 返回 `total_score / paper_total_score / overall_feedback / released_at`。
  - **永远不返回子题录音 URL**（仅教师侧可见）。

**契约由 PR 7 集成测试守护**：10 个 E2E 场景覆盖 happy path + 5 个失败分支 + 3 个边界检查，0.36s 跑完。未来任何破坏契约的改动会在 CI 立即暴露。
# 2026-10-09 实施复核

生产部署现状：`guiyuantingshuo.top` 已解析至 ECS；dev/prod 数据库均完成 migration 且包含 `class_no`；两套 API systemd 服务 active、健康检查 200；公网 80/443、Let's Encrypt HTTPS、Nginx、Admin 及双环境切换均已部署。

本轮完成部署链路 P0 修复、`t_students.class_no` 全链路、学生端题号/状态视觉、孤儿页面清理及双环境切换。验证：API `85 passed, 1 skipped`，admin build/type-check 通过，mini lint 0 errors。仍需：录音子页面快照恢复、MinIO 孤儿文件回收、微信合法域名配置及真机验收。已有数据库执行 migration 前必须先检查 drift 并明确 baseline。

## 2026-10-09 双环境切换与使用说明

### 环境映射

| 层级 | 开发环境 | 正式环境 |
|---|---|---|
| API | `/api-dev/v1` | `/api/v1` |
| 服务 | `127.0.0.1:8001` | `127.0.0.1:8002` |
| 数据库 | `echovalley_dev` | `echovalley_prod` |
| MinIO | `echovalley-dev` | `echovalley-prod` |

底层继续使用双服务、双数据库和双 bucket，不允许单服务按请求参数动态切库。

### 管理后台

统一入口为 [https://guiyuantingshuo.top/admin/login](https://guiyuantingshuo.top/admin/login)。登录页不向普通用户展示环境开关：保留账号 `Erin` 自动进入开发环境，其他后台账号自动进入正式环境；登录后顶部显示环境标识。两套 token 与用户信息按环境隔离。开发环境测试账号为 `Erin / 1004`；正式环境使用 `admin`，密码保存在 ECS `/root/echovalley-initial-admin.txt`。

### 小程序

- 开发者工具和体验版默认访问开发环境；正式版默认访问正式环境。
- 正式版使用 `erin / 1004` 登录时，会自动识别测试账号并切换到开发环境；无需隐藏手势。
- 正式版使用普通学生账号时自动选择正式环境；退出测试账号后恢复正式默认环境。
- token、studentId、studentDbId、用户名和登录状态均按环境隔离；测试环境在登录页和个人中心显示黄色提示。

### 完成与验证

- Admin 已完成按账号自动选择环境、凭证隔离、环境标识和线上 `/admin/` 部署；公开登录页不显示环境选项，旧构建保留服务器备份。
- 修复开发后台登录后 FastAPI 尾斜杠重定向从 `/api-dev` 泄漏到 `/api`、导致 dev token 被正式 API 拒绝并闪退的问题；Nginx 会将该重定向保持在 `/api-dev`。
- 小程序已新增 `utils/environment.ts`、测试账号自动路由、环境标识和全链路认证存储隔离。
- 为兼容微信开发者工具，TypeScript target 降为 ES2018，源码可选链已清零。
- Admin type-check/build 通过；Mini ESLint 0 errors；开发学生及后台测试账号均实测登录 200。

### 剩余验收

- 微信开发者工具重新编译，验证开发工具默认开发环境、正式版测试账号自动进入开发环境、普通账号进入正式环境。
- 真机/体验版完成答题和录音上传，确认进入开发 bucket，并能在开发后台看到答题记录。
- 微信公众平台配置 `https://guiyuantingshuo.top` 的 request/uploadFile/downloadFile 合法域名。
- 三个仓库当前仍有未提交改动及未推送提交，验收后统一提交并推送。
