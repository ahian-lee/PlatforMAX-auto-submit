# PlatforMAX GPU任务自动提交系统

## 目录结构

```
slurm_auto_submit/
├── config.conf                   # 配置文件
├── scripts/
│   ├── auto_submit_browser.py   # 浏览器自动化主脚本
│   └── test_login.py            # 登录测试脚本
├── tasks/                       # 放置任务配置的目录
│   └── example_task.json        # 示例任务配置
└── logs/                       # 日志目录
```

## 前提条件

1. 安装playwright:
   ```bash
   pip install playwright
   playwright install chromium
   ```

## 配置

脚本已配置好你的账号:
- 用户名: lyh
- 密码: 040127

如果需要修改，编辑 `scripts/auto_submit_browser.py` 中的 CONFIG 字典。

## 使用方法

### 1. 创建任务配置

在 `tasks/` 目录创建JSON文件，格式如下:

```json
{
    "name": "my_gpu_task",
    "exec_type": "python3",
    "workdir": "/opt/data/private",
    "script": "import torch\nprint('CUDA available:', torch.cuda.is_available())",
    "partition": "gpu",
    "gpu": 1,
    "cpus": 4,
    "memory": "16G",
    "time": "02:00:00"
}
```

### 2. 运行自动提交脚本

```bash
cd scripts
python auto_submit_browser.py
```

脚本会:
1. 自动登录 PlatforMAX
2. 选择工作区
3. 每60秒检查一次tasks目录
4. 发现新任务自动提交

### 3. 添加定时任务 (推荐)

使用cron定时运行脚本:

```bash
crontab -e

# 添加以下行，每5分钟运行一次
*/5 * * * * cd /opt/data/private/lyh_workplace/slurm_auto_submit/scripts && python auto_submit_browser.py >> ../logs/cron.log 2>&1
```

## 查看任务

登录PlatforMAX Web界面查看:
- 任务列表: http://172.16.79.142/index.html#/job/ai/list
- AI任务: http://172.16.79.142/index.html#/job/ai/list

## 日志

- 提交日志: `logs/submit_YYYYMMDD.log`
- 截图: `logs/*.png`
- 已提交任务标记: `logs/submitted_*.txt`

## 注意事项

1. 密码明文存储，注意安全
2. 脚本会自动跳过已提交的任务
3. 首次运行可能需要较长时间初始化浏览器
