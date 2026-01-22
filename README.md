# API 使用量监控插件

一个简单易用的 Python 插件，用于监控智谱 AI (BigModel.cn) 和 MiniMax 的 API 使用量。支持自动保存登录状态，方便日常查询。

---

**💡 为什么开发这个？**

每次查 API 使用量都要打开浏览器，Chrome 占用几百 MB 内存，查完还得关掉...  
所以有了这个轻量级命令行工具，几秒钟搞定，不占内存。🎯

---

## ✨ 功能特点

- 📱 **多平台支持**：支持 GLM (智谱AI) 和 MiniMax 两个平台
- 🔒 **自动保存登录状态**：登录后自动保存登录信息，无需重复登录
- 📊 **完整使用量统计**：获取限额、使用量、重置时间等信息
- 🚀 **自动化运行**：支持无头模式，可集成到定时任务
- 💾 **数据导出**：支持将使用量数据导出为 JSON 文件
- 🎨 **美观输出**：清晰的命令行输出格式
- 🏗️ **SOLID 设计**：遵循 SOLID 原则，易于扩展

## 📦 安装

### 1. 克隆或下载项目

```bash
cd F:\tyn\project\glm_usage_monitor
```

### 2. 安装依赖

```bash
pip install playwright
playwright install chromium
```

> **提示**：首次安装 playwright 可能需要几分钟下载浏览器

## 🚀 快速开始

### GLM 平台

#### 首次使用（需要登录）

```bash
python usage_monitor.py --platform glm --login
```

这会打开一个浏览器窗口：
1. 等待页面加载
2. 使用微信扫码登录
3. 登录成功后，插件自动获取使用量数据
4. 自动保存登录状态（cookies）

#### 日常查询使用量

```bash
python usage_monitor.py --platform glm
```

### MiniMax 平台

#### 首次使用（需要登录）

```bash
python usage_monitor.py --platform minimax
```

这会打开一个浏览器窗口：
1. 等待页面加载
2. 如需登录，请手动在浏览器中完成登录
3. 登录成功后按回车键继续
4. 自动保存登录状态

#### 日常查询使用量

```bash
python usage_monitor.py --platform minimax
```

### 保存数据到文件

```bash
python usage_monitor.py --platform glm --save
```

## 📖 命令行参数

| 参数 | 说明 | 示例 |
|------|------|------|
| `--platform, -p` | 选择监控平台 (glm/minimax) | `--platform glm` |
| `--login` | 首次使用，需要登录（仅GLM平台支持） | `--platform glm --login` |
| `--no-headless` | 显示浏览器窗口（调试用） | `--no-headless` |
| `--save` | 保存数据到文件 | `--save` |
| `--output, -o` | 指定输出文件名 | `--output my_data.json` |
| `--clear-auth` | 清除保存的登录状态 | `--clear-auth` |

## 📊 输出示例

### GLM 平台

```
============================================================
📊 GLM API 使用量统计
============================================================
🕐 获取时间: 2026-01-22 19:30:00
📅 数据更新: 2026-01-22 19:30:06
------------------------------------------------------------
⏱️  每5小时使用限额:
   已使用: 1%
   重置时间: 20:44

📦 MCP每月额度:
   已使用: 45% (45 / 100 次)
   重置时间: 每月1号00:00重置

🔢 TOKENS总量: 123,233,054

============================================================
💡 提示: 数据非实时，约延迟1小时
============================================================
```

### MiniMax 平台

```
==================================================
=== MiniMax API使用量信息 ===
==================================================
⏰ 查询时间: 2026-01-22T19:30:00.000Z
💳 可用额度: 10000 prompts 720 小时
📅 截止日期: 截止日期：06/30/2026
📊 使用情况: 25% 已使用
⏱️  时间窗口: 12:00-16:00(UTC+8)
🔄 重置时间: 3 小时 20 分钟后重置

📋 详细数据:
  • 总prompts: 10000
  • 已用prompts: 2500
  • 剩余prompts: 7500
  • 总小时数: 720
  • 已用小时数: 180.0
  • 剩余小时数: 540.0
==================================================
```

## 💾 JSON 数据格式

### GLM 平台

```json
{
  "timestamp": "2026-01-22T19:30:00.000Z",
  "update_time": "2026-01-22 19:30:06",
  "five_hour": {
    "percent": "1",
    "reset_time": "20:44"
  },
  "mcp_monthly": {
    "percent": "45",
    "usage": "45 / 100 次",
    "reset_time": "每月1号00:00重置"
  },
  "tokens": "123,233,054"
}
```

### MiniMax 平台

