# GLM API 使用量监控插件

一个简单易用的 Python 插件，用于监控智谱 AI (BigModel.cn) 的 API 使用量。支持微信扫码登录，自动保存登录状态，方便日常查询。

## ✨ 功能特点

- 📱 **微信扫码登录**：首次使用需要微信扫码登录，后续自动登录
- 🔒 **自动保存登录状态**：登录后自动保存 cookies，无需重复登录
- 📊 **完整使用量统计**：获取每5小时限额、MCP月度额度、TOKENS总量等
- 🚀 **自动化运行**：支持无头模式，可集成到定时任务
- 💾 **数据导出**：支持将使用量数据导出为 JSON 文件
- 🎨 **美观输出**：清晰的命令行输出格式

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

### 1️⃣ 首次使用（需要登录）

```bash
python glm_usage_monitor.py --login
```

这会打开一个浏览器窗口：
1. 等待页面加载
2. 使用微信扫码登录
3. 登录成功后，插件自动获取使用量数据
4. 自动保存登录状态（cookies）

### 2️⃣ 日常查询使用量

```bash
python glm_usage_monitor.py
```

直接获取当前使用量数据（无需再次登录）

### 3️⃣ 保存数据到文件

```bash
python glm_usage_monitor.py --save
```

数据会保存到 `usage_data.json` 文件

## 📖 命令行参数

| 参数 | 说明 | 示例 |
|------|------|------|
| `--login` | 首次使用，需要微信扫码登录 | `python glm_usage_monitor.py --login` |
| `--no-headless` | 显示浏览器窗口（调试用） | `python glm_usage_monitor.py --no-headless` |
| `--save` | 保存数据到文件 | `python glm_usage_monitor.py --save` |
| `--output FILE` | 指定输出文件名 | `python glm_usage_monitor.py --save --output my_data.json` |

## 📊 输出示例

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

## 💾 JSON 数据格式

保存的 JSON 文件包含以下数据结构：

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

## 🔧 作为模块使用

```python
from glm_usage_monitor import GLMApiUsageMonitor

# 创建监控实例
monitor = GLMApiUsageMonitor()

# 自动获取使用量
data = monitor.get_usage_auto()

# 格式化输出
result = monitor.format_output(data)

# 保存到文件
monitor.save_to_file(result, 'my_usage.json')
```

## ⚙️ 定时任务设置

### Windows 任务计划程序

1. 打开「任务计划程序」
2. 创建基本任务
3. 设置触发器（如：每天一次）
4. 操作选择「启动程序」
5. 程序：`python.exe`
6. 参数：`F:\tyn\project\glm_usage_monitor\glm_usage_monitor.py --save`

### Linux/Mac Cron

```bash
# 编辑 crontab
crontab -e

# 添加定时任务（每小时执行一次）
0 * * * * cd /path/to/glm_usage_monitor && python glm_usage_monitor.py --save
```

## 📁 项目结构

```
glm_usage_monitor/
├── glm_usage_monitor.py    # 主程序文件
├── glm_cookies.json         # 保存的登录状态（自动生成）
├── usage_data.json          # 导出的使用量数据（可选）
└── README.md                # 说明文档
```

## ⚠️ 注意事项

1. **登录有效期**：cookies 有有效期，过期后需要重新登录（使用 `--login` 参数）
2. **数据延迟**：使用量数据非实时更新，约延迟1小时
3. **隐私安全**：`glm_cookies.json` 包含登录信息，请勿分享给他人
4. **网络环境**：确保网络能访问 bigmodel.cn

## 🐛 常见问题

### Q: 提示 "未找到 cookies 文件"
**A:** 首次使用需要运行 `python glm_usage_monitor.py --login` 进行登录

### Q: 获取数据失败或需要重新登录
**A:** cookies 可能已过期，重新运行 `--login` 参数即可

### Q: 如何在无界面服务器上使用？
**A:** 首次在有界面的机器上登录，然后将 `glm_cookies.json` 复制到服务器

### Q: 浏览器下载很慢
**A:** 可以设置镜像源：
```bash
PLAYWRIGHT_DOWNLOAD_HOST=https://npmmirror.com/mirrors/playwright playwright install chromium
```

## 📝 开发计划

- [ ] 支持多账号管理
- [ ] 添加图表可视化
- [ ] 支持邮件/微信通知
- [ ] Web 界面
- [ ] Docker 容器化

## 📄 许可证

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📮 联系方式

如有问题或建议，请提交 Issue。

---

**Enjoy monitoring your GLM API usage! 🚀**
