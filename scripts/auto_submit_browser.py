#!/usr/bin/env python3
"""PlatforMAX 自动化任务提交脚本"""
import asyncio
import json
import os
from datetime import datetime
from pathlib import Path
from playwright.async_api import async_playwright

CONFIG_FILE = Path(__file__).parent.parent / "config.json"

def load_config():
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {
        "server_url": "http://172.16.79.142/",
        "job_url": "http://172.16.79.142/index.html#/job/ai/list",
        "username": "YOUR_USERNAME",
        "password": "YOUR_PASSWORD",
        "task_dir": "./tasks",
        "poll_interval": 60,
        "default_workdir": "/opt/data/private/moffusion",
    }

CONFIG = load_config()


class PlatforMAXSubmitter:
    def __init__(self, config):
        self.config = config
        self.browser = None
        self.context = None
        self.page = None
        self.log_path = Path(__file__).parent.parent / "logs"
        self.log_path.mkdir(exist_ok=True)
        self.submitted_jobs = self.load_submitted_jobs()

    def log(self, msg):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_msg = f"[{timestamp}] {msg}"
        print(log_msg)
        with open(self.log_path / f"submit_{datetime.now().strftime('%Y%m%d')}.log", "a") as f:
            f.write(log_msg + "\n")

    def load_submitted_jobs(self):
        submitted = {}
        for f in self.log_path.glob("submitted_*.txt"):
            job_name = f.stem.replace("submitted_", "")
            submitted[job_name] = f.read_text().strip()
        return submitted

    def save_submitted_job(self, job_name, job_id):
        (self.log_path / f"submitted_{job_name}.txt").write_text(job_id)
        self.submitted_jobs[job_name] = job_id

    def get_pending_tasks(self):
        task_dir = Path(__file__).parent.parent / self.config["task_dir"].replace("./", "").replace("../", "")
        if not task_dir.exists():
            return []
        pending = []
        for f in task_dir.glob("*.json"):
            if f.stem not in self.submitted_jobs:
                pending.append(f)
        return pending

    async def login(self):
        self.log("正在登录 PlatforMAX...")
        await self.page.goto(self.config["server_url"], wait_until="networkidle")
        await asyncio.sleep(2)

        try:
            await self.page.fill('input[placeholder="请输入用户名"]', self.config["username"])
            await self.page.fill('input[placeholder="请输入密码"]', self.config["password"])
            await asyncio.sleep(1)
            
            await self.page.click('button.login-btn')
            await asyncio.sleep(3)
            
            confirm_btn = await self.page.query_selector('button:has-text("确认")')
            if confirm_btn:
                await confirm_btn.click()
                await asyncio.sleep(3)
            
            self.log("登录成功!")
            return True

        except Exception as e:
            self.log(f"登录出错: {e}")
            await self.page.screenshot(path=str(self.log_path / f"login_error_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"))
            return False

    async def navigate_to_job_list(self):
        self.log("导航到任务列表页面...")
        await self.page.goto(self.config["job_url"], wait_until="networkidle")
        await asyncio.sleep(3)

    async def submit_job(self, task_file):
        self.log(f"提交任务: {task_file.name}")
        
        try:
            task_config = json.loads(task_file.read_text())
            job_name = task_config.get("name", task_file.stem)
            script = task_config.get("script", "print('Hello World')")
            workdir = task_config.get("workdir", self.config["default_workdir"])
            exec_type = task_config.get("exec_type", "python3")
            gpu_type = task_config.get("gpu_type", "NVIDIA_A100_SXM4_80GB")
            gpu_count = task_config.get("gpu_count", 1)
            cpu = task_config.get("cpu", 4)
            memory = task_config.get("memory", "16GB")
            env_type = task_config.get("env_type", "私有")
            
            job_name_full = f"{job_name}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            create_btn = await self.page.query_selector('button:has-text("创建")')
            if not create_btn:
                self.log("未找到创建按钮")
                return False
                
            await create_btn.click()
            await asyncio.sleep(3)
            
            inputs = await self.page.query_selector_all('.el-dialog input[type="text"]')
            if len(inputs) > 1:
                await inputs[1].click()
                await self.page.keyboard.type(job_name_full)
            
            py3_btns = await self.page.query_selector_all('button:has-text("python3")')
            for btn in py3_btns:
                await btn.click()
                break
            
            next_btn = await self.page.query_selector('button:has-text("下一步")')
            if next_btn:
                await next_btn.click()
                await asyncio.sleep(2)
            
            private_tab = await self.page.query_selector('button:has-text("私有")')
            if private_tab:
                await private_tab.click()
                await asyncio.sleep(1)
            
            next_btn = await self.page.query_selector('button:has-text("下一步")')
            if next_btn:
                await next_btn.click()
                await asyncio.sleep(2)
            
            gpu_select = await self.page.query_selector('input[placeholder*="GPU类型"]')
            if gpu_select:
                await gpu_select.click()
                await asyncio.sleep(1)
                a100_option = await self.page.query_selector(f'.el-select-dropdown__item:has-text("{gpu_type}")')
                if a100_option:
                    await a100_option.click()
                    await asyncio.sleep(1)
            
            submit_btns = await self.page.query_selector_all('.el-dialog button:has-text("提交")')
            if submit_btns:
                await submit_btns[0].click()
                await asyncio.sleep(3)
            
            self.save_submitted_job(task_file.stem, job_name_full)
            self.log(f"任务提交成功! Job Name: {job_name_full}")
            return True
            
        except Exception as e:
            self.log(f"任务提交失败: {e}")
            await self.page.screenshot(path=str(self.log_path / f"submit_error_{task_file.name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"))
            return False

    async def run(self):
        async with async_playwright() as p:
            self.browser = await p.chromium.launch(
                headless=True,
                args=['--disable-blink-features=AutomationControlled']
            )
            self.context = await self.browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            self.page = await self.context.new_page()
            
            if not await self.login():
                await self.cleanup()
                return
            
            await self.navigate_to_job_list()
            
            self.log("进入任务监控循环...")
            
            while True:
                pending_tasks = self.get_pending_tasks()
                
                if pending_tasks:
                    self.log(f"发现 {len(pending_tasks)} 个待提交任务")
                    for task in pending_tasks:
                        await self.submit_job(task)
                else:
                    self.log("没有待提交的任务")
                
                self.log(f"等待 {self.config['poll_interval']} 秒后再次检查...")
                await asyncio.sleep(self.config['poll_interval'])

    async def cleanup(self):
        if self.browser:
            await self.browser.close()


async def main():
    submittor = PlatforMAXSubmitter(CONFIG)
    try:
        await submittor.run()
    except KeyboardInterrupt:
        print("\n用户中断，正在关闭...")
    finally:
        await submittor.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
