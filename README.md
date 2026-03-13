# PlatforMAX GPU任务自动提交系统

## 目录结构

```
slurm_auto_submit/
├── .gitignore                # Git忽略配置
├── config.json.example       # 配置模板
├── README.md                 # 使用说明
├── scripts/
│   └── auto_submit_browser.py   # 自动化主脚本
├── tasks/                       # 任务配置目录
│   └── example_task.json         # 示例任务
└── logs/                       # 日志目录
```

## 前提条件

1. 安装playwright:
   ```bash
   pip install playwright
   playwright install chromium
   ```

## 配置

1. 复制配置模板：
   ```bash
   cp config.json.example config.json
   ```

2. 编辑 `config.json`，填入你的账号信息：
   ```json
   {
       "server_url": "http://172.16.79.142/",
       "job_url": "http://172.16.79.142/index.html#/job/ai/list",
       "username": "你的用户名",
       "password": "你的密码",
       "task_dir": "./tasks",
       "poll_interval": 60,
       "default_workdir": "/opt/data/private/moffusion"
   }
   ```

## 使用方法

### 1. 创建任务配置

在 `tasks/` 目录创建JSON文件:

```json
{
    "name": "my_task",
    "workdir": "/opt/data/private/moffusion",
    "script": "import torch\nprint(torch.cuda.is_available())",
    "gpu_type": "NVIDIA_A100_SXM4_80GB",
    "gpu_count": 1,
    "cpu": 4,
    "memory": "16GB",
    "env_type": "私有"
}
```

**配置说明:**
- `name`: 任务名称
- `workdir`: 工作目录
- `script`: 要执行的Python代码
- `gpu_type`: GPU类型（可选: Tesla_V100, NVIDIA_H100, NVIDIA_A100）
- `gpu_count`: GPU数量
- `cpu`: CPU核心数
- `memory`: 内存大小
- `env_type`: 环境类型（默认私有）

### 2. 运行

```bash
cd scripts
python auto_submit_browser.py
```

脚本会:
1. 自动登录 PlatforMAX
2. 选择工作区
3. 每60秒检查tasks目录
4. 发现新任务自动提交

### 3. 定时运行 (推荐)

使用cron:

```bash
crontab -e

# 添加以下行，每5分钟运行一次
*/5 * * * * cd /path/to/slurm-auto-submit/scripts && python auto_submit_browser.py >> ../logs/cron.log 2>&1
```

## 日志

- `logs/submit_YYYYMMDD.log` - 提交日志
- `logs/submitted_*.txt` - 已提交任务记录
- `logs/*.png` - 调试截图

## 注意事项

1. 密码存储在config.json中，请妥善保管
2. 脚本会自动跳过已提交的任务
3. 首次运行可能需要较长时间初始化浏览器
