# Agent 对话档案

这是 `my-demo` 在 2026-12-11 的全部 Agent 对话记录，已经去重。用来换机器之后接着做，不是 Cursor 侧边栏的自动备份。

共 103 条：父对话 55，子 Agent 48，jsonl 82 个。有用户发言并已写入 jsonl 的父对话是 30 条；正在进行的当前对话还没有 jsonl。没有另外的记忆库条目；当时用户级和对话级 Agent Store 都是空的。

人类可读目录在 `INDEX.md`，程序可读目录在 `index.json`。正文在 `transcripts/`。

## 换机器之后能恢复什么

`git pull` **不会**让 Cursor 侧边栏重新出现这些旧聊天。聊天列表在本机的 Cursor 数据库里，那个库有二十多 GB，还混着其他项目，没有放进这个档案。

能恢复的是记录本身。新机器上的 Agent 读 `index.json` 和对应 jsonl，就可以接着原来的项目做。

## 建议用法

1. 把这个目录推到一个**私有** GitHub 仓库。内容包含家庭安排、作业、商业计划和考试相关讨论。
2. 新机器克隆之后，在档案目录执行：

```bash
./restore-to-cursor.sh /新机器上的代码绝对路径
```

脚本会做两件事：把 jsonl 拷进这台机器 Cursor 的项目转录目录，并把继续工作的规则写到目标工作区的 `.cursor/rules/agent-memory.mdc`。

3. 用 Cursor 打开那个代码目录，新开一条 Agent 对话，直接说要继续哪个项目。

如果把本档案本身当作工作区打开，根目录里的 `.cursor/rules/agent-memory.mdc` 会直接生效，可以不跑脚本。

## 归档时做过的处理

- `/Users/sunhailiang/my-demo` 是指向真实目录的符号链接，Cursor 存了两套转录。80 对内容相同，只保留一份。
- `591e07e9-91a5-4269-aa38-246a7dfb916f` 两套内容不同，保留了较新的一份（2026-12-02，用户 44 轮 / 助手 181 轮）。
- `6936e3ea-93f5-4714-b919-c6fb6ff145cc` 只存在于真实路径那一套。
- `car_app` 的一条对话里出现过 API key，归档副本已涂成 `[REDACTED_API_KEY]`。本机原来的 Cursor 转录没有改。换机器后请作废那把钥匙。
- 打包时正在进行的这一次对话还没有 jsonl，索引里有它的 id：`bad78886-fd53-4e46-8fd4-c41cbc86a3e9`。
