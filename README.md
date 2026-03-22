# 魔兽世界金币监控 (Gold Monitor)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![WoW](https://img.shields.io/badge/WoW-12.0-green.svg)](https://worldofwarcraft.com)

魔兽世界 12.0《至暗之夜》金币监控插件，自动记录所有角色的背包金币和战团银行金币变化，生成详细的数据报告。

## ✨ 功能特性

- 🎯 **自动监控** - 登录、金币变化、打开银行时自动记录
- 💰 **多角色支持** - 自动识别并记录所有角色数据
- 🏦 **战团银行** - 准确获取战团银行金币（使用 `C_Bank.FetchDepositedMoney(2)`）
- 📊 **历史数据** - 保留 30 天金币变化历史
- 💾 **自动保存** - 退出游戏时自动保存数据
- 🔧 **简单易用** - 简洁的命令界面

## 📥 安装方法

### 手动安装

1. 下载插件
   ```bash
   git clone https://github.com/lishewen/wow-gold-monitor.git
   ```

2. 重命名文件夹为 `GoldMonitor`

3. 复制到插件目录
   ```
   魔兽世界/_retail_/Interface/AddOns/GoldMonitor/
   ```

4. 重启游戏，在角色选择界面启用插件

### 使用客户端

支持以下插件管理器：
- [Ajour](https://github.com/ajour/ajour)
- [CurseForge App](https://www.curseforge.com/download/app)
- [WowUp](https://wowup.io/)

添加 Git URL：`https://github.com/lishewen/wow-gold-monitor.git`

## 🎮 使用命令

| 命令 | 功能 |
|------|------|
| `/goldmonitor status` | 显示当前角色状态 |
| `/goldmon status` | 同上（快捷命令） |
| `/gmon status` | 同上（最短命令） |
| `/goldmonitor export` | 导出所有角色数据到聊天框 |
| `/goldmonitor testbank` | 测试战团银行 API |
| `/goldmonitor reset` | 重置所有数据 |
| `/goldmonitor help` | 显示帮助信息 |

## 📊 数据文件

### 位置
```
魔兽世界/_retail_/WTF/Account/<战网账号>/SavedVariables/GoldMonitorDB.lua
```

### 数据结构
```lua
GoldMonitorDB = {
    __version = "1.0.10",
    
    -- 角色数据
    characters = {
        ["角色名 - 服务器"] = {
            lastUpdate = 时间戳，
            bagGold = 背包金币（铜币）,
            bankGold = 0,  -- 12.0 无法获取个人银行金币
            dailyChange = 日变化（铜币）,
            totalGold = 总金币（铜币）,
            history = { ... }  -- 30 天历史记录
        }
    },
    
    -- 战团银行数据
    warbandBank = {
        lastUpdate = 时间戳，
        gold = 战团银行金币（铜币）,
        sharedBy = { "角色 1", "角色 2", ... },
        lastRecorded = {
            ["角色 1"] = { timestamp = ..., gold = ... }
        }
    }
}
```

## 🔍 数据分析

### 每日报告

配合 Python 分析脚本生成每日收支报告：

```bash
python3 scripts/wow-gold-analysis.py /path/to/GoldMonitorDB.lua
```

生成报告包含：
- 总览（战团银行 + 所有角色背包）
- 角色金币排行
- 服务器分布
- 24 小时变化（需要连续数据）

### 示例报告

```markdown
# 魔兽世界金币监控 - 每日收支分析报告

## 📊 总览
| 项目 | 金币数 |
|------|--------|
| 战团银行 | 4,000,000 金 |
| 角色背包总计 | 227,517 金 |
| 角色数量 | 13 个 |

## 💰 角色金币排行 Top 5
1. 非同小可 - 布莱克摩：528,992 金
2. 瑞奇 - 戈提克：487,650 金
3. 我要烧香 - 布莱克摩：309,249 金
```

## ⚠️ 12.0 API 限制

暴雪在 12.0 版本中移除了部分 API：

- ❌ `GetBankMoney()` - 无法获取个人银行金币
- ✅ `GetMoney()` - 背包金币（可用）
- ✅ `C_Bank.FetchDepositedMoney(2)` - 战团银行金币（可用）

因此插件目前只能监控：
1. 背包金币（准确）
2. 战团银行金币（准确）

## 🛠️ 开发说明

### 项目结构
```
wow-gold-monitor/
├── GoldMonitor.toc      # 插件描述文件
├── GoldMonitor.lua      # 主逻辑文件
├── README.md            # 说明文档
├── LICENSE              # MIT 许可证
└── scripts/
    └── wow-gold-analysis.py  # 数据分析脚本
```

### 核心 API

```lua
-- 获取战团银行金币
C_Bank.FetchDepositedMoney(2)  -- bankType 2 = 战团银行

-- 获取背包金币
GetMoney()  -- 返回铜币数量

-- 事件监听
PLAYER_LOGIN      -- 登录时记录
PLAYER_MONEY      -- 金币变化时更新
BANKFRAME_OPENED  -- 打开银行时获取战团银行数据
PLAYER_LOGOUT     -- 退出时保存
```

### 测试

在游戏中运行以下命令测试功能：
```
/gmon testbank    -- 测试战团银行 API
/gmon status      -- 查看当前角色数据
/gmon export      -- 导出所有数据
```

## 📝 更新日志

### v1.0.10 (2026-03-22)
- ✅ 修复战团银行 API（使用 `C_Bank.FetchDepositedMoney(2)`）
- ✅ 优化数据解析逻辑
- ✅ 完善文档和注释

### v1.0.0 (2026-03-22)
- 🎉 初始版本发布
- 🎯 基础金币监控功能
- 💾 自动保存数据

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🙏 致谢

- 感谢所有测试和反馈的玩家
- 基于魔兽世界 12.0 API 开发

## 📮 联系方式

- GitHub: [@lishewen](https://github.com/lishewen)
- Issue: [提交问题](https://github.com/lishewen/wow-gold-monitor/issues)

---

**享受游戏，理性消费！** 🎮