```json
{
  "timestamp": "2026-01-22T19:30:00.000Z",
  "summary": {
    "total_prompts": 10000,
    "total_hours": 720,
    "quota_text": "10000 prompts 720 小时",
    "end_date": "2026-06-30",
    "end_date_text": "截止日期：06/30/2026",
    "usage_percentage": 25,
    "usage_text": "25% 已使用",
    "time_window": "12:00-16:00(UTC+8)",
    "reset_time": "3 小时 20 分钟后重置",
    "used_prompts": 2500,
    "remaining_prompts": 7500,
    "used_hours": 180.0,
    "remaining_hours": 540.0
  }
}
```

## 🔧 作为模块使用

```python
from usage_monitor import MonitorFactory, Platform

# 创建 GLM 监控实例
monitor = MonitorFactory.create_monitor(Platform.GLM)
usage_data = monitor.get_usage()
monitor.format_output(usage_data)

# 创建 MiniMax 监控实例
monitor = MonitorFactory.create_monitor(Platform.MINIMAX)
usage_data = monitor.get_usage()
monitor.format_output(usage_data)

# 保存到文件
monitor.save_to_file(usage_data, 'my_usage.json')

# 清除登录状态
monitor.clear_auth_state()
```

## ⚙️ 定时任务设置

### Windows 任务计划程序

1. 打开「任务计划程序」
2. 创建基本任务
3. 设置触发器（如：每天一次）
4. 操作选择「启动程序」
5. 程序：`python.exe`
6. 参数：`F:\tyn\project\glm_usage_monitor\usage_monitor.py --platform glm --save`

### Linux/Mac Cron

```bash
# 编辑 crontab
crontab -e

# 添加定时任务（每小时执行一次）
0 * * * * cd /path/to/glm_usage_monitor && python usage_monitor.py --platform glm --save
```

## 📁 项目结构

```
glm_usage_monitor/
├── usage_monitor.py         # 统一监控程序（推荐使用）
├── glm_usage_monitor.py     # GLM 专用监控器（旧版）
├── minimax_usage_monitor.py # MiniMax 专用监控器（旧版）
├── glm_cookies.json         # GLM 登录状态（自动生成）
├── minimax_auth_state.json  # MiniMax 登录状态（自动生成）
├── usage_data.json          # 导出的使用量数据（可选）
└── README.md                # 说明文档
```

## 🏗️ 架构设计

本插件遵循 SOLID 原则：

- **单一职责原则 (SRP)**：每个类只负责一个功能
- **开闭原则 (OCP)**：对扩展开放，对修改关闭
- **里氏替换原则 (LSP)**：子类可以替换父类使用
- **接口隔离原则 (ISP)**：接口精简，只包含必要方法
- **依赖倒置原则 (DIP)**：依赖抽象而非具体实现

### 核心类

- `UsageMonitor`：抽象基类，定义统一接口
- `GLMMonitor`：GLM 平台监控器
- `MiniMaxMonitor`：MiniMax 平台监控器
- `MonitorFactory`：工厂类，负责创建监控器实例
- `UsageMonitorCLI`：命令行接口类

## ⚠️ 注意事项

1. **登录有效期**：登录状态有有效期，过期后需要重新登录
2. **数据延迟**：使用量数据非实时更新，GLM 约延迟1小时
3. **隐私安全**：cookies 文件包含登录信息，请勿分享给他人
4. **网络环境**：确保网络能访问 bigmodel.cn 和 platform.minimaxi.com
5. **首次使用**：首次使用需要手动登录，后续可自动登录

## 🐛 常见问题

### Q: 提示 "未找到 cookies 文件"
**A:** 首次使用需要运行 `--login` 参数进行登录

### Q: 获取数据失败或需要重新登录
**A:** 登录状态可能已过期，重新运行 `--login` 参数即可

### Q: 如何在无界面服务器上使用？
**A:** 首次在有界面的机器上登录，然后将登录状态文件复制到服务器

### Q: 浏览器下载很慢
**A:** 可以设置镜像源：
```bash
PLAYWRIGHT_DOWNLOAD_HOST=https://npmmirror.com/mirrors/playwright playwright install chromium
```

### Q: 如何切换平台？
**A:** 使用 `--platform` 参数指定平台（glm 或 minimax）

### Q: 两个平台的登录状态文件是什么？
**A:** 
- GLM: `glm_cookies.json`
- MiniMax: `minimax_auth_state.json`

## 📝 开发计划

- [ ] 支持多账号管理
- [ ] 添加图表可视化
- [ ] 支持邮件/微信通知
- [ ] Web 界面
- [ ] Docker 容器化
- [ ] 支持更多 AI 平台

## 📄 许可证

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📮 联系方式

如有问题或建议，请提交 Issue。

---

**Enjoy monitoring your API usage! 🚀**
